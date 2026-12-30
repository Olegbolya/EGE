"""Exactly-once controls and one scheduled review across independent tabs."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from sqlalchemy import select, func
from app import models as m
from app.routers import learning, parent
from app.security import get_optional_user
from app.config import settings
from test_exam_resume import env, bank, correct_answers


def prepare(env):
    c,f,u,app=env
    u.beta_access_until=m.utcnow()+timedelta(days=1)
    u.consent_pdn=True;u.offer_accepted=True;u.docs_accepted_version=settings.LEGAL_DOCS_VERSION
    app.include_router(learning.router)
    app.dependency_overrides[get_optional_user]=lambda:u
    return c,f,u


def get(c,topic='math-2'):
    r=c.get('/api/topics/'+topic+'/test');assert r.status_code==200,r.text
    assert r.json()['is_graded'],r.text
    return r.json()


def test_concurrent_control_submission_exactly_once(env):
    c,f,u=prepare(env);data=get(c);answers=correct_answers(f,data)
    body={'assessment_id':data['assessment_id'],'answers':answers}
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(lambda _:c.post('/api/topics/math-2/test/submit',json=body),range(2)))
    assert [r.status_code for r in rows]==[200,200],[r.text for r in rows]
    assert sorted(r.json()['bonus_awarded'] for r in rows)==[0,10]
    with f() as db:
        assert db.scalar(select(func.count(m.TestSubmission.id)).where(m.TestSubmission.user_id==u.id))==1
        assert db.scalar(select(func.count(m.Attempt.id)).where(m.Attempt.user_id==u.id))==9
        assert db.scalar(select(func.count(m.BonusLedger.id)).where(m.BonusLedger.user_id==u.id,m.BonusLedger.reason=='test_passed'))==1


def test_two_review_tabs_do_not_advance_interval_twice(env):
    c,f,u=prepare(env);data=get(c)
    r=c.post('/api/topics/math-2/test/submit',json={'assessment_id':data['assessment_id'],'answers':correct_answers(f,data)})
    assert r.status_code==200,r.text
    with f() as db:
        review=db.scalar(select(m.SpacedReview).where(m.SpacedReview.user_id==u.id,m.SpacedReview.topic_id=='math-2'))
        stage=review.stage;review.next_review_at=m.utcnow()-timedelta(seconds=1);db.commit()
    variants=[get(c),get(c)]
    assert all(v['is_spaced_review'] and not v['new_attestation'] for v in variants)
    answer_sets={v['assessment_id']:correct_answers(f,v) for v in variants}
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(lambda v:c.post('/api/topics/math-2/test/submit',json={'assessment_id':v['assessment_id'],'answers':answer_sets[v['assessment_id']]}),variants))
    assert sorted(r.status_code for r in rows)==[200,409],[r.text for r in rows]
    done=next(r.json() for r in rows if r.status_code==200)
    assert done['bonus_awarded']==0 and not done['new_attestation'] and done['assessment_kind']=='spaced_review'
    with f() as db:
        review=db.scalar(select(m.SpacedReview).where(m.SpacedReview.user_id==u.id,m.SpacedReview.topic_id=='math-2'))
        assert review.stage==stage+1
        assert db.scalar(select(func.count(m.TestSubmission.id)).where(m.TestSubmission.user_id==u.id))==2


def test_diagnostic_rejects_duplicate_or_other_exam_tasks(env,monkeypatch):
    c,f,u=prepare(env);c.app.include_router(parent.router)
    monkeypatch.setattr(parent,'check_rate_limit',lambda *a:None)
    r=c.get('/api/diagnostic/start?exam_type=ege&subjects=math');assert r.status_code==200,r.text
    task=r.json()['tasks'][0]
    item={'task_id':task['id'],'answer':'synthetic'}
    assert c.post('/api/diagnostic/submit',json={'exam_type':'ege','answers':[item,item]}).status_code==422
    assert c.post('/api/diagnostic/submit',json={'exam_type':'oge','answers':[item]}).status_code==422
