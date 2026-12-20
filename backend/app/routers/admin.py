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


@router.get("/api/admin/overview")
def admin_overview(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users_total = db.scalar(select(func.count(User.id))) or 0
    students_total = db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0
    tasks_total = db.scalar(select(func.count(Task.id))) or 0
    tasks_active = db.scalar(select(func.count(Task.id)).where(Task.is_active.is_(True))) or 0
    attempts_total = db.scalar(select(func.count(Attempt.id))) or 0
    tests_total = db.scalar(select(func.count(TestSubmission.id))) or 0
    leads_total = db.scalar(select(func.count(Lead.id))) or 0
    orders_paid = db.scalar(select(func.count(Order.id)).where(Order.status == "paid")) or 0
    revenue_rub = db.scalar(
        select(func.coalesce(func.sum(Order.final_price_rub), 0)).where(Order.status == "paid")
    ) or 0
    return {
        "users_total": users_total,
        "students_total": students_total,
        "tasks_total": tasks_total,
        "tasks_active": tasks_active,
        "attempts_total": attempts_total,
        "tests_total": tests_total,
        "leads_total": leads_total,
        "orders_paid": orders_paid,
        "revenue_rub": int(revenue_rub),
    }


@router.get("/api/admin/tasks")
def admin_list_tasks(
    topic_id: str | None = None,
    subject: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(Task).order_by(desc(Task.id)).limit(limit)
    if topic_id:
        stmt = stmt.where(Task.topic_id == topic_id)
    if subject:
        stmt = stmt.where(Task.subject == subject)
    tasks = list(db.scalars(stmt))
    return [_serialize_task_admin(t) for t in tasks]


@router.post("/api/admin/tasks/generate")
def admin_generate_tasks(
    payload: AdminGenerateIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    topics = list(db.scalars(select(Topic).where(Topic.subject == payload.subject)))
    created: list[dict[str, Any]] = []
    for t in topics:
        counts = {
            1: max(1, payload.count_per_topic // 3 + (1 if payload.count_per_topic % 3 >= 1 else 0)),
            2: max(0, payload.count_per_topic // 3 + (1 if payload.count_per_topic % 3 >= 2 else 0)),
            3: max(0, payload.count_per_topic // 3),
        }
        batch = generate_batch_for_topic(t.id, counts=counts)
        for item in batch:
            new_t = Task(**item)
            db.add(new_t)
            db.flush()
            created.append(_serialize_task_admin(new_t))
    db.commit()
    return {"created_count": len(created), "tasks": created}


@router.post("/api/admin/tasks")
def admin_create_task(
    payload: AdminTaskCreateIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    topic = db.get(Topic, payload.topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    new_t = Task(
        topic_id=topic.id,
        subject=topic.subject,
        exam_type=topic.exam_type,
        kim_number=payload.kim_number,
        difficulty=payload.difficulty,
        statement_md=payload.statement_md,
        answer=payload.answer,
        solution_md=payload.solution_md,
        hints=payload.hints,
        source=payload.source,
        license=payload.license,
        is_active=payload.is_active,
    )
    db.add(new_t)
    db.commit()
    db.refresh(new_t)
    return {"task": _serialize_task_admin(new_t)}


@router.patch("/api/admin/tasks/{task_id}")
def admin_patch_task(
    task_id: int,
    payload: AdminTaskPatchIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    if payload.is_active is not None:
        task.is_active = payload.is_active
    if payload.source is not None:
        task.source = payload.source
    db.commit()
    db.refresh(task)
    return {"task": _serialize_task_admin(task)}


@router.get("/api/admin/leads")
def admin_list_leads(
    limit: int = Query(default=100, ge=1, le=500),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    leads = list(db.scalars(select(Lead).order_by(desc(Lead.id)).limit(limit)))
    return [
        {
            "id": l.id,
            "ticket_number": l.ticket_number,
            "kind": l.kind,
            "name": l.name,
            "email": l.email,
            "contact": l.contact,
            "topic": l.topic,
            "message": l.message,
            "meta": l.meta,
            "status": l.status,
            "created_at": l.created_at.isoformat(),
        }
        for l in leads
    ]


@router.get("/api/admin/funnel")
def admin_funnel(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    landing_views = db.scalar(
        select(func.count(AnalyticsEvent.id)).where(AnalyticsEvent.event == "landing_view")
    ) or 0
    diag_done = db.scalar(
        select(func.count(AnalyticsEvent.id)).where(AnalyticsEvent.event == "diagnostic_complete")
    ) or 0
    users_total = db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0
    lectures_completed = db.scalar(select(func.count(LectureCompletion.id))) or 0
    tests_passed = db.scalar(
        select(func.count(TestSubmission.id)).where(TestSubmission.passed.is_(True))
    ) or 0
    mock_exams_finished = db.scalar(
        select(func.count(MockExam.id)).where(MockExam.status == "finished")
    ) or 0
    orders_paid = db.scalar(select(func.count(Order.id)).where(Order.status == "paid")) or 0
    feedback_total = db.scalar(
        select(func.count(Lead.id)).where(Lead.kind == "beta_feedback")
    ) or 0
    return {
        "landing_views": int(landing_views),
        "diagnostic_complete": int(diag_done),
        "students_total": int(users_total),
        "lectures_completed": int(lectures_completed),
        "tests_passed": int(tests_passed),
        "mock_exams_finished": int(mock_exams_finished),
        "orders_paid": int(orders_paid),
        "feedback_total": int(feedback_total),
    }


@router.post("/api/feedback")
def submit_beta_feedback(
    payload: BetaFeedbackIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_rate_limit(f"feedback:{user.id}", 10, 60)
    lead = Lead(
        ticket_number=_new_ticket_number(),
        kind="beta_feedback",
        name=user.name,
        email=user.email,
        topic=f"Бета-отзыв ({payload.area}) · {payload.rating}/5",
        message=payload.message.strip(),
        meta={"rating": payload.rating, "area": payload.area, "role": user.role},
        status="new",
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return {"ok": True, "id": lead.id, "ticket_number": lead.ticket_number}
