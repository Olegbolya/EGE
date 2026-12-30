"""Closed beta policies. No automatic rights approval or external child-data transfer."""
from datetime import timedelta
import hashlib
import re
import secrets
from urllib.parse import urlsplit
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models import BetaInvitation, BetaDailySpend, Notification, ParentLink, User, utcnow


def cohort() -> str:
    return 'test' if settings.BETA_LOCAL_TEST else 'beta'


def demo_email(email: str) -> bool:
    return email.lower().endswith('@demo.bezshpor.ru')


def normalize_email(email: str) -> str:
    email = email.strip().lower()
    if len(email) > 255 or not re.fullmatch(r'[^\s@:]+@[^\s@:]+\.[^\s@:]+', email) or demo_email(email):
        raise HTTPException(400, 'Укажите индивидуальный адрес электронной почты.')
    return email


def account_allowed(user: User | None) -> bool:
    if not user or not user.is_active:
        return False
    if not settings.BETA_MODE:
        return user.beta_cohort is None  # Legacy mode preserves existing sessions; beta rejects them entirely.
    if demo_email(user.email) or user.beta_cohort != cohort():
        return False
    if user.is_owner and user.role == 'admin':
        return True
    if not settings.BETA_LOCAL_TEST and not settings.BETA_RELEASE_READY:
        return False
    if not user.beta_access_until or user.beta_access_until <= utcnow():
        return False
    if not user.consent_pdn or not user.offer_accepted or user.docs_accepted_version != settings.LEGAL_DOCS_VERSION:
        return False
    if user.age_category == 'under_14' or (user.role != 'student' and user.age_category != 'adult_18_plus'):
        return False
    if user.age_category == 'age_14_17':
        return bool(user.beta_guardian_email and user.consent_parent and user.parent_consent_status == 'verified'
                    and user.parent_consent_version == settings.LEGAL_DOCS_VERSION)
    return True


LEGAL_FILES = {'terms': 'terms.txt', 'privacy': 'privacy.txt', 'consent': 'consent.txt'}


def legal_document(name: str) -> str:
    if name not in LEGAL_FILES:
        raise HTTPException(404, 'Документ не найден.')
    if settings.BETA_LOCAL_TEST:
        return 'Синтетический тестовый стенд. Не вводите реальные персональные данные. Этот текст не является юридическим документом.'
    if not settings.BETA_LEGAL_DIR:
        raise HTTPException(503, 'Утверждённые документы ещё не опубликованы.')
    try:
        text = (Path(settings.BETA_LEGAL_DIR) / LEGAL_FILES[name]).read_text(encoding='utf-8').strip()
    except (OSError, UnicodeError):
        raise HTTPException(503, 'Утверждённые документы ещё не опубликованы.')
    if not text or len(text) > 250000:
        raise HTTPException(503, 'Документ отсутствует или некорректен.')
    return text


def content_readiness(db: Session) -> dict:
    from app.beta_readiness import content_readiness as strict_readiness
    return strict_readiness(db)


