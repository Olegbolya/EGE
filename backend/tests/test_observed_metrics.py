from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import pytest
from sqlalchemy.orm import sessionmaker
from app.database import Base, _make_engine
from app import models as m
from app.observed_metrics import weekly_observations, training_accuracy

@pytest.fixture
def metrics(tmp_path):
    engine = _make_engine('sqlite:///' + str(tmp_path / 'metrics.db'))
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as db:
        u=m.User(name='Synthetic',email='metrics@example.invalid',password_hash='!',role='student',
                 referral_code='M1',invite_code='M1',exam_type='ege')
        other=m.User(name='Other',email='other@example.invalid',password_hash='!',role='student',
                 referral_code='M2',invite_code='M2',exam_type='ege')
        db.add_all([u,other]);db.flush()
        for tid,subj,exam in [('math-1','math','ege'),('inf-1','inf','ege'),('oge-math-1','math','oge')]:
            db.add(m.Topic(id=tid,subject=subj,exam_type=exam,title=tid));db.flush()
            db.add(m.Task(topic_id=tid,subject=subj,exam_type=exam,kim_number='1',statement_md='1+1',
                          answer='2',solution_md='2'))
        db.commit()
        yield db,u,other
    engine.dispose()

def add(db,u,tid,when,correct):
    from sqlalchemy import select
    task=db.scalar(select(m.Task).where(m.Task.topic_id==tid))
    db.add(m.Attempt(user_id=u.id,task_id=task.id,topic_id=tid,user_answer='synthetic',correct=correct,created_at=when))
    db.commit()

def test_empty_history_is_null_not_invented_scores(metrics):
    db,u,_=metrics;now=datetime(2026,12,30,12)
    rows=weekly_observations(db,u,now)
    assert len(rows)==4 and all(r['score_math'] is None and r['score_inf'] is None for r in rows)
    assert training_accuracy(db,u)=={'math':None,'inf':None}

def test_actual_weekly_answers_track_and_user_isolation(metrics):
    db,u,other=metrics;now=datetime(2026,12,30,12)
    add(db,u,'math-1',now-timedelta(days=20),False)
    add(db,u,'math-1',now-timedelta(days=1),True)
    add(db,u,'math-1',now-timedelta(days=1),False)
    add(db,u,'inf-1',now-timedelta(days=1),True)
    add(db,u,'oge-math-1',now-timedelta(days=1),True)
    add(db,other,'math-1',now-timedelta(days=1),True)
    rows=weekly_observations(db,u,now)
    assert sum(r['attempts'] for r in rows)==4
    assert rows[-1]['score_math']==50 and rows[-1]['score_inf']==100
    assert rows[-2]['score_math'] is None
    assert any(r['score_math']==0 for r in rows)
    assert training_accuracy(db,u)=={'math':33,'inf':100}
    u.exam_type='oge'
    assert training_accuracy(db,u)=={'math':100,'inf':None}

def test_utc_boundary_no_double_count_and_no_future(metrics):
    db,u,_=metrics;now=datetime(2026,12,30,12,tzinfo=timezone.utc)
    edge=datetime(2026,12,24)
    add(db,u,'math-1',edge-timedelta(microseconds=1),False)
    add(db,u,'math-1',edge,True)
    add(db,u,'math-1',datetime(2026,12,31),True)
    rows=weekly_observations(db,u,now)
    assert rows[-2]['score_math']==0 and rows[-1]['score_math']==100
    assert sum(r['attempts'] for r in rows)==2
