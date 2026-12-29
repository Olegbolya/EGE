from __future__ import annotations

import logging
import secrets
from datetime import date, timedelta
from typing import Any, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from app.code_sandbox import run_python_sandbox
from app.config import settings
from app.database import get_db
from app.generators import generate_batch_for_topic, generate_task
from app.helpers import (
    _add_bonus,
    _answers_match,
    _build_student_summary,
    _compute_topic_progress,
    _create_notification,
    _ensure_smart_notifications,
    _ensure_test_tasks,
    _get_active_subscription,
    _get_quota,
    _new_ticket_number,
    _normalize_token,
    _notify_linked_parents,
    _serialize_order,
    _serialize_subscription,
    _serialize_task_admin,
    _serialize_task_public,
    _serialize_user,
    _touch_streak,
    _unique_code,
    _unlock_achievement,
)
from app.lectures import get_lecture
from app.llm_gateway import (
    MASCOT_META,
    answer_site_assistant,
    ask_mascot,
    check_part2_solution,
    extract_text_from_image_b64,
)
from app.models import (
    Achievement,
    AnalyticsEvent,
    Attempt,
    BonusLedger,
    Lead,
    LectureCompletion,
    MockExam,
    Notification,
    Order,
    ParentLink,
    SpacedReview,
    Subscription,
    Task,
    TestSubmission,
    Topic,
    TutorMessage,
    User,
    UserAchievement,
    utcnow,
)
from app.schemas import (
    AdminGenerateIn,
    AdminTaskCreateIn,
    AdminTaskPatchIn,
    AttemptIn,
    BetaFeedbackIn,
    CodeRunIn,
    DemoLoginIn,
    DiagnosticAnswerIn,
    DiagnosticSubmitIn,
    EventIn,
    HintIn,
    LeadIn,
    LoginIn,
    MockExamStartIn,
    MockExamSubmitIn,
    NotificationReadIn,
    OrderCreateIn,
    PROMO_CODES,
    ParentLinkIn,
    Part2CheckIn,
    ProfilePatchIn,
    REVIEW_INTERVALS,
    RegisterIn,
    SiteAssistantIn,
    SprintSubmitIn,
    TARIFFS,
    TARIFF_MAP,
    TestAnswerItem,
    TestSubmitIn,
    TtsIn,
    TutorChatIn,
)
from app.security import (
    check_rate_limit,
    create_access_token,
    generate_code,
    get_current_user,
    get_optional_user,
    hash_password,
    require_admin,
    verify_password,
)
from app.seed import seed_database
from app.tts_service import synthesize_speech

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/api/auth/register")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    if settings.BETA_MODE:
        return create_user(payload, db)
    if payload.role == "admin" or settings.PUBLICATION_MODE == "commercial" or payload.email.strip().lower().startswith("id:"):
        raise HTTPException(403, "Войдите через VK ID или Яндекс ID.")
    return create_user(payload, db)


def create_user(payload: RegisterIn, db: Session, *, social=False):
    from app.beta import claim_invitation, make_family_code
    commercial = settings.PUBLICATION_MODE == "commercial"
    if payload.role == "admin" and not settings.BETA_MODE:
        raise HTTPException(403, "Регистрация администратора запрещена.")
    if settings.BETA_MODE and social:
        raise HTTPException(403, "Внешний вход отключён.")
    invitation = claim_invitation(db, payload) if settings.BETA_MODE else None
    if (commercial or social or invitation) and ("age_category" not in payload.model_fields_set or payload.offer_accepted is not True):
        raise HTTPException(400, "Укажите возрастную категорию и отдельно примите условия сервиса.")
    if payload.role == "parent" and payload.age_category != "adult_18_plus":
        raise HTTPException(400, "Родительский кабинет предназначен для взрослых.")
    if commercial and payload.age_category == "under_14":
        raise HTTPException(403, "Регистрация до 14 лет временно закрыта до проверки полномочий представителя.")
    if not payload.consent_pdn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Необходимо согласие на обработку персональных данных (152-ФЗ).",
        )
    if payload.offer_accepted is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Для регистрации необходимо принять условия оферты / пользовательского соглашения.",
        )
    email_norm = payload.email.strip().lower()
    if not social and not invitation:
        check_rate_limit(f"auth_reg:{email_norm}", 10, 60)
    if db.scalar(select(User).where(User.email == email_norm)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже зарегистрирован.",
        )

    referred_by_id: int | None = None
    if payload.referral_code and not invitation:
        ref_code = payload.referral_code.strip().upper()
        referrer = db.scalar(select(User).where(User.referral_code == ref_code))
        if referrer and referrer.email != email_norm:
            referred_by_id = referrer.id

    now = utcnow()
    user = User(
        name=payload.name.strip(),
        email=email_norm,
        password_hash="!social" if social else hash_password(payload.password),
        role=payload.role,
        grade=payload.grade if payload.role == "student" else None,
        exam_type=payload.exam_type,
        subjects=payload.subjects or ["math", "inf"],
        target_score=payload.target_score,
        exam_date=date.today() + timedelta(days=150) if payload.role == "student" else None,
        consent_pdn=True,
        consent_parent=bool(invitation and invitation.guardian_email),
        beta_cohort=invitation.cohort if invitation else None,
        beta_access_until=invitation.access_until if invitation else None,
        beta_guardian_email=invitation.guardian_email if invitation else None,
        age_category=payload.age_category,
        offer_accepted=True if payload.offer_accepted is None else bool(payload.offer_accepted),
        offer_version=settings.LEGAL_DOCS_VERSION if invitation else payload.offer_version or settings.LEGAL_DOCS_VERSION,
        docs_accepted_version=settings.LEGAL_DOCS_VERSION if invitation else payload.offer_version or settings.LEGAL_DOCS_VERSION,
        consent_marketing=False if invitation else bool(payload.consent_marketing),
        consent_recorded_at=now,
        email_verified=False,
        parent_confirmed_at=now if invitation and invitation.guardian_email else None,
        parent_consent_status="verified" if invitation and invitation.guardian_email else "not_required",
        parent_consent_version=settings.LEGAL_DOCS_VERSION if invitation and invitation.guardian_email else None,
        parent_stats_enabled=not (commercial or social or invitation),
        referral_code=_unique_code(db, User.referral_code, "BS"),
        referred_by_id=referred_by_id,
        invite_code=make_family_code() if invitation else _unique_code(db, User.invite_code, "INV"),
        bonus_points=0,
        streak_days=1,
        last_active_date=date.today(),
        diag=None if invitation else payload.diag,
    )
    db.add(user)
    db.flush()
    if invitation:
        invitation.used_by = user.id

    if not invitation:
        _add_bonus(db, user, 15, "register", "Приветственный бонус за регистрацию")
        _unlock_achievement(db, user.id, "welcome")
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role, user.session_version)
    return {"token": token, "user": _serialize_user(user)}


