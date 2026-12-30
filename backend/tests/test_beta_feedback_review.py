"""Triage does not grant content approval or leak cross-cohort tickets."""
from sqlalchemy import select, func
from app import models as m
from app.database import get_db
from app.routers import feedback_review
from app.security import require_admin, get_current_user
from test_beta_emergency import env


def ticket(env,cohort='test'):
    c,db,actor,_=env
    if not getattr(c.app.state, 'feedback_registered', False):
        c.app.state.feedback_registered = True
        c.app.include_router(feedback_review.router)
        c.app.dependency_overrides[require_admin]=lambda:actor
    row=m.Lead(ticket_number='SYNTHETIC-'+cohort,kind='beta_feedback',email='',message='Synthetic bug',
               meta={'cohort':cohort,'topic_id':'oge-math-1','segment_id':'test-segment','second':1.2,'content_version_id':7})
    db.add(row);db.commit();return row


def step(c,row,status,expected=200,**extra):
    r=c.patch(f'/api/admin/feedback/{row.id}',json={'status':status,'reason':'Synthetic retest','priority':'normal','reproduction_steps':'Open the synthetic topic, reproduce the reported action'}|extra)
    assert r.status_code==expected,r.text
    return r.json()


def test_feedback_fix_retest_reopen_preserves_context(env):
    c,db,actor,_=env;row=ticket(env)
    step(c,row,'in_progress')
    step(c,row,'fixed',fix_ref='source-revision-test')
    result=step(c,row,'verified',verification='Repeat steps on mobile-sized viewport; correct result')
    assert result['meta']['content_version_id']==7 and result['meta']['second']==1.2
    assert len(result['meta']['triage_history'])==3
    assert result['meta']['triage']['actor_id']==actor.id
    assert db.scalar(select(func.count(m.ContentRelease.id)))==0
    assert db.scalar(select(func.count(m.AuditEvent.id)))==3
    reopened=step(c,row,'in_progress')
    assert reopened['meta']['triage']['verification'] is None


def test_cannot_claim_fixed_or_verified_without_evidence(env):
    c,_,_,_=env;row=ticket(env)
    step(c,row,'verified',409,verification='test')
    step(c,row,'fixed',409,fix_ref='test')
    step(c,row,'in_progress')
    step(c,row,'fixed',422)
    step(c,row,'fixed',fix_ref='test')
    step(c,row,'verified',422)


def test_feedback_review_scoped_and_requires_admin(env):
    c,_,_,_=env;row=ticket(env,'other')
    step(c,row,'in_progress',404)
    c.app.dependency_overrides.pop(require_admin)
    c.app.dependency_overrides.pop(get_current_user)
    step(c,row,'in_progress',401)


def test_critical_issue_blocks_expansion_until_verified(env):
    from app.beta_controls import require_invitations_open
    from fastapi import HTTPException
    import pytest
    c,db,actor,_=env;row=ticket(env)
    result=step(c,row,'in_progress',priority='critical')
    assert result['meta']['triage']['assignee_id']==actor.id
    with pytest.raises(HTTPException):require_invitations_open(db)
    step(c,row,'fixed',409,priority='normal',fix_ref='test-change')
    step(c,row,'fixed',priority='critical',fix_ref='test-change')
    with pytest.raises(HTTPException):require_invitations_open(db)
    step(c,row,'verified',priority='critical',verification='Repeated original steps on the changed build')
    require_invitations_open(db)
    step(c,row,'in_progress',priority='critical')
    with pytest.raises(HTTPException):require_invitations_open(db)


def test_reproduction_and_valid_assignee_required(env):
    c,db,actor,_=env;row=ticket(env)
    r=c.patch(f'/api/admin/feedback/{row.id}',json={'status':'in_progress','reason':'test'})
    assert r.status_code==422
    step(c,row,'in_progress',422,assignee_id=999999)
    other=m.User(name='Other',email='other@example.invalid',role='admin',beta_cohort='other',password_hash='!',referral_code='other',invite_code='other')
    db.add(other);db.commit()
    step(c,row,'in_progress',422,assignee_id=other.id)
    step(c,row,'in_progress',assignee_id=actor.id)
