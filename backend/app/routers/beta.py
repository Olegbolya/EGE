"""Owner controls and two-party family consent in closed beta."""
from datetime import timedelta
import secrets
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select, update, or_
from sqlalchemy.orm import Session

from app import models as m
from app.beta import account_allowed, cohort, digest, make_family_code, normalize_email, purge_child_notifications
from app.beta_controls import read_controls, controls_key
from app.config import settings
from app.content_governance import log_audit_event
from app.database import get_db
from app.security import check_rate_limit, get_current_user, require_admin

router = APIRouter(prefix='/api/beta')


def member(user: m.User = Depends(get_current_user)) -> m.User:
    if not settings.BETA_MODE:
        raise HTTPException(404, 'Закрытая бета выключена.')
    return user


def owner(user: m.User = Depends(member)) -> m.User:
    if not user.is_owner or user.role != 'admin':
        raise HTTPException(403, 'Требуются права владельца.')
    return user


class InviteIn(BaseModel):
    email: str = Field(max_length=255)
    role: Literal['student', 'parent', 'admin']
    age_category: Literal['age_14_17', 'adult_18_plus']
    guardian_email: str | None = Field(default=None, max_length=255)
    consent_ref: str | None = Field(default=None, min_length=3, max_length=120)
    access_days: int = Field(default=30, ge=1, le=180)
    invitation_days: int = Field(default=7, ge=1, le=30)


def issue_invite(db: Session, actor: m.User, form: InviteIn):
    from app.beta_controls import require_invitations_open
    require_invitations_open(db)
    if not (settings.BETA_LOCAL_TEST or settings.BETA_RELEASE_READY):
        raise HTTPException(403, 'До подтверждения готовности приглашения закрыты.')
    if not settings.BETA_LOCAL_TEST:
        from app.beta import content_readiness
        if not content_readiness(db)['ready']:
            raise HTTPException(409, 'Набор материалов беты ещё не прошёл проверку выпуска.')
    email = normalize_email(form.email)
    guardian = normalize_email(form.guardian_email) if form.guardian_email else None
    if form.role != 'student' and form.age_category != 'adult_18_plus':
        raise HTTPException(400, 'Родитель и администратор должны быть совершеннолетними.')
    if form.age_category == 'age_14_17' and (not guardian or guardian == email or not form.consent_ref or not form.consent_ref.strip()):
        raise HTTPException(400, 'Для 14–17 лет владелец подтверждает полномочия родителя и фиксирует ссылку на согласие.')
    if form.age_category == 'adult_18_plus' and (guardian or form.consent_ref):
        raise HTTPException(400, 'Для совершеннолетнего не требуется согласие представителя.')
    if db.scalar(select(m.User.id).where(m.User.email == email)):
        raise HTTPException(409, 'Аккаунт уже существует.')
    now = m.utcnow()
    # Reissuing an invitation invalidates outstanding codes for this email.
    db.execute(update(m.BetaInvitation).where(m.BetaInvitation.email == email,
        m.BetaInvitation.cohort == cohort(), m.BetaInvitation.used_by.is_(None),
        m.BetaInvitation.revoked_at.is_(None)).values(revoked_at=now))
    token = secrets.token_urlsafe(32)
    row = m.BetaInvitation(token_hash=digest(token), email=email, role=form.role,
        age_category=form.age_category, cohort=cohort(), guardian_email=guardian,
        consent_ref=form.consent_ref, consent_version=settings.LEGAL_DOCS_VERSION, created_by=actor.id,
        expires_at=now + timedelta(days=min(form.invitation_days, form.access_days)),
        access_until=now + timedelta(days=form.access_days))
    db.add(row)
    db.flush()
    log_audit_event(db, actor_id=actor.id, object_type='beta_invitation', object_id=str(row.id),
        old_status=None, new_status='issued', reason='Owner issued an individual invitation')
    db.commit()
    return {'id': row.id, 'code': token, 'expires_at': row.expires_at.isoformat(), 'access_until': row.access_until.isoformat()}


@router.get('/legal/{name}')
def beta_legal(name: str):
    from app.beta import legal_document
    if not settings.BETA_MODE:
        raise HTTPException(404, 'Закрытая бета выключена.')
    return {'version': settings.LEGAL_DOCS_VERSION, 'text': legal_document(name)}


