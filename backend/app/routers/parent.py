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
from app.tts_service import synthesize_speech

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/api/parent/link")
def parent_link_child(
    payload: ParentLinkIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    code = payload.invite_code.strip().upper()
    child = db.scalar(select(User).where(User.invite_code == code, User.role == "student"))
    if not child:
        raise HTTPException(status_code=404, detail="Ученик с таким кодом приглашения не найден.")
    if child.id == user.id:
        raise HTTPException(status_code=400, detail="Нельзя привязать собственный аккаунт.")
    existing = db.scalar(
        select(ParentLink).where(
            ParentLink.parent_id == user.id,
            ParentLink.child_id == child.id,
        )
    )
    if not existing:
        db.add(ParentLink(parent_id=user.id, child_id=child.id))
        db.commit()
    summary = _build_student_summary(db, child)
    return {
        "child": {
            "id": child.id,
            "name": child.name,
            "grade": child.grade,
            "exam_type": child.exam_type,
            "target_score": child.target_score,
            "stats": {
                "solved_total": summary["solved_total"],
                "accuracy_pct": summary["accuracy_pct"],
                "tests_passed": summary["tests_passed"],
                "streak_days": summary["streak_days"],
                "predicted_scores": summary["predicted_scores"],
            },
            "weak_topics": summary["weak_topics"],
        }
    }


@router.get("/api/parent/children")
def parent_children(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    links = list(db.scalars(select(ParentLink).where(ParentLink.parent_id == user.id)))
    result: list[dict[str, Any]] = []
    now = utcnow()
    week_ago = now - timedelta(days=7)
    all_topics = {t.id: t for t in db.scalars(select(Topic))}
    for lnk in links:
        child = db.get(User, lnk.child_id)
        if not child:
            continue
        summary = _build_student_summary(db, child)
        sub = _get_active_subscription(db, child.id)
        weekly_attempts = db.scalar(
            select(func.count(Attempt.id)).where(
                Attempt.user_id == child.id,
                Attempt.created_at >= week_ago,
            )
        ) or 0
        weekly_correct = db.scalar(
            select(func.count(Attempt.id)).where(
                Attempt.user_id == child.id,
                Attempt.created_at >= week_ago,
                Attempt.correct.is_(True),
            )
        ) or 0
        weekly_tests = db.scalar(
            select(func.count(TestSubmission.id)).where(
                TestSubmission.user_id == child.id,
                TestSubmission.created_at >= week_ago,
            )
        ) or 0

        child_exams = list(
            db.scalars(
                select(MockExam)
                .where(MockExam.user_id == child.id, MockExam.status == "finished")
                .order_by(desc(MockExam.finished_at), desc(MockExam.id))
                .limit(10)
            )
        )
        mock_exams_list = [
            {
                "exam_id": e.id,
                "subject": e.subject,
                "exam_type": e.exam_type,
                "correct_count": e.correct_count,
                "total": e.total,
                "scaled_score": e.scaled_score,
                "grade_oge": e.grade_oge,
                "weak_topics": [
                    all_topics[w_tid].title if w_tid in all_topics else w_tid
                    for w_tid in (e.weak_topic_ids or [])
                ],
                "finished_at": e.finished_at.isoformat() if e.finished_at else None,
            }
            for e in child_exams
        ]

        four_weeks_ago = now - timedelta(days=28)
        recent_attempts = list(
            db.scalars(
                select(Attempt).where(
                    Attempt.user_id == child.id,
                    Attempt.created_at >= four_weeks_ago,
                )
            )
        )
        recent_tests = list(
            db.scalars(
                select(TestSubmission).where(
                    TestSubmission.user_id == child.id,
                    TestSubmission.created_at >= four_weeks_ago,
                )
            )
        )

        cur_math = int(summary["predicted_scores"].get("math", 45))
        cur_inf = int(summary["predicted_scores"].get("inf", 45))
        weekly_dynamics: list[dict[str, Any]] = []
        # Compute 4 sequential 7-day buckets (oldest -> current week)
        raw_buckets: list[dict[str, Any]] = []
        for idx in range(3, -1, -1):
            w_end = now - timedelta(days=idx * 7)
            w_start = w_end - timedelta(days=7)
            b_att = [a for a in recent_attempts if w_start <= a.created_at < w_end]
            b_ok = sum(1 for a in b_att if a.correct)
            b_tests = sum(
                1 for ts in recent_tests
                if w_start <= ts.created_at < w_end and ts.passed
            )
            b_exams_math = [
                e.scaled_score for e in child_exams
                if e.finished_at and w_start <= e.finished_at < w_end
                and e.subject == "math" and e.exam_type == "ege"
            ]
            b_exams_inf = [
                e.scaled_score for e in child_exams
                if e.finished_at and w_start <= e.finished_at < w_end
                and e.subject == "inf" and e.exam_type == "ege"
            ]
            end_lbl = w_end.strftime("%d.%m")
            start_lbl = w_start.strftime("%d.%m")
            raw_buckets.append({
                "label": "Эта нед." if idx == 0 else f"{start_lbl}–{end_lbl}",
                "attempts": len(b_att),
                "correct": b_ok,
                "accuracy_pct": round(b_ok / len(b_att) * 100) if b_att else 0,
                "tests_passed": b_tests,
                "exam_math": round(sum(b_exams_math) / len(b_exams_math)) if b_exams_math else None,
                "exam_inf": round(sum(b_exams_inf) / len(b_exams_inf)) if b_exams_inf else None,
            })

        # Derive historical score trend backwards from current predicted scores
        m_val = cur_math
        i_val = cur_inf
        scored_rev: list[tuple[int, int]] = []
        for idx_rev in range(3, -1, -1):
            b = raw_buckets[idx_rev]
            if idx_rev == 3:
                scored_rev.append((cur_math, cur_inf))
            else:
                next_b = raw_buckets[idx_rev + 1]
                step_m = 2 + (2 if next_b["tests_passed"] > 0 else 0) + (1 if next_b["attempts"] >= 5 else 0)
                step_i = 2 + (2 if next_b["tests_passed"] > 0 else 0) + (1 if next_b["attempts"] >= 5 else 0)
                m_val = b["exam_math"] if b["exam_math"] is not None else (0 if cur_math == 0 else max(35, min(98, m_val - step_m)))
                i_val = b["exam_inf"] if b["exam_inf"] is not None else (0 if cur_inf == 0 else max(35, min(98, i_val - step_i)))
                scored_rev.append((m_val, i_val))
        scored_fwd = list(reversed(scored_rev))
        for idx_b, b in enumerate(raw_buckets):
            weekly_dynamics.append({
                "label": b["label"],
                "attempts": b["attempts"],
                "correct": b["correct"],
                "accuracy_pct": b["accuracy_pct"],
                "tests_passed": b["tests_passed"],
                "score_math": scored_fwd[idx_b][0],
                "score_inf": scored_fwd[idx_b][1],
            })

        # Activity heatmap (last 28 days) + pace traffic light + recent milestones
        child_lectures = list(
            db.scalars(
                select(LectureCompletion).where(
                    LectureCompletion.user_id == child.id,
                    LectureCompletion.completed_at >= four_weeks_ago,
                )
            )
        )
        day_counts: dict[str, int] = {}
        for a in recent_attempts:
            dk = a.created_at.date().isoformat()
            day_counts[dk] = day_counts.get(dk, 0) + 1
        for ts in recent_tests:
            dk = ts.created_at.date().isoformat()
            day_counts[dk] = day_counts.get(dk, 0) + 2
        for lc in child_lectures:
            dk = lc.completed_at.date().isoformat()
            day_counts[dk] = day_counts.get(dk, 0) + 2

        today_d = date.today()
        activity_heatmap: list[dict[str, Any]] = []
        for offset in range(27, -1, -1):
            dd = today_d - timedelta(days=offset)
            cnt = int(day_counts.get(dd.isoformat(), 0))
            lvl = 0 if cnt == 0 else (1 if cnt <= 2 else (2 if cnt <= 5 else 3))
            activity_heatmap.append({
                "date": dd.isoformat(),
                "label": dd.strftime("%d.%m"),
                "count": cnt,
                "level": lvl,
            })

        active_days_28 = sum(1 for item in activity_heatmap if item["count"] > 0)
        active_days_7 = sum(1 for item in activity_heatmap[-7:] if item["count"] > 0)
        if active_days_28 >= 10 or (active_days_7 >= 5 and weekly_attempts >= 15):
            pace_status = {
                "code": "great",
                "label": "Отличный рывок",
                "hint": f"Стабильный темп: {active_days_28} активных дн. за 4 недели — так держать!",
                "active_days_28": active_days_28,
                "active_days_7": active_days_7,
            }
        elif weekly_attempts >= 3 or weekly_tests >= 1 or active_days_7 >= 2:
            pace_status = {
                "code": "on_track",
                "label": "Идёт по плану",
                "hint": "Хороший рабочий ритм. Можно добавить 1–2 интервальных повторения.",
                "active_days_28": active_days_28,
                "active_days_7": active_days_7,
            }
        else:
            pace_status = {
                "code": "needs_support",
                "label": "Нужна поддержка",
                "hint": "На этой неделе мало занятий — поддержите ребёнка мягко, без давления.",
                "active_days_28": active_days_28,
                "active_days_7": active_days_7,
            }

        milestones: list[dict[str, Any]] = []
        for e in child_exams[:3]:
            subj_lbl = "Математика" if e.subject == "math" else "Информатика"
            sc = f"Оценка {e.grade_oge}" if e.exam_type == "oge" else f"{e.scaled_score}/100"
            milestones.append({
                "kind": "mock_exam",
                "title": f"Пробник {e.exam_type.upper()} · {subj_lbl}: {sc}",
                "date": e.finished_at.isoformat() if e.finished_at else None,
            })
        for ts in sorted(recent_tests, key=lambda x: x.created_at, reverse=True)[:3]:
            if ts.passed:
                t_obj = all_topics.get(ts.topic_id)
                milestones.append({
                    "kind": "test_passed",
                    "title": f"Зачёт по теме «{t_obj.title if t_obj else ts.topic_id}» ({ts.score_pct}%)",
                    "date": ts.created_at.isoformat(),
                })
        milestones.sort(key=lambda x: x["date"] or "", reverse=True)
        recent_milestones = milestones[:5]

        # Respect student's parent_stats_enabled privacy control (never expose AI chat history)
        stats_enabled = bool(getattr(child, "parent_stats_enabled", True))
        result.append({
            "id": child.id,
            "name": child.name,
            "email": child.email,
            "grade": child.grade,
            "exam_type": child.exam_type,
            "subjects": child.subjects,
            "target_score": child.target_score,
            "access_basis": "По коду-приглашению ученика",
            "linked_at": lnk.created_at.isoformat() if lnk.created_at else None,
            "stats_enabled": stats_enabled,
            "stats_hidden_notice": None if stats_enabled else "Ученик ограничил показ подробной статистики.",
            "stats": {
                "solved_total": summary["solved_total"] if stats_enabled else 0,
                "accuracy_pct": summary["accuracy_pct"] if stats_enabled else 0,
                "tests_passed": summary["tests_passed"] if stats_enabled else 0,
                "streak_days": summary["streak_days"] if stats_enabled else 0,
                "predicted_scores": summary["predicted_scores"] if stats_enabled else {"math": 0, "inf": 0},
            },
            "weak_topics": summary["weak_topics"] if stats_enabled else [],
            "topics_progress": summary["topics_progress"] if stats_enabled else [],
            "subscription": _serialize_subscription(sub),
            "mock_exams": mock_exams_list if stats_enabled else [],
            "weekly_dynamics": weekly_dynamics if stats_enabled else [],
            "activity_heatmap": activity_heatmap if stats_enabled else [],
            "pace_status": pace_status if stats_enabled else None,
            "recent_milestones": recent_milestones if stats_enabled else [],
            "weekly_report": (
                {
                    "attempts": weekly_attempts,
                    "correct": weekly_correct,
                    "accuracy_pct": round(weekly_correct / weekly_attempts * 100) if weekly_attempts else 0,
                    "tests_taken": weekly_tests,
                    "summary_text": (
                        f"За последние 7 дней: {weekly_attempts} {_ru_plural(weekly_attempts, 'тренировочная попытка', 'тренировочные попытки', 'тренировочных попыток')} "
                        f"({weekly_correct} {_ru_plural(weekly_correct, 'верная', 'верные', 'верных')}), "
                        f"{weekly_tests} {_ru_plural(weekly_tests, 'проверка знаний', 'проверки знаний', 'проверок знаний')}. "
                        f"Приоритет: {summary['weak_topics'][0]['title'] if summary['weak_topics'] else 'закрепление пройденного'}."
                    ),
                }
                if stats_enabled
                else {
                    "attempts": 0,
                    "correct": 0,
                    "accuracy_pct": 0,
                    "tests_taken": 0,
                    "summary_text": "Ученик ограничил показ подробной статистики.",
                }
            ),
        })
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
