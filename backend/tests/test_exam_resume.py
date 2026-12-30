"""Server persistence, timer, version withdrawal and concurrency in all eight modes."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import secrets

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, func
from sqlalchemy.orm import sessionmaker

from app import models as m
from app.config import settings
from app.database import Base, _make_engine, get_db
from app.routers import exams
from app.security import get_current_user
from app.seed import seed_database


@pytest.fixture(scope='module')
def bank(tmp_path_factory):
    engine = _make_engine('sqlite:///' + str(tmp_path_factory.mktemp('exam') / 'test.db'))
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        seed_database(db); db.commit()
    yield factory
    engine.dispose()


@pytest.fixture
def env(bank, monkeypatch):
    monkeypatch.setattr(settings, 'BETA_MODE', True)
    monkeypatch.setattr(settings, 'BETA_LOCAL_TEST', True)
    monkeypatch.setattr(settings, 'PUBLICATION_MODE', 'development')
    with bank() as db:
        suffix = secrets.token_hex(5)
        actor = m.User(name='Synthetic', email=suffix+'@example.invalid', role='student',
                       password_hash='!test', referral_code=suffix, invite_code=suffix,
                       beta_cohort='test')
        db.add(actor); db.commit()
    app = FastAPI(); app.include_router(exams.router)
    def get_test_db():
        with bank() as session:
            yield session
    app.dependency_overrides[get_db] = get_test_db
    app.dependency_overrides[get_current_user] = lambda: actor
    with TestClient(app) as client:
        yield client, bank, actor, app


def start(c, subject='math', exam_type='ege', mode='quick'):
    r = c.post('/api/exams/start', json=dict(subject=subject, exam_type=exam_type, mode=mode))
    assert r.status_code == 200, r.text
    return r.json()


def correct_answers(factory, data):
    with factory() as db:
        return [{'task_id': t['id'], 'answer': db.get(m.Task,t['id']).answer} for t in data['tasks']]


@pytest.mark.parametrize('subject,exam_type,mode',[
    (s,e,mode) for s in ('math','inf') for e in ('ege','oge') for mode in ('quick','full')])
def test_eight_modes_resume_without_browser_storage(env, subject, exam_type, mode):
    c,f,u,app=env
    data=start(c,subject,exam_type,mode); eid=data['exam_id']
    assert len(data['tasks']) == (18 if mode=='full' else 10)
    assert data['time_limit_sec']==(5400 if mode=='full' else 1800)
    assert data['deadline_at'].endswith('Z') and data['server_now'].endswith('Z')
    assert data['score_kind']=='training_percent'
    answer=correct_answers(f,data)[:1]
    r=c.put(f'/api/exams/{eid}/draft',json={'answers':answer,'expected_revision':0})
    assert r.status_code==200,r.text
    with f() as db:
        exam=db.get(m.MockExam,eid);exam.started_at-=timedelta(seconds=15);db.commit()
    with TestClient(app) as fresh:
        resumed=fresh.get(f'/api/exams/{eid}').json()
    assert resumed['answers']=={str(answer[0]['task_id']):answer[0]['answer']}
    assert resumed['draft_revision']==1 and resumed['elapsed_sec']>=15
    assert resumed['tasks']==data['tasks']
    for t in resumed['tasks']:
        assert not set(t) & {'answer','expected_answer','solution_md','digest','answer_spec'}
    result=c.post(f'/api/exams/{eid}/submit',json={'answers':[],'expected_revision':1,'elapsed_sec':0})
    assert result.status_code==200,result.text
    result=result.json(); assert result['correct_count']==1 and result['elapsed_sec']>=15
    again=c.post(f'/api/exams/{eid}/submit',json={'answers':answer}).json()
    assert again['correct_count']==1 and again['bonus_awarded']==0
    assert any(e['exam_id']==eid for e in c.get('/api/exams/history').json())
    assert not any(e['exam_id']==eid for e in c.get('/api/exams/active').json()['items'])


def test_draft_validation_and_ownership(env):
    c,f,u,app=env;data=start(c);eid=data['exam_id'];a=correct_answers(f,data)[:1]
    assert c.put(f'/api/exams/{eid}/draft',json={'answers':a*2,'expected_revision':0}).status_code==422
    assert c.put(f'/api/exams/{eid}/draft',json={'answers':[{'task_id':999999,'answer':'1'}],'expected_revision':0}).status_code==422
    assert c.put(f'/api/exams/{eid}/draft',json={'answers':a,'expected_revision':0}).status_code==200
    assert c.put(f'/api/exams/{eid}/draft',json={'answers':[],'expected_revision':0}).status_code==409
    assert c.post(f'/api/exams/{eid}/submit',json={'answers':[],'expected_revision':0}).status_code==409
    assert c.get(f'/api/exams/{eid}').json()['answers']
    original=u.id;u.id=999999
    for method,suffix,payload in [('GET','',None),('PUT','/draft',{'answers':[],'expected_revision':1}),
                                 ('POST','/submit',{'answers':[]}),('POST','/abandon',{})]:
        r=c.request(method,f'/api/exams/{eid}'+suffix,json=payload)
        assert r.status_code==404,r.text
    u.id=original


def test_expiry_uses_only_saved_answers_and_ignores_client_clock(env):
    c,f,u,_=env;data=start(c);eid=data['exam_id'];a=correct_answers(f,data)
    assert c.put(f'/api/exams/{eid}/draft',json={'answers':a[:1],'expected_revision':0}).status_code==200
    with f() as db:
        e=db.get(m.MockExam,eid);e.started_at=m.utcnow()-timedelta(seconds=1900);db.commit()
    assert c.put(f'/api/exams/{eid}/draft',json={'answers':a,'expected_revision':1}).status_code==409
    r=c.post(f'/api/exams/{eid}/submit',json={'answers':a,'elapsed_sec':1,'expected_revision':1})
    assert r.status_code==200,r.text
    assert r.json()['correct_count']==1 and r.json()['expired'] and r.json()['elapsed_sec']==1800


@pytest.mark.parametrize('field,value',[('answer','CHANGED'),('statement_md','CHANGED'),('is_active',False)])
def test_changed_or_withdrawn_task_cannot_be_resumed_or_graded(env,field,value):
    c,f,u,_=env;data=start(c);eid=data['exam_id'];tid=data['tasks'][0]['id']
    with f() as db:
        t=db.get(m.Task,tid);old=getattr(t,field);setattr(t,field,value);db.commit()
    try:
        assert c.get(f'/api/exams/{eid}').status_code==409
        assert c.post(f'/api/exams/{eid}/submit',json={'answers':[]}).status_code==409
        with f() as db:
            assert db.get(m.MockExam,eid).status=='in_progress'
        assert c.post(f'/api/exams/{eid}/abandon',json={}).status_code==200
    finally:
        with f() as db:
            setattr(db.get(m.Task,tid),field,old);db.commit()


def test_concurrent_submission_has_one_grade_and_one_set_of_attempts(env):
    c,f,u,_=env;data=start(c);eid=data['exam_id'];answers=correct_answers(f,data)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses=list(pool.map(lambda _: c.post(f'/api/exams/{eid}/submit',json={'answers':answers}),range(2)))
    assert [r.status_code for r in responses]==[200,200],[r.text for r in responses]
    assert sorted(r.json()['bonus_awarded'] for r in responses)==[0,15]
    with f() as db:
        count=db.scalar(select(func.count(m.Attempt.id)).where(m.Attempt.user_id==u.id))
        assert count==len(data['tasks'])
        notes=db.scalars(select(m.Notification).where(m.Notification.user_id==u.id,m.Notification.kind=='mock_exam')).all()
        assert len(notes)==1 and 'не официальный балл' in notes[0].body


def test_concurrent_drafts_detect_lost_updates(env):
    c,f,u,_=env;data=start(c);eid=data['exam_id']
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses=list(pool.map(lambda n:c.put(f'/api/exams/{eid}/draft',json={
            'answers':[{'task_id':data['tasks'][0]['id'],'answer':str(n)}], 'expected_revision':0}),range(2)))
    assert sorted(r.status_code for r in responses)==[200,409]
    assert c.get(f'/api/exams/{eid}').json()['draft_revision']==1