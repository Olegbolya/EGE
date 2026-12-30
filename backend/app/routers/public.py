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
    ContentIssueReport,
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
    ContentIssueCreateIn,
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
from app.tts_service import synthesize_speech

logger = logging.getLogger(__name__)
router = APIRouter()


import json
import os
import subprocess
from pathlib import Path


def _read_app_version() -> str:
    env_ver = (os.getenv("APP_VERSION") or "").strip()
    if env_ver:
        return env_ver
    for candidate in (Path("/app/version.txt"), Path("/opt/ege/site/version.txt"), Path(__file__).resolve().parents[3] / "site" / "version.txt"):
        try:
            if candidate.is_file():
                val = candidate.read_text(encoding="utf-8").strip()
                if val:
                    return val
        except OSError:
            pass
    try:
        out = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL, timeout=2)
        val = out.decode("utf-8").strip()
        if val:
            return val
    except Exception:
        pass
    return "dev"


@router.get("/api/legal/operator")
def get_legal_operator_config():
    """Return configured NPD executor fields — empty values stay None (never invented)."""
    def _clean(val: str | None) -> str | None:
        s = str(val or "").strip()
        return s if s else None

    fio = _clean(settings.LEGAL_EXECUTOR_FIO)
    inn = _clean(settings.LEGAL_EXECUTOR_INN)
    email = _clean(settings.LEGAL_CONTACT_EMAIL)
    addr = _clean(settings.LEGAL_POSTAL_ADDRESS)
    docs_date = _clean(settings.LEGAL_DOCS_DATE)
    return {
        "executor_fio": fio,
        "executor_inn": inn,
        "executor_status": _clean(settings.LEGAL_EXECUTOR_STATUS) or "Физическое лицо — плательщик НПД",
        "contact_email": email,
        "postal_address": addr,
        "docs_date": docs_date,
        "docs_version": _clean(settings.LEGAL_DOCS_VERSION) or "draft-2026-03.1",
        "auto_renew_enabled": bool(settings.ENABLE_AUTO_RENEW),
        "filled": bool(fio and inn and email and addr and docs_date),
    }


@router.get("/api/landing/widgets")
def landing_widgets():
    source = ""
    if settings.PUBLICATION_MODE == "development":
        source = (Path(__file__).parent.parent / "landing_widgets.js").read_text(encoding="utf-8")
    return Response(source, media_type="application/javascript", headers={"Cache-Control": "no-store"})


@router.get("/api/landing/demos")
def landing_demos():
    from fastapi.responses import JSONResponse
    if settings.PUBLICATION_MODE != "development":
        raise HTTPException(403, "Демонстрационные задания пока недоступны.")
    data = json.loads((Path(__file__).parent.parent / "landing_demos.json").read_text(encoding="utf-8"))
    return JSONResponse(data, headers={"Cache-Control": "no-store"})


@router.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": "bez-shpor-api",
        "db": "ok",
        "version": _read_app_version(),
    }


@router.get("/api/meta/version")
def meta_version(db: Session = Depends(get_db)):
    """Service build & catalog report without any personal data (R01)."""
    from app.content_governance import compute_commercial_readiness

    topics = list(db.scalars(select(Topic)))
    task_counts_rows = db.execute(
        select(Task.exam_type, Task.subject, func.count(Task.id))
        .where(Task.is_active.is_(True))
        .group_by(Task.exam_type, Task.subject)
    ).all()
    by_track: dict[str, int] = {
        "ege_math": 0,
        "ege_inf": 0,
        "oge_math": 0,
        "oge_inf": 0,
    }
    active_tasks_total = 0
    for exam_t, subj, cnt in task_counts_rows:
        key = f"{(exam_t or '').lower()}_{(subj or '').lower()}"
        c_int = int(cnt or 0)
        active_tasks_total += c_int
        if key in by_track:
            by_track[key] += c_int
    readiness = compute_commercial_readiness(db)
    return {
        "service": "bez-shpor-api",
        "version": _read_app_version(),
        "publication_mode": readiness["publication_mode"],
        "commercial_ready": readiness["commercial_ready"],
        "tasks_commercial_verified": readiness["tasks_commercial_verified"],
        "tasks_unverified_live": readiness["tasks_unverified_live"],
        "demo_login_enabled": bool(settings.ENABLE_DEMO_LOGIN),
        "llm_configured": bool(settings.LLM_API_KEY or settings.LLM_FALLBACK_API_KEY),
        "tts_configured": bool(settings.YANDEX_TTS_API_KEY),
        "catalog": {
            "topics_total": len(topics),
            "active_tasks_total": active_tasks_total,
            "by_track": by_track,
        },
    }


