"""One-use password recovery; synthetic identities, no email service involved."""
from datetime import timedelta
import pytest
from sqlalchemy import select
from app import models as m
from app.config import settings
from app.security import verify_password
from test_beta_emergency import env


def student(db):
    u=m.User(name='Synthetic',email='student@example.invalid',role='student',is_owner=False,beta_cohort='test',
        beta_access_until=m.utcnow()+timedelta(days=2),password_hash='!test',referral_code='S-REF',invite_code='S-INV',
        consent_pdn=True,offer_accepted=True,age_category='adult_18_plus',docs_accepted_version=settings.LEGAL_DOCS_VERSION)
    db.add(u);db.commit();return u


def issue(c,u,status=200):
    r=c.post(f'/api/beta/accounts/{u.id}/password-reset',json=dict(identity_verified=True,reason='Synthetic identity verified'))
    assert r.status_code==status,r.text
    return r.json()


def consume(c,u,code,status=200,**changes):
    r=c.post('/api/beta/password-reset',json=dict(email=u.email,code=code,password='New-Synthetic-Password-123')|changes)
    assert r.status_code==status,r.text
    return r.json()


def test_one_use_recovery_and_session_revocation(env):
    c,db,actor,_=env;u=student(db)
    response=issue(c,u);code=response['code']
    row=db.scalar(select(m.BetaPasswordReset))
    assert len(code)>30 and row.token_hash!=code and code not in str(row.__dict__)
    assert consume(c,u,code)['sessions_revoked']
    assert u.session_version==1 and verify_password('New-Synthetic-Password-123',u.password_hash)
    consume(c,u,code,403)
    assert u.session_version==1
    assert code not in str([e.meta for e in db.scalars(select(m.AuditEvent))])


def test_reissue_invalidates_old_code_and_rejects_wrong_email(env):
    c,db,_,_=env;u=student(db)
    old=issue(c,u)['code'];new=issue(c,u)['code']
    consume(c,u,old,403)
    consume(c,u,new,403,email='other@example.invalid')
    consume(c,u,new)


@pytest.mark.parametrize('bad',['expired','revoked','session_revoked','inactive','wrong_cohort','owner'])
def test_invalid_or_ineligible_recovery_is_rejected(env,bad):
    c,db,_,_=env;u=student(db);code=issue(c,u)['code'];row=db.scalar(select(m.BetaPasswordReset))
    if bad=='expired':row.expires_at=m.utcnow()-timedelta(seconds=1)
    if bad=='revoked':row.revoked_at=m.utcnow()
    if bad=='session_revoked':u.session_version+=1
    if bad=='inactive':u.is_active=False
    if bad=='wrong_cohort':u.beta_cohort='other'
    if bad=='owner':u.is_owner=True
    db.commit();consume(c,u,code,403)
    assert u.password_hash=='!test'


def test_recovery_requires_owner_verified_identity_and_strong_password(env):
    c,db,actor,_=env;u=student(db)
    assert c.post(f'/api/beta/accounts/{u.id}/password-reset',json={'identity_verified':False,'reason':'test'}).status_code==422
    issue(c,actor,404)
    code=issue(c,u)['code'];consume(c,u,code,422,password='weak')
    actor.is_owner=False;db.commit();issue(c,u,403)
    consume(c,u,code)
