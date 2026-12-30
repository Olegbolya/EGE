"""Synthetic application erasure, fail-closed storage and post-restore deletion replay."""
from contextlib import closing
import json
from datetime import timedelta
from pathlib import Path
import shutil
import sqlite3

import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, func
from sqlalchemy.orm import sessionmaker

from app import models as m
from app.config import settings
from app.database import Base, _make_engine, get_db
from app.routers import privacy
from app.security import get_current_user, hash_password
from app.privacy import replay_erasure_ledger

PASSWORD='Synthetic-Password-123'


@pytest.fixture
def env(tmp_path,monkeypatch):
    monkeypatch.setattr(privacy, 'check_rate_limit', lambda *args: None)
    for key,value in dict(BETA_MODE=True,BETA_LOCAL_TEST=True,MEDIA_DIR=str(tmp_path/'media'),
                          BETA_ERASURE_LEDGER_DIR=str(tmp_path/'independent-ledger'),
                          BETA_ERASURE_LEDGER_KEY=Fernet.generate_key().decode(),
                          BETA_BACKUP_RETENTION_DAYS=14).items():
        monkeypatch.setattr(settings,key,value)
    source=tmp_path/'source.db';engine=_make_engine('sqlite:///'+str(source))
    Base.metadata.create_all(engine);factory=sessionmaker(bind=engine,expire_on_commit=False)
    users=[]
    with factory() as db:
        for name,role,owner in [('owner','admin',True),('pupil','student',False),('other','student',False),('parent','parent',False)]:
            user=m.User(name=name,email=name+'@example.invalid',role=role,is_owner=owner,
                beta_cohort='test',password_hash=hash_password(PASSWORD),referral_code=name,invite_code=name)
            db.add(user);users.append(user)
        db.commit()
    state={'actor':users[1]}
    app=FastAPI();app.include_router(privacy.router)
    def get_test_db():
        with factory() as db: yield db
    app.dependency_overrides[get_db]=get_test_db
    app.dependency_overrides[get_current_user]=lambda:state['actor']
    with TestClient(app) as c:
        yield c,factory,users,state,tmp_path,source
    engine.dispose()


def request(c):
    r=c.post('/api/privacy/erasure',json={'password':PASSWORD,'confirmation':'DELETE'})
    assert r.status_code==200,r.text
    return r.json()['request_id']


def execute(env,rid,status=200):
    c,f,users,state,*_=env;state['actor']=users[0]
    r=c.post(f'/api/beta/erasure-requests/{rid}/execute',json={'identity_verified':True,'confirmation':'DELETE'})
    assert r.status_code==status,r.text
    return r.json()


def populate(env):
    c,f,users,state,tmp,source=env;u=users[1];other=users[2];parent=users[3]
    with f() as db:
        db.add(m.Topic(id='test',subject='math',title='Synthetic'))
        db.flush()
        task=m.Task(topic_id='test',subject='math',kim_number='1',statement_md='Synthetic',answer='1',solution_md='1')
        db.add(task);db.flush()
        for user in (u,other):
            db.add_all([
                m.Attempt(user_id=user.id,task_id=task.id,topic_id='test',user_answer='1',correct=True),
                m.TutorMessage(user_id=user.id,subject='math',role='user',mascot='pifagor',content='Private '+user.email),
                m.AnalyticsEvent(user_id=user.id,event='test',meta={'email':user.email}),
                m.Bookmark(user_id=user.id,kind='task',ref_id=str(task.id),note=user.email),
                m.Notification(user_id=user.id,kind='system',title='Synthetic',body=user.email),
                m.BetaDailySpend(day=m.utcnow().date(),user_id=user.id,cohort='test',reserved_kopeks=4),
                m.MockExam(user_id=user.id,subject='math',exam_type='ege',task_ids=[task.id]),
                m.ContentIssueReport(user_id=user.id,ticket_number='ISSUE-'+str(user.id),comment=user.email),
                m.Lead(ticket_number='LEAD-'+str(user.id),kind='beta_feedback',email='',message='Issue',meta={'user_id':user.id,'cohort':'test'}),
                m.AuditEvent(actor_id=users[0].id,object_type='beta_account',object_id=str(user.id),reason='Test'),
                m.RateLimitEvent(bucket='tutor_chat:'+str(user.id)),
            ])
        db.add(m.BetaDailySpend(day=m.utcnow().date(),user_id=0,cohort='test',reserved_kopeks=8))
        db.add(m.ParentLink(parent_id=parent.id,child_id=u.id))
        db.add(m.BetaFamilyRequest(parent_id=parent.id,child_id=u.id,status='approved'))
        db.add(m.Notification(user_id=parent.id,child_id=u.id,title='Report',body='Private child'))
        db.add(m.BetaInvitation(token_hash='A'*64,email=u.email,role='student',age_category='adult_18_plus',
            cohort='test',consent_version='test',created_by=users[0].id,used_by=u.id,
            expires_at=m.utcnow()+timedelta(days=1),access_until=m.utcnow()+timedelta(days=2)))
        db.add(m.BetaPasswordReset(token_hash='B'*64,user_id=u.id,created_by=users[0].id,cohort='test',
            session_version=0,expires_at=m.utcnow()+timedelta(hours=1)))
        db.commit()
    for user in (u,other):
        media=tmp/'media'/'users'/str(user.id);media.mkdir(parents=True)
        (media/'photo.png').write_bytes(b'synthetic-not-real-image')


