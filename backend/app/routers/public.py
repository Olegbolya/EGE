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
from app.tts_service import synthesize_speech

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "service": "bez-shpor-api", "db": "ok"}


@router.post("/api/leads")
def create_lead(payload: LeadIn, db: Session = Depends(get_db)):
    check_rate_limit(f"leads:{(payload.email or 'anon').strip().lower()}", 10, 60)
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