@router.post("/api/leads")
def create_lead(payload: LeadIn, db: Session = Depends(get_db)):
    if not (payload.email.strip() or (payload.contact or "").strip()):
        raise HTTPException(400, "Укажите контакт для ответа.")
    check_rate_limit(f"leads:{(payload.email or payload.contact or "anon").strip().lower()}", 10, 60)
    lead = Lead(
        ticket_number=_new_ticket_number(),
        kind=payload.kind,
        name=payload.name,
        email=payload.email.strip().lower(),
        contact=payload.contact,
        topic=payload.topic,
        message=payload.message,
        meta=payload.meta,
        status="new",
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return {"id": lead.id, "ticket_number": lead.ticket_number, "status": "ok"}


@router.post("/api/events")
def track_event(
    payload: EventIn,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    if settings.BETA_MODE:
        if not user:
            raise HTTPException(401, "Требуется аккаунт.")
        # Completion/attempt/start counts come from server transactions, not client claims.
        if user.role != 'student' or payload.event not in {'lecture_unclear', 'feedback_open', 'session_start'}:
            return {"ok": True}
        check_rate_limit(f"beta_events:{user.id}", 60, 60)
        raw = payload.meta or {}
        topic = db.get(Topic, raw.get('topic_id')) if isinstance(raw.get('topic_id'), str) else None
        from app.beta_analytics import record_event
        record_event(db, user, payload.event, topic=topic)
        db.commit()
        return {"ok": True}
    ev = AnalyticsEvent(
        user_id=user.id if user else None,
        event=payload.event,
        path=payload.path,
        meta=payload.meta,
    )
    db.add(ev)
    db.commit()
    return {"ok": True}


@router.post("/api/site-assistant")
def site_assistant(payload: SiteAssistantIn, db: Session = Depends(get_db)):
    ans = answer_site_assistant(payload.message)
    resp: dict[str, Any] = {
        "reply": ans["reply"],
        "suggestions": ans["suggestions"],
    }
    if ans.get("needs_ticket"):
        lead = Lead(
            ticket_number=_new_ticket_number(),
            kind="support",
            name=None,
            email=(payload.email or "unknown@bezshpor.local").strip().lower(),
            topic="site_assistant_escalation",
            message=payload.message,
            status="new",
        )
        db.add(lead)
        db.commit()
        db.refresh(lead)
        resp["ticket_number"] = lead.ticket_number
    return resp


@router.post("/api/content/issues")
def create_content_issue(
    payload: ContentIssueCreateIn,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Report a content/key/formatting issue WITHOUT attaching chat history (Section 9)."""
    cv_id = payload.content_version_id
    comment = (payload.comment or "").strip() or None
    if settings.BETA_MODE and user:
        from app.security import anonymize_text
        check_rate_limit(f"content_issue:{user.id}", 10, 60)
        comment = anonymize_text(comment or "", extra_names=user.name.split()) or None
    if cv_id is None and payload.task_id is not None:
        task = db.get(Task, payload.task_id)
        if task:
            cv_id = task.content_version_id
    issue = ContentIssueReport(
        ticket_number=_new_ticket_number(),
        user_id=user.id if user else None,
        task_id=payload.task_id,
        lecture_segment_id=payload.lecture_segment_id,
        content_version_id=cv_id,
        reason=payload.reason,
        comment=comment,
        status="new",
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    ver_label = f"v{issue.content_version_id}" if issue.content_version_id else (f"task-{issue.task_id}" if issue.task_id else issue.ticket_number)
    return {
        "id": issue.id,
        "ticket_number": issue.ticket_number,
        "version_label": ver_label,
        "status": issue.status,
        "message": f"Спасибо, мы получили замечание к версии {ver_label}. Статус можно проверить в разделе «Обращения».",
    }


@router.get("/api/content/issues")
def list_my_content_issues(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(ContentIssueReport)
            .where(ContentIssueReport.user_id == user.id)
            .order_by(desc(ContentIssueReport.id))
            .limit(50)
        )
    )
    return [
        {
            "id": r.id,
            "ticket_number": r.ticket_number,
            "task_id": r.task_id,
            "lecture_segment_id": r.lecture_segment_id,
            "content_version_id": r.content_version_id,
            "reason": r.reason,
            "comment": r.comment,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
