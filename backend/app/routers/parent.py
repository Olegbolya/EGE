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
    evaluate_task_answer,
)
from app.route_engine import _ru_plural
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
    ParentConsentRequest,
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
    ParentConsentConfirmIn,
    ParentConsentRejectIn,
    ParentConsentRequestIn,
    ParentConsentRevokeIn,
    ParentEmailVerifyIn,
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
from app.content_governance import is_task_publishable
from app.tts_service import synthesize_speech

logger = logging.getLogger(__name__)
router = APIRouter()


def _serialize_consent_request(req: ParentConsentRequest, *, include_token: bool = False) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": req.id,
        "student_id": req.student_id,
        "parent_email": req.parent_email,
        "parent_name": req.parent_name,
        "status": req.status,
        "consent_version": req.consent_version,
        "declared_by_student": bool(req.declared_by_student),
        "email_confirmed": bool(req.email_confirmed),
        "email_verified_at": req.email_verified_at.isoformat() if getattr(req, "email_verified_at", None) else None,
        "authority_confirmed": bool(req.authority_confirmed),
        "authority_basis": req.authority_basis,
        "parent_action_at": req.parent_action_at.isoformat() if getattr(req, "parent_action_at", None) else None,
        "authority_checked_at": req.authority_checked_at.isoformat() if getattr(req, "authority_checked_at", None) else None,
        "authority_verification_method": getattr(req, "authority_verification_method", None),
        "delivery_mode": req.delivery_mode,
        "delivery_status": getattr(req, "delivery_status", "demo_link") or "demo_link",
        "is_demo_verification": bool(req.is_demo_verification),
        "commercial_valid": (
            req.status == "verified"
            and not bool(req.is_demo_verification)
            and (getattr(req, "delivery_status", "demo_link") or "demo_link") == "sent"
            and getattr(req, "email_verified_at", None) is not None
            and getattr(req, "parent_action_at", None) is not None
            and getattr(req, "authority_checked_at", None) is not None
        ),
        "expires_at": req.expires_at.isoformat() if req.expires_at else None,
        "verified_at": req.verified_at.isoformat() if req.verified_at else None,
        "rejected_at": req.rejected_at.isoformat() if req.rejected_at else None,
        "revoked_at": req.revoked_at.isoformat() if req.revoked_at else None,
        "created_at": req.created_at.isoformat() if req.created_at else None,
    }
    if include_token:
        data["token"] = req.token
        data["confirm_url"] = f"/app/#/parent-confirm?token={req.token}"
    return data


def send_parent_consent_email(
    *,
    to_email: str,
    student_name: str,
    confirm_url: str,
    verification_code: str,
    consent_version: str,
) -> bool:
    """Real SMTP delivery hook for legal-representative verification.

    Returns False if SMTP_HOST/SMTP_FROM are not configured — NEVER fakes delivery.
    """
    if not settings.email_delivery_configured:
        return False
    import smtplib
    from email.message import EmailMessage

    msg = EmailMessage()
    msg["Subject"] = "без Шпор — подтверждение согласия законного представителя"
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to_email
    msg.set_content(
        f"Здравствуйте!\n\n"
        f"Ученик {student_name} указал ваш адрес для подтверждения согласия законного представителя "
        f"(версия документов: {consent_version}).\n\n"
        f"Код подтверждения email: {verification_code}\n"
        f"Ссылка подтверждения: {confirm_url}\n\n"
        f"Если вы не запрашивали это письмо, просто отклоните запрос или проигнорируйте сообщение."
    )
    with smtplib.SMTP(settings.SMTP_HOST, int(settings.SMTP_PORT or 587), timeout=10) as smtp:
        smtp.starttls()
        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        smtp.send_message(msg)
    return True