def test_owned_data_and_files_are_removed_other_family_survives(env):
    c,f,users,state,tmp,_=env;populate(env);rid=request(c)
    assert request(c)==rid
    result=execute(env,rid)
    assert result['scope']=='application_database_and_managed_files' and result['managed_files_removed']==1
    assert result['deleted_rows']['users']==1
    uid=users[1].id;other=users[2].id
    with f() as db:
        assert db.get(m.User,uid) is None and db.get(m.User,other) is not None
        for table in Base.metadata.sorted_tables:
            if table.name in {'users','data_erasure_requests'}: continue
            for column in table.c:
                if any(fk.target_fullname=='users.id' for fk in column.foreign_keys):
                    assert db.scalar(select(func.count()).select_from(table).where(column==uid))==0,(table.name,column.name)
        assert db.scalar(select(func.count(m.TutorMessage.id)).where(m.TutorMessage.user_id==other))==1
        assert db.scalar(select(func.count(m.Lead.id)))==1
        assert db.scalar(select(func.count(m.AuditEvent.id)))==1
        assert db.scalar(select(func.count(m.RateLimitEvent.id)))==1
        assert db.scalar(select(func.count(m.BetaDailySpend.user_id)))==2  # other + non-identifying global budget
        receipt=db.get(m.DataErasureRequest,rid)
        assert receipt.user_id is None and receipt.state=='completed'
        assert users[1].email not in json.dumps(receipt.receipt)
    assert not (tmp/'media'/'users'/str(uid)).exists()
    assert (tmp/'media'/'users'/str(other)/'photo.png').is_file()
    encrypted=(tmp/'independent-ledger'/f'{rid}.fernet').read_bytes()
    assert users[1].email.encode() not in encrypted
    assert execute(env,rid)==result


def test_password_owner_role_and_cohort_required(env):
    c,f,users,state,*_=env
    assert c.post('/api/privacy/erasure',json={'password':'wrong','confirmation':'DELETE'}).status_code==403
    rid=request(c)
    assert c.get('/api/beta/erasure-requests').status_code==403
    assert c.post(f'/api/beta/erasure-requests/{rid}/execute',json={'identity_verified':True,'confirmation':'DELETE'}).status_code==403
    state['actor']=users[0]
    assert c.post('/api/privacy/erasure',json={'password':PASSWORD,'confirmation':'DELETE'}).status_code==403
    assert c.post(f'/api/beta/erasure-requests/{rid}/execute',json={'identity_verified':False,'confirmation':'DELETE'}).status_code==422
    with f() as db: db.get(m.DataErasureRequest,rid).cohort='real';db.commit()
    execute(env,rid,404)