@router.post("/api/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    from app.beta import account_allowed
    if settings.PUBLICATION_MODE == "commercial" and not settings.BETA_MODE:
        raise HTTPException(403, "Войдите через VK ID или Яндекс ID.")
    email_norm = payload.email.strip().lower()
    if settings.BETA_MODE:
        from app.beta import digest
        check_rate_limit("beta_login", 240, 60)
        check_rate_limit(f"beta_login:{digest(email_norm)}", 15, 60)
    else:
        check_rate_limit(f"auth_login:{email_norm}", 15, 60)
    user = db.scalar(select(User).where(User.email == email_norm))
    if not user or not verify_password(payload.password, user.password_hash) or not account_allowed(user):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль.",
        )
    _touch_streak(user)
    db.commit()
    token = create_access_token(user.id, user.role, user.session_version)
    return {"token": token, "user": _serialize_user(user)}


@router.post("/api/auth/demo-login")
def demo_login(payload: DemoLoginIn, db: Session = Depends(get_db)):
    if settings.BETA_MODE or settings.PUBLICATION_MODE == "commercial" or not settings.ENABLE_DEMO_LOGIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Демо-вход отключён.",
        )
    email_map = {
        "student": "student@demo.bezshpor.ru",
        "parent": "parent@demo.bezshpor.ru",
        "admin": "admin@demo.bezshpor.ru",
    }
    user = db.scalar(select(User).where(User.email == email_map[payload.role]))
    if not user:
        seed_database(db)
        user = db.scalar(select(User).where(User.email == email_map[payload.role]))
    from app.beta import account_allowed
    if not user or not account_allowed(user):
        raise HTTPException(status_code=404, detail="Демо-аккаунт не найден.")
    token = create_access_token(user.id, user.role, user.session_version)
    return {"token": token, "user": _serialize_user(user)}


@router.get("/api/auth/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = _get_active_subscription(db, user.id)
    return {
        "user": _serialize_user(user),
        "subscription": _serialize_subscription(sub),
        "quota": _get_quota(db, user),
    }


@router.patch("/api/profile")
def update_profile(
    payload: ProfilePatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.name is not None and payload.name.strip():
        user.name = payload.name.strip()
    if payload.grade is not None:
        user.grade = payload.grade
    if payload.exam_type is not None:
        user.exam_type = payload.exam_type
    if payload.subjects is not None:
        user.subjects = payload.subjects
    if payload.target_score is not None:
        user.target_score = payload.target_score
    if payload.exam_date is not None:
        try:
            new_date = date.fromisoformat(payload.exam_date) if payload.exam_date else None
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Некорректный формат exam_date (ожидается YYYY-MM-DD).") from exc
        if new_date is not None and user.role != "admin":
            days_left = (new_date - date.today()).days
            prev_far = (user.exam_date is None) or ((user.exam_date - date.today()).days > 14)
            if days_left <= 3 and prev_far:
                raise HTTPException(
                    status_code=400,
                    detail="Без шпор! Нельзя перенести дату экзамена на ближайшие 3 дня ради досрочного открытия памятки.",
                )
        user.exam_date = new_date
    if payload.parent_stats_enabled is not None:
        if settings.BETA_MODE and user.role != "student":
            raise HTTPException(403, "Настройка доступна только ученику.")
        user.parent_stats_enabled = bool(payload.parent_stats_enabled)
        if not user.parent_stats_enabled:
            from app.beta import purge_child_notifications
            purge_child_notifications(db, user.id)
    db.commit()
    db.refresh(user)
    return {"user": _serialize_user(user)}