def validate_beta_settings() -> None:
    if not settings.BETA_MODE:
        return
    if len(settings.JWT_SECRET.encode()) < 32 or settings.JWT_SECRET.startswith('dev-insecure'):
        raise RuntimeError('BETA_MODE requires a unique JWT_SECRET (at least 32 bytes).')
    if settings.BETA_LLM_ENABLED and not (
        not settings.BETA_LOCAL_TEST and settings.BETA_RELEASE_READY
        and settings.LLM_BASE_URL.rstrip('/') == 'https://llm.api.cloud.yandex.net/v1'
        and settings.LLM_API_KEY and settings.LLM_MODEL
        and 0 < settings.BETA_LLM_MAX_KOPEKS <= settings.BETA_USER_DAILY_LIMIT_KOPEKS <= settings.BETA_DAILY_LIMIT_KOPEKS
    ):
        raise RuntimeError('Beta tutor requires approved release, Yandex Cloud configuration and spend limits.')
    if settings.BETA_LOCAL_TEST:
        if not settings.DATABASE_URL.startswith('sqlite') or settings.BETA_RELEASE_READY:
            raise RuntimeError('Synthetic beta requires an isolated SQLite database and no release sign-off.')
        if settings.BETA_TTS_ENABLED:
            raise RuntimeError('External TTS is disabled for synthetic beta.')
        return
    if settings.PUBLICATION_MODE != 'commercial':
        raise RuntimeError('Real beta requires strict commercial content governance; do not approve drafts automatically.')
    origin = urlsplit(settings.PUBLIC_BASE_URL)
    if origin.scheme != 'https' or not origin.hostname or origin.username or origin.path not in ('', '/') or origin.query or origin.fragment:
        raise RuntimeError('Real beta requires an HTTPS PUBLIC_BASE_URL.')
    if any(x != settings.PUBLIC_BASE_URL.rstrip('/') for x in settings.cors_origins_list):
        raise RuntimeError('Real beta CORS must be restricted to PUBLIC_BASE_URL.')
    if settings.BETA_RELEASE_READY and (settings.LEGAL_DOCS_VERSION.startswith('draft') or not all((
            settings.LEGAL_EXECUTOR_FIO, settings.LEGAL_CONTACT_EMAIL, settings.LEGAL_DOCS_DATE,
            settings.LEGAL_EXECUTOR_INN, settings.LEGAL_POSTAL_ADDRESS))):
        raise RuntimeError('Release requires confirmed operator and current non-draft documents.')
    if settings.BETA_RELEASE_READY:
        from cryptography.fernet import Fernet
        try:
            Fernet(settings.BETA_ERASURE_LEDGER_KEY.encode())
        except (ValueError, TypeError) as exc:
            raise RuntimeError('Release requires an independent valid encrypted erasure-ledger key.') from exc
        if not settings.BETA_ERASURE_LEDGER_DIR or not settings.BETA_ERASURE_POLICY_REF.strip():
            raise RuntimeError('Release requires an independent erasure ledger and approved retention-policy reference.')
        ledger = Path(settings.BETA_ERASURE_LEDGER_DIR).absolute()
        media = Path(settings.MEDIA_DIR).absolute()
        if ledger == media or media in ledger.parents or ledger in media.parents:
            raise RuntimeError('The erasure ledger and media must have independent roots.')
        if not 1 <= settings.BETA_BACKUP_RETENTION_DAYS <= 30 or not 1 <= settings.BETA_LOG_RETENTION_DAYS <= 30:
            raise RuntimeError('Release requires bounded configured technical retention periods (1..30 days).')
        if len(settings.BETA_MONITOR_TOKEN.encode()) < 32 or not settings.BETA_BACKUP_STATUS_FILE:
            raise RuntimeError('Release requires a scoped monitor token and independent backup-status path.')
        for name in LEGAL_FILES:
            try:
                legal_document(name)
            except HTTPException as exc:
                raise RuntimeError('Release requires all three approved legal documents.') from exc
    if settings.BETA_TTS_ENABLED and not (settings.YANDEX_TTS_API_KEY and settings.YANDEX_FOLDER_ID and
            0 < settings.BETA_TTS_MAX_KOPEKS <= settings.BETA_USER_DAILY_LIMIT_KOPEKS <= settings.BETA_DAILY_LIMIT_KOPEKS):
        raise RuntimeError('TTS requires credentials and positive conservative spend limits.')


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def make_family_code() -> str:
    return secrets.token_hex(15).upper()


def claim_invitation(db: Session, payload) -> BetaInvitation:
    from app.beta_controls import require_invitations_open
    require_invitations_open(db)
    if not (settings.BETA_LOCAL_TEST or settings.BETA_RELEASE_READY):
        raise HTTPException(403, 'Приглашения пока закрыты.')
    email = normalize_email(payload.email)
    if len(payload.password) < 12 or not payload.name.strip():
        raise HTTPException(400, 'Введите имя и пароль не короче 12 символов.')
    if (not payload.consent_pdn or payload.offer_accepted is not True or
            'age_category' not in payload.model_fields_set or payload.offer_version != settings.LEGAL_DOCS_VERSION):
        raise HTTPException(400, 'Подтвердите возраст, согласие и актуальную версию условий.')
    from app.security import check_rate_limit
    check_rate_limit('beta_register', 120, 60)
    check_rate_limit('beta_register:' + digest(email), 12, 60)
    token_hash = digest((payload.beta_invitation or '').strip())
    now = utcnow()
    row = db.scalar(select(BetaInvitation).where(BetaInvitation.token_hash == token_hash,
        BetaInvitation.email == email, BetaInvitation.role == payload.role,
        BetaInvitation.age_category == payload.age_category, BetaInvitation.cohort == cohort(),
        BetaInvitation.used_by.is_(None), BetaInvitation.revoked_at.is_(None),
        BetaInvitation.expires_at > now, BetaInvitation.access_until > now,
        BetaInvitation.consent_version == settings.LEGAL_DOCS_VERSION))
    if not row:
        raise HTTPException(403, 'Недействительное приглашение или данные не совпадают.')
    if row.age_category == 'under_14' or (row.age_category == 'age_14_17' and not (row.guardian_email and row.consent_ref)):
        raise HTTPException(403, 'Нет подтверждённого основания для регистрации.')
    # Consume atomically in the registration transaction. On failure it rolls back.
    result = db.execute(update(BetaInvitation).where(BetaInvitation.id == row.id,
        BetaInvitation.token_hash == token_hash, BetaInvitation.used_by.is_(None),
        BetaInvitation.revoked_at.is_(None)).values(token_hash=digest(secrets.token_urlsafe(48))))
    if result.rowcount != 1:
        raise HTTPException(409, 'Приглашение уже использовано.')
    return row