def _expire_stale_consent_requests(db: Session, student: User) -> bool:
    now = utcnow()
    changed = False
    pending_rows = list(
        db.scalars(
            select(ParentConsentRequest).where(
                ParentConsentRequest.student_id == student.id,
                ParentConsentRequest.status == "pending",
                ParentConsentRequest.expires_at <= now,
            )
        )
    )
    for row in pending_rows:
        row.status = "expired"
        changed = True
    if changed and getattr(student, "parent_consent_status", "not_required") == "pending":
        has_active_pending = db.scalar(
            select(ParentConsentRequest.id).where(
                ParentConsentRequest.student_id == student.id,
                ParentConsentRequest.status == "pending",
                ParentConsentRequest.expires_at > now,
            )
        )
        if not has_active_pending:
            student.parent_consent_status = "expired"
    return changed


@router.post("/api/parent-consent/request")
def create_parent_consent_request(
    payload: ParentConsentRequestIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import hashlib
    from app.content_governance import log_audit_event

    if user.password_hash == "!social":
        raise HTTPException(403, "Запросы по почте отключены для входа через ID.")
    email_norm = payload.parent_email.strip().lower()
    if "@" not in email_norm or "." not in email_norm.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Укажите корректный email родителя / законного представителя.")

    is_commercial = settings.PUBLICATION_MODE == "commercial"
    if is_commercial and payload.delivery_mode == "demo_test":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Демонстрационная доставка подтверждения родителя запрещена в коммерческом режиме.",
        )
    if is_commercial and not settings.email_delivery_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Реальная доставка email законному представителю не настроена (SMTP_HOST/SMTP_FROM). Коммерческая верификация невозможна.",
        )

    now = utcnow()
    token = secrets.token_urlsafe(32)
    confirm_url = f"/app/#/parent-confirm?token={token}"
    email_code_hash: str | None = None
    delivery_status = "demo_link"

    if payload.delivery_mode == "email":
        otp = f"{secrets.randbelow(900000) + 100000}"
        email_code_hash = hashlib.sha256(otp.encode("utf-8")).hexdigest()
        if settings.email_delivery_configured:
            try:
                sent_ok = send_parent_consent_email(
                    to_email=email_norm,
                    student_name=user.name,
                    confirm_url=confirm_url,
                    verification_code=otp,
                    consent_version=settings.LEGAL_DOCS_VERSION,
                )
                delivery_status = "sent" if sent_ok else "not_configured"
            except Exception as exc:
                logger.warning("Parent consent SMTP delivery failed: %s", exc)
                delivery_status = "failed"
                if is_commercial:
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail="Не удалось отправить письмо подтверждения законному представителю.",
                    ) from exc
        else:
            delivery_status = "not_configured"

    req = ParentConsentRequest(
        token=token,
        student_id=user.id,
        parent_email=email_norm,
        parent_name=(payload.parent_name or "").strip() or None,
        status="pending",
        consent_version=settings.LEGAL_DOCS_VERSION,
        declared_by_student=True,
        email_confirmed=False,
        authority_confirmed=False,
        delivery_mode=payload.delivery_mode,
        delivery_status=delivery_status,
        email_code_hash=email_code_hash,
        is_demo_verification=False,
        expires_at=now + timedelta(hours=payload.expires_hours),
    )
    db.add(req)
    old_st = getattr(user, "parent_consent_status", "not_required") or "not_required"
    user.parent_consent_status = "pending"
    user.parent_consent_version = settings.LEGAL_DOCS_VERSION
    user.parent_confirmed_at = None
    db.flush()
    log_audit_event(
        db,
        actor_id=user.id,
        object_type="parent_consent",
        object_id=req.id,
        old_status=old_st,
        new_status="pending",
        reason=f"Запрос подтверждения законного представителя (mode={payload.delivery_mode}, delivery={delivery_status})",
    )
    db.commit()
    db.refresh(req)

    # NEVER expose token or confirmation link to the initiator in commercial mode or for real email delivery!
    expose_demo_link = (not is_commercial) and (payload.delivery_mode == "demo_test")
    notice = (
        "Тестовый режим доставки: подтверждение по этой ссылке помечается как демо-подтверждение "
        "и НЕ действительно в коммерческом режиме."
        if expose_demo_link
        else (
            "Запрос направлен законному представителю на указанный email. Ссылка и код подтверждения инициатору не раскрываются."
            if delivery_status == "sent"
            else "Почтовая доставка SMTP не настроена — коммерческая верификация по этому запросу невозможна."
        )
    )
    return {
        "request": _serialize_consent_request(req, include_token=expose_demo_link),
        "delivery_mode": payload.delivery_mode,
        "delivery_status": delivery_status,
        "test_mode_notice": notice,
        "parent_consent_status": user.parent_consent_status,
    }


