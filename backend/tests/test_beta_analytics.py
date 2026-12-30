"""Synthetic, role-scoped observed funnel and reserved-cost attribution."""
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
import secrets
import pytest
from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import sessionmaker
from app import models as m
from app.beta import reserve_calls
from app.beta_analytics import funnel, record_event
from app.config import settings
from app.database import Base, _make_engine
from app.routers import public
from app.security import get_optional_user
from test_beta_emergency import env


def user(db,role='student',cohort='test'):
    suffix=secrets.token_hex(4)
    u=m.User(name='Synthetic',email=suffix+'@example.invalid',password_hash='!',role=role,beta_cohort=cohort,referral_code=suffix,invite_code=suffix)
    db.add(u);db.commit();return u


def topic(db,exam='ege',subject='math'):
    t=m.Topic(id=exam+'-'+subject+'-test',title='Synthetic',subject=subject,exam_type=exam)
    db.add(t);db.commit();return t


def test_four_tracks_only_students_and_unknown_not_fabricated(env):
    c,db,owner,_=env;a=user(db);other=user(db,cohort='other');parent=user(db,role='parent')
    t=topic(db);o=topic(db,'oge','inf')
    for who in [owner,a,other,parent]:
        db.add(m.AnalyticsEvent(user_id=who.id,event='lecture_open',meta={'exam_type':'ege','subject':'math','topic_id':t.id}))
        db.add(m.LectureCompletion(user_id=who.id,topic_id=t.id))
        db.add(m.Lead(ticket_number='FEED-'+str(who.id),kind='beta_feedback',name=None,email='',topic='Synthetic',message='Synthetic',meta={'user_id':who.id,'cohort':who.beta_cohort,'topic_id':t.id}))
    db.add(m.AnalyticsEvent(user_id=a.id,event='diagnostic_complete',meta={'exam_type':'oge'})) # old unknown subject
    db.add(m.AnalyticsEvent(user_id=a.id,event='diagnostic_complete',meta={'exam_type':'oge','subjects':['inf']}))
    db.add(m.AnalyticsEvent(user_id=a.id,event='lecture_open',meta={'exam_type':'oge','subject':'inf','topic_id':o.id}))
    db.commit();result=funnel(db)
    assert result['students_total']==1 and result['feedback_total']==1 and result['lectures_completed']==1
    assert len(result['tracks'])==4 and result['staff_excluded']
    math=next(x for x in result['tracks'] if x['track']=='ege-math')
    inf=next(x for x in result['tracks'] if x['track']=='oge-inf')
    assert math['lectures_opened_unique']==1 and math['lectures_open_without_completion']==0
    assert inf['lectures_open_without_completion']==1 and inf['diagnostics_completed']==1
    assert result['unassigned_events']==1 and 'email' not in str(result) and a.email not in str(result)


def test_reservations_categorized_atomic_and_not_invoices(env):
    _,db,owner,_=env;a=user(db);t=topic(db)
    reserve_calls(db,a,10,kind='llm',topic_id=t.id)
    reserve_calls(db,a,5,calls=2,kind='tts',topic_id=t.id)
    reserve_calls(db,a,3) # old caller, do not invent type or direction
    reserve_calls(db,owner,7,kind='llm',topic_id=t.id)
    total=db.get(m.BetaDailySpend,(m.utcnow().date(),0,'test'))
    assert (total.reserved_kopeks,total.llm_reserved_kopeks,total.tts_reserved_kopeks,total.calls)==(30,17,10,5)
    result=funnel(db);row=next(x for x in result['tracks'] if x['track']=='ege-math')
    assert row['llm_reserved_kopeks']==10 and row['tts_reserved_kopeks']==10
    assert result['unassigned_costs']['unspecified_reserved_kopeks']==3
    assert result['cost_kind']=='upper_bound_reservation_not_invoice'
    with pytest.raises(HTTPException):reserve_calls(db,a,30,kind='tts',topic_id=t.id)
    db.expire_all();assert db.get(m.BetaDailySpend,(m.utcnow().date(),0,'test')).reserved_kopeks==30
    assert db.scalar(select(func.count(m.AnalyticsEvent.id)).where(m.AnalyticsEvent.event=='cost_reserved'))==4


@pytest.mark.parametrize('bad',[{'kind':'bad'},{'cost':1.5},{'cost':True},{'calls':False},{'calls':0}])
def test_invalid_reservations_do_not_create_counters(env,bad):
    _,db,owner,_=env
    with pytest.raises(HTTPException):reserve_calls(db,owner,**({'cost':10}|bad))
    assert db.scalar(select(func.count(m.BetaDailySpend.user_id)))==0


def test_client_cannot_inject_completions_or_pii_into_beta_metrics(env,monkeypatch):
    c,db,owner,_=env;a=user(db);t=topic(db)
    c.app.include_router(public.router)
    c.app.dependency_overrides[get_optional_user]=lambda:a
    monkeypatch.setattr(public,'check_rate_limit',lambda *a:None)
    for event in ['lecture_complete','task_attempt','diagnostic_complete','exam_open','cost_reserved']:
        assert c.post('/api/events',json={'event':event,'meta':{'secret':'never'}}).status_code==200
    assert db.scalar(select(func.count(m.AnalyticsEvent.id)))==0
    r=c.post('/api/events',json={'event':'lecture_unclear','path':'/private/person@example.invalid',
        'meta':{'topic_id':t.id,'secret':'never','answer':'private','subject':'inf'}})
    assert r.status_code==200,r.text
    event=db.scalar(select(m.AnalyticsEvent));assert event.path is None
    assert event.meta=={'cohort':'test','topic_id':t.id,'exam_type':'ege','subject':'math'}
    c.app.dependency_overrides[get_optional_user]=lambda:owner
    c.post('/api/events',json={'event':'lecture_unclear','meta':{'topic_id':t.id}})
    assert db.scalar(select(func.count(m.AnalyticsEvent.id)))==1


def test_parallel_reservations_do_not_exceed_cap_or_lose_events(tmp_path,monkeypatch):
    monkeypatch.setattr(settings,'BETA_MODE',True);monkeypatch.setattr(settings,'BETA_LOCAL_TEST',True)
    monkeypatch.setattr(settings,'BETA_USER_DAILY_LIMIT_KOPEKS',50);monkeypatch.setattr(settings,'BETA_DAILY_LIMIT_KOPEKS',50)
    engine=_make_engine('sqlite:///'+str(tmp_path/'cost.db'));Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine,expire_on_commit=False)
    with factory() as db:uid=user(db).id
    def run(_):
        with factory() as db:
            try:reserve_calls(db,db.get(m.User,uid),5,kind='llm');return True
            except HTTPException as error:assert error.status_code==429;return False
    with ThreadPoolExecutor(max_workers=8) as pool:accepted=list(pool.map(run,range(16)))
    assert sum(accepted)==10
    with factory() as db:
        row=db.get(m.BetaDailySpend,(m.utcnow().date(),0,'test'))
        assert (row.reserved_kopeks,row.llm_calls,row.calls)==(50,10,10)
        assert db.scalar(select(func.count(m.AnalyticsEvent.id)))==10
    engine.dispose()