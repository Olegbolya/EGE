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
from app.content_governance import is_task_publishable
from app.tts_service import synthesize_speech

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/api/parent/link")
def parent_link_child(
    payload: ParentLinkIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.parent_privacy import build_parent_child_view

    if user.role != "parent" or (settings.BETA_MODE and user.age_category != "adult_18_plus"):
        raise HTTPException(403, "Привязка доступна только совершеннолетнему родителю.")
    if settings.BETA_MODE:
        check_rate_limit(f"beta_family:{user.id}", 12, 60)
    code = payload.invite_code.strip().upper()
    child = db.scalar(select(User).where(User.invite_code == code, User.role == "student"))
    if not child:
        raise HTTPException(status_code=404, detail="Ученик с таким кодом приглашения не найден.")
    if settings.BETA_MODE:
        from app.routers.beta import request_family
        return request_family(db, user, child)
    if child.id == user.id:
        raise HTTPException(status_code=400, detail="Нельзя привязать собственный аккаунт.")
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

    if user.role != "parent":
        raise HTTPException(403, "Только родительский кабинет.")
    from app.beta import account_allowed
    links = list(db.scalars(select(ParentLink).where(ParentLink.parent_id == user.id)))
    result: list[dict[str, Any]] = []
    for lnk in links:
        child = db.get(User, lnk.child_id)
        if not child or (settings.BETA_MODE and not account_allowed(child)):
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
        from app.beta import purge_child_notifications
        from app.models import BetaFamilyRequest
        from sqlalchemy import update
        purge_child_notifications(db, lnk.child_id, lnk.parent_id)
        db.execute(update(BetaFamilyRequest).where(BetaFamilyRequest.parent_id == lnk.parent_id,
            BetaFamilyRequest.child_id == lnk.child_id).values(status="revoked", decided_at=utcnow()))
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
    if settings.BETA_MODE and user.role == "parent":
        from app.beta import account_allowed
        from app.parent_privacy import can_notify_parent_stats
        valid_ids = {l.child_id for l in db.scalars(select(ParentLink).where(ParentLink.parent_id == user.id))
                     if (c := db.get(User, l.child_id)) and account_allowed(c) and can_notify_parent_stats(c)}
        items = [n for n in items if n.action_tab != "parent" or n.child_id in valid_ids]
        unread_count = sum(not n.is_read for n in items)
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

    if settings.BETA_MODE:
        from app.beta_analytics import record_event
        for subject in sorted({task.subject for task in selected_tasks}):
            record_event(db, user, 'diagnostic_open', exam_type=ex, subject=subject)
        db.commit()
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

    seen_task_ids = set()
    for ans in payload.answers:
        if ans.task_id in seen_task_ids:
            raise HTTPException(422, "Задача диагностики не может быть отправлена дважды.")
        seen_task_ids.add(ans.task_id)
        task = db.get(Task, ans.task_id)
        if task and task.exam_type != payload.exam_type:
            raise HTTPException(422, "Задача относится к другому экзамену.")
        if not task or not is_task_publishable(db, task, channel="assessment")[0]:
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
                "subjects": sorted({d['subject'] for d in details}),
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