@router.get("/api/parent-consent/status")
def get_parent_consent_status(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.parent_privacy import is_parent_consent_valid

    if _expire_stale_consent_requests(db, user):
        db.commit()
        db.refresh(user)
    rows = list(
        db.scalars(
            select(ParentConsentRequest)
            .where(ParentConsentRequest.student_id == user.id)
            .order_by(desc(ParentConsentRequest.id))
            .limit(20)
        )
    )
    is_comm = settings.PUBLICATION_MODE == "commercial"
    return {
        "parent_consent_status": getattr(user, "parent_consent_status", "not_required") or "not_required",
        "parent_consent_version": getattr(user, "parent_consent_version", None),
        "parent_confirmed_at": user.parent_confirmed_at.isoformat() if user.parent_confirmed_at else None,
        "commercial_valid": is_parent_consent_valid(db, user, commercial_mode=True),
        "development_valid": is_parent_consent_valid(db, user, commercial_mode=False),
        "email_delivery_configured": settings.email_delivery_configured,
        "requests": [
            _serialize_consent_request(
                r,
                include_token=(not is_comm and r.status == "pending" and r.delivery_mode == "demo_test"),
            )
            for r in rows
        ],
    }


@router.post("/api/parent-consent/revoke")
def revoke_parent_consent(
    payload: ParentConsentRevokeIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.content_governance import log_audit_event

    target_id = payload.student_id or user.id
    if target_id != user.id and user.role != "admin":
        lnk = db.scalar(
            select(ParentLink).where(
                ParentLink.parent_id == user.id,
                ParentLink.child_id == target_id,
            )
        )
        if not lnk:
            raise HTTPException(status_code=403, detail="Нет прав для отзыва согласия этого пользователя.")
    student = db.get(User, target_id)
    if not student:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")

    now = utcnow()
    old_st = getattr(student, "parent_consent_status", "not_required") or "not_required"
    rows = list(
        db.scalars(
            select(ParentConsentRequest).where(
                ParentConsentRequest.student_id == student.id,
                ParentConsentRequest.status.in_(("pending", "verified")),
            )
        )
    )
    for row in rows:
        row.status = "revoked"
        row.revoked_at = now
    student.parent_consent_status = "revoked"
    student.parent_confirmed_at = None
    log_audit_event(
        db,
        actor_id=user.id,
        object_type="parent_consent",
        object_id=student.id,
        old_status=old_st,
        new_status="revoked",
        reason=payload.reason or "Согласие законного представителя отозвано",
    )
    db.commit()
    return {
        "ok": True,
        "student_id": student.id,
        "parent_consent_status": "revoked",
        "parent_confirmed_at": None,
        "revoked_requests": len(rows),
    }


@router.get("/api/parent-consent/{token}")
def get_parent_consent_by_token(token: str, db: Session = Depends(get_db)):
    req = db.scalar(select(ParentConsentRequest).where(ParentConsentRequest.token == token))
    if not req:
        raise HTTPException(status_code=404, detail="Запрос подтверждения не найден.")
    student = db.get(User, req.student_id)
    if req.status == "pending" and req.expires_at <= utcnow():
        req.status = "expired"
        if student and getattr(student, "parent_consent_status", "not_required") == "pending":
            student.parent_consent_status = "expired"
        db.commit()
        db.refresh(req)
    return {
        "request": _serialize_consent_request(req, include_token=False),
        "student": {
            "name": student.name if student else "Ученик",
            "age_category": getattr(student, "age_category", "under_14") if student else "under_14",
        },
        "consent_summary": (
            "Подтверждая согласие, законный представитель подтверждает ознакомление с пользовательским "
            "соглашением (офертой), политикой обработки персональных данных (152-ФЗ) и даёт согласие "
            "на использование сервиса несовершеннолетним. Согласие на рекламу не требуется."
        ),
        "demo_warning": (
            "Тестовый режим доставки: данное подтверждение не считается действительным в коммерческом режиме."
            if req.delivery_mode == "demo_test"
            else None
        ),
    }


@router.post("/api/parent-consent/{token}/verify-email")
def verify_parent_consent_email(token: str, payload: ParentEmailVerifyIn, db: Session = Depends(get_db)):
    import hashlib
    import hmac
    from app.content_governance import log_audit_event

    req = db.scalar(select(ParentConsentRequest).where(ParentConsentRequest.token == token))
    if not req:
        raise HTTPException(status_code=404, detail="Запрос подтверждения не найден.")
    if req.status == "expired" or (req.status == "pending" and req.expires_at <= utcnow()):
        if req.status != "expired":
            req.status = "expired"
            db.commit()
        raise HTTPException(status_code=410, detail="Срок действия ссылки подтверждения истёк.")
    if req.status != "pending":
        raise HTTPException(status_code=400, detail=f"Запрос уже в статусе «{req.status}».")
    if not req.email_code_hash:
        raise HTTPException(status_code=400, detail="Для данного режима не выпущен одноразовый код подтверждения email.")
    cand_hash = hashlib.sha256(payload.verification_code.strip().encode("utf-8")).hexdigest()
    if not hmac.compare_digest(cand_hash, req.email_code_hash):
        raise HTTPException(status_code=400, detail="Неверный код подтверждения email.")
    now = utcnow()
    req.email_confirmed = True
    req.email_verified_at = now
    log_audit_event(
        db,
        actor_id=None,
        object_type="parent_consent_email",
        object_id=req.id,
        old_status="unverified",
        new_status="email_verified",
        reason="Подтверждение владения email одноразовым кодом",
    )
    db.commit()
    db.refresh(req)
    return {"ok": True, "email_verified_at": now.isoformat(), "request": _serialize_consent_request(req, include_token=False)}


@router.post("/api/parent-consent/{token}/confirm")
def confirm_parent_consent(token: str, payload: ParentConsentConfirmIn, db: Session = Depends(get_db)):
    import hashlib
    import hmac
    from app.content_governance import log_audit_event

    req = db.scalar(select(ParentConsentRequest).where(ParentConsentRequest.token == token))
    if not req:
        raise HTTPException(status_code=404, detail="Запрос подтверждения не найден.")
    student = db.get(User, req.student_id)
    if req.status == "expired" or (req.status == "pending" and req.expires_at <= utcnow()):
        if req.status != "expired":
            req.status = "expired"
            if student and getattr(student, "parent_consent_status", "not_required") == "pending":
                student.parent_consent_status = "expired"
            db.commit()
        raise HTTPException(status_code=410, detail="Срок действия ссылки подтверждения истёк.")
    if req.status != "pending":
        raise HTTPException(status_code=400, detail=f"Запрос уже в статусе «{req.status}».")

    # Strict binding to concrete student and document version
    if payload.student_id is not None and int(payload.student_id) != req.student_id:
        raise HTTPException(status_code=400, detail="Подтверждение не соответствует указанному ученику.")
    if payload.consent_version is not None and payload.consent_version.strip() != req.consent_version:
        raise HTTPException(status_code=400, detail="Версия документов в подтверждении устарела или не совпадает с запросом.")

    now = utcnow()
    is_demo = req.delivery_mode == "demo_test"
    if is_demo and settings.PUBLICATION_MODE == "commercial":
        raise HTTPException(status_code=403, detail="Демо-подтверждение запрещено в коммерческом режиме.")

    if not payload.authority_confirmed:
        raise HTTPException(status_code=400, detail="Необходимо отдельно подтвердить полномочия законного представителя.")

    if is_demo:
        if not payload.email_confirmed:
            raise HTTPException(status_code=400, detail="Необходимо отдельно подтвердить владение указанным email.")
        verification_method = "demo_self_declared"
    else:
        # Commercial/email verification CANNOT succeed from two client booleans alone!
        if (getattr(req, "delivery_status", "not_configured") or "not_configured") != "sent":
            raise HTTPException(
                status_code=400,
                detail="Письмо подтверждения не было реально доставлено законному представителю — верификация невозможна.",
            )
        if payload.email_verification_code and req.email_code_hash:
            cand_hash = hashlib.sha256(payload.email_verification_code.strip().encode("utf-8")).hexdigest()
            if not hmac.compare_digest(cand_hash, req.email_code_hash):
                raise HTTPException(status_code=400, detail="Неверный код подтверждения email.")
            req.email_confirmed = True
            req.email_verified_at = now
        if getattr(req, "email_verified_at", None) is None:
            raise HTTPException(
                status_code=400,
                detail="Сначала подтвердите email одноразовым кодом (/verify-email). Двух флажков клиента недостаточно.",
            )
        eff_name = (payload.parent_name or req.parent_name or "").strip()
        if not eff_name:
            raise HTTPException(
                status_code=400,
                detail="Укажите ФИО / имя законного представителя для фиксации полномочий.",
            )
        req.parent_name = eff_name
        verification_method = "email_code_plus_declaration"

    req.email_confirmed = True
    req.authority_confirmed = True
    req.authority_basis = payload.authority_basis
    if payload.parent_name and payload.parent_name.strip():
        req.parent_name = payload.parent_name.strip()
    req.parent_action_at = now
    req.authority_checked_at = now
    req.authority_verification_method = verification_method
    req.is_demo_verification = is_demo
    req.status = "verified"
    req.verified_at = now
    if student:
        student.parent_consent_status = "verified"
        student.parent_confirmed_at = now
        student.parent_consent_version = req.consent_version
        student.consent_parent = True
    log_audit_event(
        db,
        actor_id=None,
        object_type="parent_consent",
        object_id=req.id,
        old_status="pending",
        new_status="verified",
        reason=f"Подтверждение родителем (demo={is_demo}, method={verification_method}, basis={payload.authority_basis})",
    )
    db.commit()
    db.refresh(req)
    commercial_valid = (
        not is_demo
        and req.delivery_status == "sent"
        and req.email_verified_at is not None
        and req.parent_action_at is not None
        and req.authority_checked_at is not None
    )
    return {
        "ok": True,
        "request": _serialize_consent_request(req, include_token=False),
        "parent_consent_status": "verified",
        "commercial_valid": commercial_valid,
        "warning": (
            "Демо-подтверждение записано для тестирования и НЕ действительно в коммерческом режиме."
            if is_demo
            else None
        ),
    }


@router.post("/api/parent-consent/{token}/reject")
def reject_parent_consent(token: str, payload: ParentConsentRejectIn, db: Session = Depends(get_db)):
    from app.content_governance import log_audit_event

    req = db.scalar(select(ParentConsentRequest).where(ParentConsentRequest.token == token))
    if not req:
        raise HTTPException(status_code=404, detail="Запрос подтверждения не найден.")
    if req.status != "pending":
        raise HTTPException(status_code=400, detail=f"Запрос уже в статусе «{req.status}».")
    now = utcnow()
    req.status = "rejected"
    req.rejected_at = now
    student = db.get(User, req.student_id)
    if student:
        student.parent_consent_status = "rejected"
        student.parent_confirmed_at = None
    log_audit_event(
        db,
        actor_id=None,
        object_type="parent_consent",
        object_id=req.id,
        old_status="pending",
        new_status="rejected",
        reason=payload.reason or "Отклонено законным представителем",
    )
    db.commit()
    db.refresh(req)
    return {"ok": True, "request": _serialize_consent_request(req, include_token=False), "parent_consent_status": "rejected"}


@router.post("/api/parent-consent/{token}/revoke")
def revoke_parent_consent_by_token(token: str, payload: ParentConsentRejectIn, db: Session = Depends(get_db)):
    from app.content_governance import log_audit_event

    req = db.scalar(select(ParentConsentRequest).where(ParentConsentRequest.token == token))
    if not req:
        raise HTTPException(status_code=404, detail="Запрос подтверждения не найден.")
    old = req.status
    now = utcnow()
    req.status = "revoked"
    req.revoked_at = now
    student = db.get(User, req.student_id)
    if student:
        student.parent_consent_status = "revoked"
        student.parent_confirmed_at = None
    log_audit_event(
        db,
        actor_id=None,
        object_type="parent_consent",
        object_id=req.id,
        old_status=old,
        new_status="revoked",
        reason=payload.reason or "Отозвано по ссылке подтверждения",
    )
    db.commit()
    db.refresh(req)
    return {"ok": True, "request": _serialize_consent_request(req, include_token=False), "parent_consent_status": "revoked"}


@router.post("/api/parent/link")
def parent_link_child(
    payload: ParentLinkIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.parent_privacy import build_parent_child_view

    code = payload.invite_code.strip().upper()
    child = db.scalar(select(User).where(User.invite_code == code, User.role == "student"))
    if not child:
        raise HTTPException(status_code=404, detail="Ученик с таким кодом приглашения не найден.")
    if child.id == user.id:
        raise HTTPException(status_code=400, detail="Нельзя привязать собственный аккаунт.")
    if settings.PUBLICATION_MODE == "commercial" and getattr(child, "age_category", "adult_18_plus") == "under_14":
        from app.parent_privacy import is_parent_consent_valid

        if not is_parent_consent_valid(db, child, commercial_mode=True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="В коммерческом режиме привязка аккаунта ребёнка младше 14 лет требует подтверждённого согласия законного представителя.",
            )
    existing = db.scalar(
        select(ParentLink).where(
            ParentLink.parent_id == user.id,
            ParentLink.child_id == child.id,
        )
    )
    if not existing:
        existing = ParentLink(parent_id=user.id, child_id=child.id)
        db.add(existing)
        db.commit()
        db.refresh(existing)
    return {
        "child": build_parent_child_view(db, child, existing, include_full_analytics=False),
    }


@router.get("/api/parent/children")
def parent_children(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.parent_privacy import build_parent_child_view

    links = list(db.scalars(select(ParentLink).where(ParentLink.parent_id == user.id)))
    result: list[dict[str, Any]] = []
    for lnk in links:
        child = db.get(User, lnk.child_id)
        if not child:
            continue
        result.append(build_parent_child_view(db, child, lnk, include_full_analytics=True))
    return {"children": result}


@router.delete("/api/parent/children/{child_id}")
def unlink_parent_child(
    child_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke parent-child link across all devices (allowed for parent, child, or admin)."""
    from app.content_governance import log_audit_event

    links = list(
        db.scalars(
            select(ParentLink).where(
                ((ParentLink.parent_id == user.id) & (ParentLink.child_id == child_id))
                | ((ParentLink.child_id == user.id) & (ParentLink.parent_id == child_id))
            )
        )
    )
    if not links and user.role == "admin":
        links = list(db.scalars(select(ParentLink).where(ParentLink.child_id == child_id)))
    if not links:
        raise HTTPException(status_code=404, detail="Связь родителя и ученика не найдена.")
    for lnk in links:
        log_audit_event(
            db,
            actor_id=user.id,
            object_type="parent_link",
            object_id=f"{lnk.parent_id}:{lnk.child_id}",
            old_status="linked",
            new_status="revoked",
            reason="Отзыв связи пользователем",
        )
        db.delete(lnk)
    db.commit()
    return {"ok": True, "revoked_count": len(links)}


@router.get("/api/notifications")
def list_notifications(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_smart_notifications(db, user)
    items = list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == user.id)
            .order_by(desc(Notification.created_at), desc(Notification.id))
            .limit(30)
        )
    )
    unread_count = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user.id,
            Notification.is_read.is_(False),
        )
    ) or 0
    return {
        "unread_count": int(unread_count),
        "items": [
            {
                "id": n.id,
                "kind": n.kind,
                "title": n.title,
                "body": n.body,
                "action_tab": n.action_tab,
                "action_topic_id": n.action_topic_id,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
    }


@router.post("/api/notifications/read")
def mark_notifications_read(
    payload: NotificationReadIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.notification_id is not None:
        item = db.scalar(
            select(Notification).where(
                Notification.id == payload.notification_id,
                Notification.user_id == user.id,
            )
        )
        if item:
            item.is_read = True
            db.commit()
    else:
        items = list(
            db.scalars(
                select(Notification).where(
                    Notification.user_id == user.id,
                    Notification.is_read.is_(False),
                )
            )
        )
        for n in items:
            n.is_read = True
        if items:
            db.commit()

    unread_count = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user.id,
            Notification.is_read.is_(False),
        )
    ) or 0
    return {"unread_count": int(unread_count)}


@router.get("/api/diagnostic/start")
def diagnostic_start(
    exam_type: Literal["ege", "oge"] | None = Query(default=None),
    subjects: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ex = (exam_type or user.exam_type or "ege").lower()
    if subjects:
        subj_list = [s.strip().lower() for s in subjects.split(",") if s.strip().lower() in ("math", "inf")]
    else:
        subj_list = [s for s in (user.subjects or ["math", "inf"]) if s in ("math", "inf")]
    if not subj_list:
        subj_list = ["math", "inf"]

    per_subj = 3 if len(subj_list) >= 2 else 6
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    selected_tasks: list[Task] = []
    for subj in subj_list[:2]:
        pool = list(
            db.scalars(
                select(Task)
                .where(
                    Task.exam_type == ex,
                    Task.subject == subj,
                    Task.is_active.is_(True),
                    Task.difficulty.in_([1, 2]),
                )
                .order_by(Task.difficulty, Task.topic_id, Task.id)
            )
        )
        pool = [t for t in pool if is_task_publishable(db, t, channel="assessment")[0]]
        used_topics: set[str] = set()
        picked: list[Task] = []
        for t in pool:
            if t.topic_id not in used_topics:
                picked.append(t)
                used_topics.add(t.topic_id)
                if len(picked) >= per_subj:
                    break
        if len(picked) < per_subj:
            picked_ids = {t.id for t in picked}
            for t in pool:
                if t.id not in picked_ids:
                    picked.append(t)
                    if len(picked) >= per_subj:
                        break
        selected_tasks.extend(picked)

    return {
        "exam_type": ex,
        "subjects": subj_list,
        "target_score": user.target_score or 80,
        "tasks": [
            {
                "id": t.id,
                "topic_id": t.topic_id,
                "topic_title": topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id,
                "subject": t.subject,
                "kim_number": t.kim_number,
                "difficulty": t.difficulty,
                "statement_md": t.statement_md,
            }
            for t in selected_tasks
        ],
    }


@router.post("/api/diagnostic/submit")
def diagnostic_submit(
    payload: DiagnosticSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.answers:
        raise HTTPException(status_code=400, detail="Передайте хотя бы один ответ диагностики.")

    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    details: list[dict[str, Any]] = []
    correct_count = 0
    weak_set: list[str] = []
    strong_set: list[str] = []
    wrong_topics: set[str] = set()
    right_topics: set[str] = set()

    for ans in payload.answers:
        task = db.get(Task, ans.task_id)
        if not task:
            continue
        is_ok = bool(evaluate_task_answer(ans.answer, task)["ok"]) if ans.answer.strip() else False
        if is_ok:
            correct_count += 1
            right_topics.add(task.topic_id)
        else:
            wrong_topics.add(task.topic_id)
        details.append({
            "task_id": task.id,
            "topic_id": task.topic_id,
            "topic_title": topic_map[task.topic_id].title if task.topic_id in topic_map else task.topic_id,
            "subject": task.subject,
            "user_answer": ans.answer,
            "expected_answer": task.answer,
            "correct": is_ok,
        })

    if not details:
        raise HTTPException(status_code=400, detail="Не найдено ни одной валидной задачи для проверки.")

    for d in details:
        tid = d["topic_id"]
        if tid in wrong_topics and tid not in weak_set:
            weak_set.append(tid)
        elif tid not in wrong_topics and tid in right_topics and tid not in strong_set:
            strong_set.append(tid)

    total = len(details)
    accuracy_pct = round(correct_count / total * 100)

    # Assemble priority personal plan (up to 6 topics)
    priority_plan: list[dict[str, Any]] = []
    added_tids: set[str] = set()
    for tid in weak_set:
        t = topic_map.get(tid)
        if not t:
            continue
        priority_plan.append({
            "topic_id": tid,
            "title": t.title,
            "subject": t.subject,
            "kim_number": t.kim_number,
            "estimated_minutes": t.estimated_minutes,
            "reason": "Ошибка в диагностике — разобрать в первую очередь",
            "priority": True,
        })
        added_tids.add(tid)

    done_lectures = set(
        db.scalars(select(LectureCompletion.topic_id).where(LectureCompletion.user_id == user.id))
    )
    fallback_topics = [
        t for t in sorted(topic_map.values(), key=lambda x: (x.order_index, x.id))
        if t.exam_type == payload.exam_type and t.id not in added_tids and t.id not in done_lectures
    ]
    for t in fallback_topics:
        if len(priority_plan) >= 6:
            break
        priority_plan.append({
            "topic_id": t.id,
            "title": t.title,
            "subject": t.subject,
            "kim_number": t.kim_number,
            "estimated_minutes": t.estimated_minutes,
            "reason": "Базовая тема выбранного трека",
            "priority": False,
        })
        added_tids.add(t.id)

    prev_diag = user.diag if isinstance(user.diag, dict) else None
    prev_completed = bool(prev_diag and prev_diag.get("completed_at"))
    now_iso = utcnow().isoformat()

    user.exam_type = payload.exam_type
    if payload.exam_type == "oge":
        clamped_target = max(3, min(5, int(payload.target_score or 4)))
    else:
        clamped_target = max(40, min(100, int(payload.target_score or 80)))
    user.target_score = clamped_target
    user.diag = {
        "completed_at": now_iso,
        "exam_type": payload.exam_type,
        "target_score": clamped_target,
        "hours_per_week": payload.hours_per_week,
        "correct_count": correct_count,
        "total": total,
        "accuracy_pct": accuracy_pct,
        "weak_topics": weak_set,
        "strong_topics": strong_set,
        "priority_topics": [p["topic_id"] for p in priority_plan],
    }

    bonus_awarded = 0
    if not prev_completed:
        bonus_awarded = 15
        _add_bonus(
            db,
            user,
            bonus_awarded,
            "diagnostic_complete",
            "Входная диагностика и персональный план",
        )

    _touch_streak(user)
    _create_notification(
        db,
        user.id,
        "diagnostic",
        f"Персональный план готов ({accuracy_pct}%)",
        (
            f"Диагностика пройдена: {correct_count}/{total}. "
            f"Слабых тем: {len(weak_set)}. "
            + (f"Начислено +{bonus_awarded} бонусов!" if bonus_awarded else "План на сегодня обновлён.")
        ),
        action_tab="today",
    )
    _notify_linked_parents(
        db,
        user,
        "diagnostic",
        f"Диагностика пройдена: {user.name}",
        f"{payload.exam_type.upper()}: {correct_count}/{total} ({accuracy_pct}%). Слабых тем для фокуса: {len(weak_set)}.",
    )
    db.add(
        AnalyticsEvent(
            user_id=user.id,
            event="diagnostic_complete",
            meta={
                "exam_type": payload.exam_type,
                "accuracy_pct": accuracy_pct,
                "weak_count": len(weak_set),
            },
        )
    )
    db.commit()

    return {
        "correct_count": correct_count,
        "total": total,
        "accuracy_pct": accuracy_pct,
        "weak_topics": [
            {
                "topic_id": tid,
                "title": topic_map[tid].title if tid in topic_map else tid,
                "subject": topic_map[tid].subject if tid in topic_map else "math",
            }
            for tid in weak_set
        ],
        "strong_topics": [
            {
                "topic_id": tid,
                "title": topic_map[tid].title if tid in topic_map else tid,
                "subject": topic_map[tid].subject if tid in topic_map else "math",
            }
            for tid in strong_set
        ],
        "priority_plan": priority_plan,
        "details": details,
        "bonus_awarded": bonus_awarded,
        "diag": user.diag,
    }