def test_missing_ledger_does_not_change_account(env,monkeypatch):
    c,f,users,state,*_=env;rid=request(c)
    monkeypatch.setattr(settings,'BETA_ERASURE_LEDGER_KEY','')
    execute(env,rid,503)
    with f() as db:
        assert db.get(m.User,users[1].id).is_active
        assert db.get(m.DataErasureRequest,rid).state=='requested'


def test_symlink_blocks_files_and_retry_succeeds(env):
    c,f,users,state,tmp,_=env;rid=request(c)
    outside=tmp/'outside';outside.mkdir();(outside/'keep.txt').write_text('keep')
    usersdir=tmp/'media'/'users';usersdir.mkdir(parents=True)
    (usersdir/str(users[1].id)).symlink_to(outside,target_is_directory=True)
    execute(env,rid,503)
    assert (outside/'keep.txt').read_text()=='keep'
    with f() as db:
        assert not db.get(m.User,users[1].id).is_active
        assert db.get(m.DataErasureRequest,rid).state=='files_pending'
    (usersdir/str(users[1].id)).unlink()
    execute(env,rid)
    assert (outside/'keep.txt').exists()


def test_financial_documents_block_automatic_erasure(env):
    c,f,users,state,*_=env;rid=request(c)
    with f() as db:
        db.add(m.Order(order_number='SYNTHETIC',buyer_id=users[1].id,beneficiary_id=users[1].id,
            tariff_code='test',tariff_title='test',base_price_rub=1,final_price_rub=1))
        db.commit()
    execute(env,rid,409)
    with f() as db: assert db.get(m.User,users[1].id).is_active


def test_parent_erasure_suspends_minor_without_deleting_child(env):
    c,f,users,state,*_=env
    with f() as db:
        child=db.get(m.User,users[1].id);child.age_category='age_14_17';child.beta_guardian_email=users[3].email
        db.add(m.ParentLink(parent_id=users[3].id,child_id=child.id));db.commit()
    state['actor']=users[3];rid=request(c);result=execute(env,rid)
    assert result['related_minor_access_suspended']==1
    with f() as db:
        child=db.get(m.User,users[1].id)
        assert child and not child.is_active and child.beta_guardian_email is None
        assert db.get(m.User,users[2].id).is_active


def test_restore_replays_independent_erasure_tombstones(env):
    c,f,users,state,tmp,source=env;populate(env);rid=request(c)
    restored=tmp/'restored.db'
    with closing(sqlite3.connect(source)) as src, src, closing(sqlite3.connect(restored)) as dst, dst: src.backup(dst)
    shutil.copytree(tmp/'media',tmp/'restored-media')
    execute(env,rid)
    engine=_make_engine('sqlite:///'+str(restored));factory=sessionmaker(bind=engine)
    with factory() as db:
        assert db.get(m.User,users[1].id) is not None
        result=replay_erasure_ledger(db,tmp/'restored-media')
        assert result['erased']==1
        assert db.get(m.User,users[1].id) is None
        assert db.get(m.User,users[2].id) is not None
        assert replay_erasure_ledger(db,tmp/'restored-media')['erased']==0
    assert not (tmp/'restored-media'/'users'/str(users[1].id)).exists()
    engine.dispose()


def test_ledger_corruption_is_not_ignored(env):
    c,f,users,state,tmp,_=env;rid=request(c)
    ledger=tmp/'independent-ledger';ledger.mkdir()
    (ledger/f'{rid}.fernet').write_bytes(b'corrupted')
    execute(env,rid,503)
    with f() as db: assert db.get(m.User,users[1].id).is_active

def test_erasure_password_limits_and_rate_limit_are_enforced(env,monkeypatch):
    from fastapi import HTTPException
    c,*_=env
    assert c.post('/api/privacy/erasure',json={'password':'x'*129,'confirmation':'DELETE'}).status_code==422
    def limit(*args):
        assert args[1:]==(10,300)
        raise HTTPException(429,'Synthetic limit')
    monkeypatch.setattr(privacy,'check_rate_limit',limit)
    assert c.post('/api/privacy/erasure',json={'password':PASSWORD,'confirmation':'DELETE'}).status_code==429