def purge_child_notifications(db: Session, child_id: int, parent_id: int | None = None):
    # Legacy notifications did not store child_id. Clear unidentifiable parent reports
    # conservatively rather than leaking previous results after withdrawal.
    if parent_id is None:
        parents = select(ParentLink.parent_id).where(ParentLink.child_id == child_id)
        scope = Notification.user_id.in_(parents)
    else:
        scope = Notification.user_id == parent_id
    db.execute(delete(Notification).where(scope, or_(Notification.child_id == child_id,
        (Notification.child_id.is_(None) & (Notification.action_tab == 'parent')))))


def reserve_tts(db: Session, user: User, calls: int = 1, *, topic_id: str | None = None) -> None:
    if not settings.BETA_MODE:
        return
    if not settings.BETA_TTS_ENABLED or settings.BETA_LOCAL_TEST:
        raise HTTPException(503, 'Серверная озвучка в бете отключена. Доступен текст лекции.')
    reserve_calls(db, user, settings.BETA_TTS_MAX_KOPEKS, calls, kind="tts", topic_id=topic_id)


def reserve_calls(db: Session, user: User, cost: int, calls: int = 1, *, kind: str = "unspecified", topic_id: str | None = None) -> None:
    if kind not in {"llm", "tts", "unspecified"} or type(cost) is not int or type(calls) is not int:
        raise HTTPException(422, "Invalid cost reservation category or integer amount.")
    active = db.scalar(select(User.id).where(User.id == user.id, User.is_active.is_(True)))
    if active is None:
        raise HTTPException(403, "Аккаунт отключён или удалён; внешние вызовы запрещены.")
    if settings.BETA_MODE:
        from app.beta_controls import require_external_calls_open
        require_external_calls_open(db)
    if not 0 < cost <= settings.BETA_USER_DAILY_LIMIT_KOPEKS <= settings.BETA_DAILY_LIMIT_KOPEKS:
        raise HTTPException(503, 'Лимит расходов не настроен.')
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert
    insert = pg_insert if db.get_bind().dialect.name == 'postgresql' else sqlite_insert
    cost *= calls
    if calls < 1 or cost > settings.BETA_USER_DAILY_LIMIT_KOPEKS:
        raise HTTPException(429, 'Дневной лимит расходов исчерпан.')
    # Atomic global + per-user upper-bound reservation, including failed provider attempts.
    for uid, limit in ((0, settings.BETA_DAILY_LIMIT_KOPEKS), (user.id, settings.BETA_USER_DAILY_LIMIT_KOPEKS)):
        typed = ({kind + '_reserved_kopeks': cost, kind + '_calls': calls} if kind != 'unspecified' else {})
        updates = {'reserved_kopeks': BetaDailySpend.reserved_kopeks + cost, 'calls': BetaDailySpend.calls + calls}
        updates.update({key: getattr(BetaDailySpend, key) + value for key, value in typed.items()})
        stmt = insert(BetaDailySpend).values(day=utcnow().date(), user_id=uid, cohort=cohort(),
                                            reserved_kopeks=cost, calls=calls, **typed)
        stmt = stmt.on_conflict_do_update(index_elements=['day', 'user_id', 'cohort'], set_=updates,
                                         where=BetaDailySpend.reserved_kopeks <= limit - cost)
        if db.execute(stmt).rowcount != 1:
            db.rollback()
            raise HTTPException(429, 'Дневной лимит расходов озвучки исчерпан. Доступен текст лекции.')
    from app.models import AnalyticsEvent, Topic
    topic = db.get(Topic, topic_id) if topic_id else None
    db.add(AnalyticsEvent(user_id=user.id, event='cost_reserved', meta={
        'cohort': cohort(), 'source': 'server_budget_v1', 'kind': kind, 'reserved_kopeks': cost, 'calls': calls,
        'exam_type': topic.exam_type if topic else None,
        'subject': topic.subject if topic else None,
    }))
    db.commit()
