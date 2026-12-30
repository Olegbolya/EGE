"""Synthetic emergency-stop tests: no external providers are contacted."""
from datetime import timedelta
from types import SimpleNamespace
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app import models as m
from app.database import Base, get_db
from app.config import settings
from app.security import get_current_user
from app.routers import beta
from app.beta import reserve_calls, claim_invitation
from app.beta_controls import read_controls, controls_key


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setattr(beta, 'check_rate_limit', lambda *args: None)
    monkeypatch.setattr(settings, 'BETA_MODE', True)
    monkeypatch.setattr(settings, 'BETA_LOCAL_TEST', True)
    monkeypatch.setattr(settings, 'BETA_RELEASE_READY', False)
    monkeypatch.setattr(settings, 'BETA_DAILY_LIMIT_KOPEKS', 100)
    monkeypatch.setattr(settings, 'BETA_USER_DAILY_LIMIT_KOPEKS', 50)
    engine = create_engine('sqlite://', connect_args={'check_same_thread':False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    db = factory()
    actor = m.User(name='Test',email='owner@example.invalid',role='admin',is_owner=True,beta_cohort='test',
        password_hash='!test', referral_code='REF',invite_code='INV')
    db.add(actor); db.commit()
    app = FastAPI(); app.include_router(beta.router)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: actor
    with TestClient(app) as c:
        yield c, db, actor, factory
    db.close();engine.dispose()


def pause(c, **kwargs):
    body=dict(invitations_paused=True, external_calls_paused=True, reason='Synthetic emergency drill') | kwargs
    r=c.patch('/api/beta/controls',json=body)
    assert r.status_code==200,r.text
    return r.json()


def test_controls_persist_and_do_not_change_release_ack(env):
    c,db,actor,factory=env
    assert c.get('/api/beta/controls').json()['invitations_paused'] is False
    pause(c)
    with factory() as second:
        assert read_controls(second)['external_calls_paused']
    assert not settings.BETA_RELEASE_READY
    assert db.scalar(select(func.count(m.AuditEvent.id))) == 1
    pause(c,invitations_paused=False,external_calls_paused=False)
    assert not read_controls(db)['invitations_paused']


def test_paused_invites_cannot_be_issued_or_claimed(env):
    c,db,actor,_=env
    pause(c)
    assert c.post('/api/beta/invitations',json={'email':'student@example.invalid','role':'student','age_category':'adult_18_plus'}).status_code==503
    with pytest.raises(HTTPException) as exc:
        claim_invitation(db,SimpleNamespace())
    assert exc.value.status_code==503
    assert db.scalar(select(func.count(m.BetaInvitation.id)))==0


def test_stop_blocks_reservations_without_charging_and_can_resume(env):
    c,db,actor,_=env
    pause(c)
    with pytest.raises(HTTPException) as exc:
        reserve_calls(db,actor,10)
    assert exc.value.status_code==503
    assert db.scalar(select(func.count(m.BetaDailySpend.user_id)))==0
    pause(c,external_calls_paused=False)
    reserve_calls(db,actor,10)
    assert db.scalar(select(func.sum(m.BetaDailySpend.reserved_kopeks)))==20


def test_corrupt_storage_is_fail_closed(env):
    c,db,_,_=env
    db.add(m.PlatformSetting(key=controls_key(),value={'external_calls_paused':'false'}));db.commit()
    assert read_controls(db)==dict(invitations_paused=True,external_calls_paused=True,invalid_state=True)
    assert c.patch('/api/beta/controls',json=dict(invitations_paused='false',external_calls_paused=False,reason='test')).status_code==422


@pytest.mark.parametrize('role,owner_flag',[('student',False),('parent',False),('admin',False),('student',True)])
def test_only_actual_owner_can_control_stops(env,role,owner_flag):
    c,db,actor,_=env
    actor.role=role;actor.is_owner=owner_flag;db.commit()
    assert c.get('/api/beta/controls').status_code==403
    assert c.patch('/api/beta/controls',json=dict(invitations_paused=True,external_calls_paused=True,reason='test')).status_code==403