@router.get('/readiness')
def readiness(actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    from app.beta import content_readiness
    return {'synthetic_only': settings.BETA_LOCAL_TEST, 'release_acknowledged': settings.BETA_RELEASE_READY,
            'content': content_readiness(db), 'emergency': read_controls(db),
            'critical_issues': __import__('app.operations', fromlist=['critical_issues']).critical_issues(db)}


@router.post('/invitations')
def create_invite(form: InviteIn, actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    check_rate_limit(f'beta_invite:{actor.id}', 60, 60)
    return issue_invite(db, actor, form)


@router.get('/invitations')
def invitations(actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    rows = db.scalars(select(m.BetaInvitation).where(m.BetaInvitation.cohort == cohort()).order_by(m.BetaInvitation.id.desc()))
    return {'items': [{'id': r.id, 'email': r.email, 'role': r.role, 'age_category': r.age_category,
        'expires_at': r.expires_at.isoformat(), 'access_until': r.access_until.isoformat(),
        'status': 'used' if r.used_by else 'revoked' if r.revoked_at else 'expired' if r.expires_at <= m.utcnow() else 'pending'} for r in rows]}


@router.delete('/invitations/{invite_id}')
def revoke_invite(invite_id: int, actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    row = db.get(m.BetaInvitation, invite_id)
    if not row or row.cohort != cohort() or row.used_by:
        raise HTTPException(404, 'Неиспользованное приглашение не найдено.')
    row.revoked_at = m.utcnow()
    db.commit()
    return {'ok': True}


@router.get('/accounts')
def accounts(actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    return {'items': [{'id': u.id, 'email': u.email, 'role': u.role, 'is_owner': u.is_owner,
        'is_active': u.is_active, 'access_until': u.beta_access_until.isoformat() if u.beta_access_until else None,
        'access_allowed': account_allowed(u)} for u in db.scalars(select(m.User).where(m.User.beta_cohort == cohort()).order_by(m.User.id))]}


class AccessIn(BaseModel):
    active: bool


def managed_account(db, user_id):
    u = db.get(m.User, user_id)
    if not u or u.beta_cohort != cohort() or u.is_owner:
        raise HTTPException(404, 'Управляемый участник не найден.')
    return u


@router.patch('/accounts/{user_id}')
def change_access(user_id: int, form: AccessIn, actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    u = managed_account(db, user_id)
    old = u.is_active
    u.is_active = form.active
    u.session_version += 1
    if not form.active:
        if u.role == 'student':
            purge_child_notifications(db, u.id)
        elif u.role == 'parent':
            db.execute(delete(m.Notification).where(m.Notification.user_id == u.id, m.Notification.action_tab == 'parent'))
    log_audit_event(db, actor_id=actor.id, object_type='beta_account', object_id=str(u.id),
        old_status=str(old), new_status=str(u.is_active), reason='Owner changed access; sessions revoked')
    db.commit()
    return {'ok': True}


@router.post('/accounts/{user_id}/revoke-sessions')
def revoke_sessions(user_id: int, actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    u = managed_account(db, user_id)
    u.session_version += 1
    db.commit()
    return {'ok': True}


class ResetIn(BaseModel):
    confirm: Literal[True]


@router.post('/accounts/{user_id}/reset-progress')
def reset_progress(user_id: int, form: ResetIn, actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    u = managed_account(db, user_id)
    if u.role != 'student' or u.is_active:
        raise HTTPException(409, 'Сначала отключите аккаунт ученика; после сброса включите заново.')
    purge_child_notifications(db, u.id)
    # Keep identity, consent, family relationship, feedback, private chat and bookmarks.
    for model in (m.Attempt, m.TestSubmission, m.AssessmentSession, m.SpacedReview, m.LectureCompletion,
                  m.MockExam, m.UserAchievement, m.BonusLedger, m.Notification):
        db.execute(delete(model).where(model.user_id == u.id))
    db.execute(delete(m.AnalyticsEvent).where(m.AnalyticsEvent.user_id == u.id,
        or_(m.AnalyticsEvent.event.like("task_hint:%"), m.AnalyticsEvent.event.in_(["diagnostic_complete", "part2_demo_check"]))))
    u.diag = None
    u.route_prefs = None
    u.bonus_points = 0
    u.streak_days = 0
    u.last_active_date = None
    u.session_version += 1
    log_audit_event(db, actor_id=actor.id, object_type='beta_account', object_id=str(u.id),
        old_status='progress', new_status='reset', reason='Explicit owner reset of learning progress')
    db.commit()
    return {'ok': True}


def request_family(db, parent, child):
    if child.beta_guardian_email and child.beta_guardian_email != parent.email:
        raise HTTPException(404, 'Ученик не найден или связь недоступна.')
    if not account_allowed(child) or child.role != 'student':
        raise HTTPException(404, 'Ученик не найден или связь недоступна.')
    row = db.scalar(select(m.BetaFamilyRequest).where(m.BetaFamilyRequest.parent_id == parent.id,
        m.BetaFamilyRequest.child_id == child.id))
    if row:
        if row.status in ('pending', 'approved'):
            return {'status': row.status, 'request_id': row.id}
        raise HTTPException(409, 'Ученик отклонил или отозвал запрос. Попросите его создать новый код.')
    row = m.BetaFamilyRequest(parent_id=parent.id, child_id=child.id)
    db.add(row)
    db.commit()
    return {'status': 'pending', 'request_id': row.id}


@router.get('/family')
def family_requests(user: m.User = Depends(member), db: Session = Depends(get_db)):
    if user.role not in ('parent', 'student'):
        raise HTTPException(403, 'Только семейные кабинеты.')
    field = m.BetaFamilyRequest.child_id if user.role == 'student' else m.BetaFamilyRequest.parent_id
    rows = db.scalars(select(m.BetaFamilyRequest).where(field == user.id).order_by(m.BetaFamilyRequest.id.desc()))
    items = []
    for r in rows:
        other = db.get(m.User, r.parent_id if user.role == 'student' else r.child_id)
        if not other or not account_allowed(other):
            continue
        items.append({'id': r.id, 'status': r.status, 'other_id': other.id if user.role == 'student' or r.status == 'approved' else None,
            'name': other.name if user.role == 'student' or r.status == 'approved' else None,
            'email': other.email if user.role == 'student' else None})
    return {'items': items}


class DecisionIn(BaseModel):
    approve: bool
    share_statistics: bool = False


@router.post('/family/{request_id}/decision')
def family_decision(request_id: int, form: DecisionIn, user: m.User = Depends(member), db: Session = Depends(get_db)):
    row = db.get(m.BetaFamilyRequest, request_id)
    if user.role != 'student' or not row or row.child_id != user.id or row.status != 'pending':
        raise HTTPException(404, 'Ожидающий запрос не найден.')
    parent = db.get(m.User, row.parent_id)
    if not parent or parent.role != 'parent' or not account_allowed(parent):
        raise HTTPException(403, 'Родитель недоступен.')
    if form.approve and not form.share_statistics:
        raise HTTPException(400, 'Разрешите передачу статистики или отклоните запрос.')
    if db.execute(update(m.BetaFamilyRequest).where(m.BetaFamilyRequest.id == row.id,
            m.BetaFamilyRequest.status == 'pending').values(status='approved' if form.approve else 'rejected',
            decided_at=m.utcnow())).rowcount != 1:
        raise HTTPException(409, 'Запрос уже обработан.')
    if form.approve:
        already_linked = db.scalar(select(m.ParentLink.id).where(m.ParentLink.child_id == user.id).limit(1))
        if not db.scalar(select(m.ParentLink.id).where(m.ParentLink.parent_id == parent.id, m.ParentLink.child_id == user.id)):
            db.add(m.ParentLink(parent_id=parent.id, child_id=user.id))
        if not already_linked:
            user.parent_stats_enabled = True
    db.commit()
    return {'ok': True, 'status': 'approved' if form.approve else 'rejected'}


@router.post('/family/rotate-code')
def rotate_family_code(user: m.User = Depends(member), db: Session = Depends(get_db)):
    if user.role != 'student':
        raise HTTPException(403, 'Только ученик.')
    user.invite_code = make_family_code()
    db.execute(delete(m.BetaFamilyRequest).where(m.BetaFamilyRequest.child_id == user.id,
        m.BetaFamilyRequest.status.in_(['pending', 'rejected', 'revoked'])))
    db.commit()
    return {'code': user.invite_code}


@router.get('/spend')
def spending(user: m.User = Depends(owner), db: Session = Depends(get_db)):
    rows = db.scalars(select(m.BetaDailySpend).where(m.BetaDailySpend.cohort == cohort(), m.BetaDailySpend.day == m.utcnow().date()))
    return {'day_utc': str(m.utcnow().date()), 'daily_limit_kopeks': settings.BETA_DAILY_LIMIT_KOPEKS,
        'user_daily_limit_kopeks': settings.BETA_USER_DAILY_LIMIT_KOPEKS, 'external_llm_enabled': settings.BETA_LLM_ENABLED,
        'tts_enabled': settings.BETA_TTS_ENABLED, 'items': [{'user_id': r.user_id, 'reserved_kopeks': r.reserved_kopeks,
        'calls': r.calls, 'llm_reserved_kopeks': r.llm_reserved_kopeks, 'tts_reserved_kopeks': r.tts_reserved_kopeks,
        'unclassified_reserved_kopeks': r.reserved_kopeks-r.llm_reserved_kopeks-r.tts_reserved_kopeks,
        'llm_calls': r.llm_calls, 'tts_calls': r.tts_calls} for r in rows], 'cost_kind': 'upper_bound_reservation_not_invoice'}


class ControlsIn(BaseModel):
    invitations_paused: bool = Field(strict=True)
    external_calls_paused: bool = Field(strict=True)
    reason: str = Field(min_length=3, max_length=1000)


@router.get('/controls')
def controls(actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    return read_controls(db)


@router.patch('/controls')
def change_controls(form: ControlsIn, actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    if len(form.reason.strip()) < 3:
        raise HTTPException(422, 'A meaningful reason is required.')
    old = read_controls(db)
    value = form.model_dump(exclude={'reason'})
    row = db.get(m.PlatformSetting, controls_key())
    if row is None:
        db.add(m.PlatformSetting(key=controls_key(), value=value))
    else:
        row.value = value
        row.updated_at = m.utcnow()
    log_audit_event(db, actor_id=actor.id, object_type='beta_controls', object_id=controls_key(),
        old_status=str(old), new_status=str(value), reason=form.reason.strip())
    db.commit()
    return read_controls(db)


class RecoveryIssueIn(BaseModel):
    identity_verified: Literal[True]
    reason: str = Field(min_length=3, max_length=1000)
    expires_minutes: int = Field(default=30, ge=5, le=60)


class RecoveryUseIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    code: str = Field(min_length=20, max_length=128)
    password: str = Field(min_length=12, max_length=128)


@router.post('/accounts/{user_id}/password-reset')
def issue_password_reset(user_id: int, form: RecoveryIssueIn, actor: m.User = Depends(owner), db: Session = Depends(get_db)):
    check_rate_limit(f'beta_recovery_owner:{actor.id}', 20, 60)
    user = managed_account(db, user_id)
    if not account_allowed(user) or len(form.reason.strip()) < 3:
        raise HTTPException(409, 'Recovery requires an active eligible member and a documented identity check.')
    # Lock the account so reissuing codes and consuming a code cannot race on PostgreSQL.
    db.execute(select(m.User.id).where(m.User.id == user.id).with_for_update()).first()
    now = m.utcnow()
    db.execute(update(m.BetaPasswordReset).where(m.BetaPasswordReset.user_id == user.id,
        m.BetaPasswordReset.used_at.is_(None), m.BetaPasswordReset.revoked_at.is_(None)).values(revoked_at=now))
    token = secrets.token_urlsafe(32)
    row = m.BetaPasswordReset(user_id=user.id, token_hash=digest(token), created_by=actor.id,
        cohort=cohort(), session_version=user.session_version, expires_at=now + timedelta(minutes=form.expires_minutes))
    db.add(row); db.flush()
    log_audit_event(db, actor_id=actor.id, object_type='beta_recovery', object_id=str(row.id),
        new_status='issued', reason=form.reason.strip(), meta={'user_id':user.id, 'identity_verified':True})
    db.commit()
    return {'code':token, 'expires_at':row.expires_at.isoformat(), 'user_id':user.id}


@router.post('/password-reset')
def use_password_reset(form: RecoveryUseIn, db: Session = Depends(get_db)):
    if not settings.BETA_MODE:
        raise HTTPException(404, 'Closed beta is disabled.')
    email = normalize_email(form.email)
    check_rate_limit('beta_recovery_global', 120, 60)
    check_rate_limit('beta_recovery:' + digest(email), 12, 60)
    user = db.scalar(select(m.User).where(m.User.email == email).with_for_update())
    now = m.utcnow()
    row = db.scalar(select(m.BetaPasswordReset).where(m.BetaPasswordReset.token_hash == digest(form.code),
        m.BetaPasswordReset.cohort == cohort(), m.BetaPasswordReset.used_at.is_(None),
        m.BetaPasswordReset.revoked_at.is_(None), m.BetaPasswordReset.expires_at > now))
    if not user or user.is_owner or not account_allowed(user) or not row or row.user_id != user.id or row.session_version != user.session_version:
        raise HTTPException(403, 'Invalid or expired recovery code. Contact the beta owner.')
    # Do expensive hashing only after validating the high-entropy code, before consuming it.
    from app.security import hash_password
    password_hash = hash_password(form.password)
    changed = db.execute(update(m.BetaPasswordReset).where(m.BetaPasswordReset.id == row.id,
        m.BetaPasswordReset.used_at.is_(None), m.BetaPasswordReset.revoked_at.is_(None),
        m.BetaPasswordReset.expires_at > m.utcnow()).values(used_at=m.utcnow()))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(403, 'Invalid or expired recovery code. Contact the beta owner.')
    user.password_hash = password_hash
    user.session_version += 1
    db.execute(update(m.BetaPasswordReset).where(m.BetaPasswordReset.user_id == user.id,
        m.BetaPasswordReset.id != row.id, m.BetaPasswordReset.used_at.is_(None)).values(revoked_at=m.utcnow()))
    log_audit_event(db, actor_id=user.id, object_type='beta_recovery', object_id=str(row.id),
        new_status='consumed', reason='One-use recovery completed; previous sessions revoked')
    db.commit()
    return {'ok':True, 'sessions_revoked':True}
