from __future__ import annotations

import logging
import secrets
from datetime import date, datetime, timedelta
from typing import Any, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from app.code_sandbox import run_python_sandbox
from app.config import settings
from app import student_bank
from app.content_governance import (
    apply_task_publishable_sql_filter,
    is_family_withdrawn,
    is_task_publishable,
    register_task_governance,
)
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
    effective_answer_type,
    evaluate_task_answer,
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

EGE_MATH_SCALE_10: dict[int, int] = {
    0: 0, 1: 11, 2: 22, 3: 33, 4: 45, 5: 58, 6: 68, 7: 76, 8: 84, 9: 92, 10: 100,
}
EGE_INF_SCALE_10: dict[int, int] = {
    0: 0, 1: 10, 2: 20, 3: 30, 4: 42, 5: 55, 6: 66, 7: 75, 8: 84, 9: 92, 10: 100,
}


def _score_mock_exam(subject: str, exam_type: str, correct_count: int, total: int) -> tuple[int, int | None]:
    if student_bank.enabled():
        return round(correct_count * 100 / max(total, 1)), None
    if exam_type == "ege":
        scale = EGE_MATH_SCALE_10 if subject == "math" else EGE_INF_SCALE_10
        key = max(0, min(10, round(correct_count * 10 / max(total, 1))))
        return scale[key], None
    # R04: For short OGE training sessions, do NOT fabricate an official exam grade (2-5) from raw counts.
    pct = round(correct_count / max(total, 1) * 100)
    return pct, None


def _assemble_mock_exam_tasks(
    db: Session,
    subject: str,
    exam_type: str,
    mode: str = "quick",
) -> tuple[list[Task], dict[str, Topic]]:
    topics = list(
        db.scalars(
            select(Topic)
            .where(Topic.subject == subject, Topic.exam_type == exam_type)
            .order_by(Topic.order_index)
        )
    )
    if not topics:
        raise HTTPException(status_code=404, detail="Темы для выбранного трека не найдены.")
    topic_map = {t.id: t for t in topics}
    chosen: list[Task] = []
    chosen_ids: set[int] = set()

    plan_counts = ((1, 6), (2, 7), (3, 5)) if mode == "full" else ((1, 4), (2, 4), (3, 2))
    # Rotate topic cursor across ALL difficulties so exams cover maximum distinct topics (skill matrix v2)
    topic_pick_counts: dict[str, int] = {t.id: 0 for t in topics}
    global_cursor = 0

    for diff, needed in plan_counts:
        buckets: dict[str, list[Task]] = {}
        for t in topics:
            rows = list(
                db.scalars(
                    apply_task_publishable_sql_filter(
                        select(Task).where(
                            Task.topic_id == t.id,
                            Task.difficulty == diff,
                        ), channel="exam"
                    ).order_by(Task.id)
                )
            )
            if student_bank.enabled():
                secrets.SystemRandom().shuffle(rows)
            buckets[t.id] = [
                r for r in rows
                if r.id not in chosen_ids and is_task_publishable(db, r, channel="exam")[0]
            ]

        picked_for_diff = 0
        safety = 0
        while picked_for_diff < needed and safety < 80:
            safety += 1
            # Prefer least-covered topics first while rotating cleanly
            ordered_topics = sorted(
                range(len(topics)),
                key=lambda i: (topic_pick_counts[topics[i].id], (i - global_cursor) % len(topics)),
            )
            picked_this_round = False
            for idx in ordered_topics:
                topic = topics[idx]
                pool = buckets[topic.id]
                if pool:
                    task = pool.pop(0)
                    if task.id in chosen_ids:
                        continue
                    chosen.append(task)
                    chosen_ids.add(task.id)
                    topic_pick_counts[topic.id] += 1
                    global_cursor = (idx + 1) % len(topics)
                    picked_for_diff += 1
                    picked_this_round = True
                    break
            if not picked_this_round:
                if student_bank.enabled() or settings.PUBLICATION_MODE == "commercial":
                    raise HTTPException(status_code=409, detail="Пока недостаточно заданий для выбранного варианта.")
                topic = topics[global_cursor % len(topics)]
                global_cursor = (global_cursor + 1) % len(topics)
                if is_family_withdrawn(db, topic.id):
                    continue
                new_data = generate_task(topic.id, diff)
                new_task = Task(**new_data)
                db.add(new_task)
                db.flush()
                register_task_governance(db, new_task)
                chosen.append(new_task)
                chosen_ids.add(new_task.id)
                topic_pick_counts[topic.id] += 1
                picked_for_diff += 1

    return chosen, topic_map


def _build_mock_exam_mascot_summary(
    subject: str,
    exam_type: str,
    correct_count: int,
    total: int,
    scaled_score: int,
    grade_oge: int | None,
    weak_topics: list[dict[str, str]],
) -> str:
    weak_note = (
        f" Подтянем темы: {', '.join(w['title'] for w in weak_topics[:3])} — уже добавил их в план повторений!"
        if weak_topics
        else " Ошибок нет — отличная форма!"
    )
    pct = round(correct_count / max(total, 1) * 100)
    if student_bank.enabled():
        score_text = f"{pct}% верных в этой тренировке"
    elif exam_type == "ege":
        score_text = f"тренировочный ориентир {scaled_score}/100 ({pct}% верных)"
    else:
        score_text = f"{pct}% верных · тренировка формата КИМ"
    if subject == "math":
        return f"Мяу, тренировка сдана: {correct_count} из {total} — {score_text}.{weak_note}"
    return f"Бобёр Байт проверил тренировку: {correct_count} из {total} — {score_text}.{weak_note}"


@router.post("/api/exams/start")
def start_mock_exam(
    payload: MockExamStartIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tasks, topic_map = _assemble_mock_exam_tasks(db, payload.subject, payload.exam_type, mode=payload.mode)
    now = utcnow()
    time_limit = 5400 if payload.mode == "full" else 1800
    exam = MockExam(
        user_id=user.id,
        subject=payload.subject,
        exam_type=payload.exam_type,
        status="in_progress",
        task_ids=[t.id for t in tasks],
        time_limit_sec=time_limit,
        total=len(tasks),
        started_at=now,
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)

    return {
        "exam_id": exam.id,
        "subject": exam.subject,
        "exam_type": exam.exam_type,
        "skill_matrix_version": "2026-v2",
        "covered_topics_count": len({t.topic_id for t in tasks}),
        "time_limit_sec": exam.time_limit_sec,
        "started_at": exam.started_at.isoformat(),
        "tasks": [
            {
                "id": t.id,
                "topic_id": t.topic_id,
                "topic_title": topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id,
                "kim_number": t.kim_number,
                "difficulty": t.difficulty,
                "answer_type": effective_answer_type(t),
                "content_version_id": t.content_version_id,
                "statement_md": t.statement_md,
            }
            for t in tasks
        ],
    }


@router.post("/api/exams/{exam_id}/submit")
def submit_mock_exam(
    exam_id: int,
    payload: MockExamSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exam = db.get(MockExam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Пробный экзамен не найден.")
    if exam.user_id != user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к этому пробному экзамену.")

    topic_map = {t.id: t for t in db.scalars(select(Topic))}

    if exam.status == "finished":
        weak_topics = [
            {"topic_id": tid, "title": topic_map[tid].title if tid in topic_map else tid}
            for tid in (exam.weak_topic_ids or [])
        ]
        elapsed = (
            int((exam.finished_at - exam.started_at).total_seconds())
            if exam.finished_at and exam.started_at
            else 0
        )
        return {
            "exam_id": exam.id,
            "subject": exam.subject,
            "exam_type": exam.exam_type,
            "correct_count": exam.correct_count,
            "total": exam.total,
            "primary_score": exam.primary_score,
            "scaled_score": exam.scaled_score,
            "grade_oge": exam.grade_oge,
            "elapsed_sec": max(0, elapsed),
            "weak_topics": weak_topics,
            "bonus_awarded": 0,
            "mascot_summary": _build_mock_exam_mascot_summary(
                exam.subject, exam.exam_type, exam.correct_count, exam.total,
                exam.scaled_score, exam.grade_oge, weak_topics,
            ),
            "items": exam.details or [],
        }

    answer_map = {a.task_id: (a.answer or "").strip() for a in payload.answers}
    items: list[dict[str, Any]] = []
    correct_count = 0
    weak_topic_ids: list[str] = []
    weak_seen: set[str] = set()
    now = utcnow()

    for tid in (exam.task_ids or []):
        task = db.get(Task, tid)
        if not task or not is_task_publishable(db, task, channel="exam")[0]:
            raise HTTPException(409, "Набор обновился. Начните новый вариант без штрафа.")
        user_ans = answer_map.get(tid, "")
        ok = bool(evaluate_task_answer(user_ans, task)["ok"]) if user_ans else False
        if ok:
            correct_count += 1
        elif task.topic_id not in weak_seen:
            weak_seen.add(task.topic_id)
            weak_topic_ids.append(task.topic_id)

        topic_title = topic_map[task.topic_id].title if task.topic_id in topic_map else task.topic_id
        items.append({
            "task_id": task.id,
            "topic_title": topic_title,
            "kim_number": task.kim_number,
            "difficulty": task.difficulty,
            "statement_md": task.statement_md,
            "user_answer": user_ans,
            "expected_answer": task.answer,
            "correct": ok,
            "solution_md": task.solution_md,
        })
        db.add(
            Attempt(
                user_id=user.id,
                task_id=task.id,
                topic_id=task.topic_id,
                user_answer=user_ans,
                correct=ok,
                used_hints=0,
            )
        )

    total = len(exam.task_ids or []) or 10
    primary_score = correct_count
    scaled_score, grade_oge = _score_mock_exam(exam.subject, exam.exam_type, correct_count, total)

    # Put weak topics into SpacedReview if missing
    for w_tid in weak_topic_ids:
        existing_review = db.scalar(
            select(SpacedReview).where(
                SpacedReview.user_id == user.id,
                SpacedReview.topic_id == w_tid,
            )
        )
        if not existing_review:
            db.add(
                SpacedReview(
                    user_id=user.id,
                    topic_id=w_tid,
                    stage=0,
                    interval_days=1,
                    next_review_at=now + timedelta(days=1),
                    last_score_pct=round(correct_count / total * 100),
                    updated_at=now,
                )
            )

    # Award +15 bonus once per day when accuracy >= 50% (anti-farming) and unlock first_mock_exam
    bonus_awarded = 0
    if total > 0 and correct_count * 2 >= total:
        today_start = datetime.combine(now.date(), datetime.min.time())
        already_exam_bonus_today = (
            db.scalar(
                select(BonusLedger.id)
                .where(
                    BonusLedger.user_id == user.id,
                    BonusLedger.reason == "mock_exam_finish",
                    BonusLedger.created_at >= today_start,
                )
                .limit(1)
            )
            is not None
        )
        if not already_exam_bonus_today:
            bonus_awarded = 15
            _add_bonus(
                db,
                user,
                bonus_awarded,
                "mock_exam_finish",
                f"Пробный экзамен ({exam.exam_type.upper()} {exam.subject}): {correct_count}/{total}",
            )
    _unlock_achievement(db, user.id, "first_mock_exam")
    _touch_streak(user)

    elapsed_sec = (
        max(0, min(exam.time_limit_sec * 4, int(payload.elapsed_sec)))
        if payload.elapsed_sec is not None
        else max(0, int((now - exam.started_at).total_seconds()))
    )

    exam.status = "finished"
    exam.correct_count = correct_count
    exam.total = total
    exam.primary_score = primary_score
    exam.scaled_score = scaled_score
    exam.grade_oge = grade_oge
    exam.weak_topic_ids = weak_topic_ids
    exam.details = items
    exam.finished_at = now

    subj_label = "Математика" if exam.subject == "math" else "Информатика"
    score_desc = (
        f"ориентир {scaled_score}/100"
        if exam.exam_type == "ege"
        else f"{scaled_score}% верных ({primary_score}/{total})"
    )
    _create_notification(
        db,
        user.id,
        "mock_exam",
        f"Пробник сдан: {exam.exam_type.upper()} · {subj_label}",
        f"Результат: {score_desc}, верных {correct_count}/{total}. Начислено +{bonus_awarded} бонусов.",
        action_tab="exams",
    )
    _notify_linked_parents(
        db,
        user,
        "mock_exam",
        f"Сдан пробник: {user.name}",
        f"{exam.exam_type.upper()} · {subj_label}: {score_desc} (верных {correct_count}/{total}).",
    )
    db.commit()
    db.refresh(exam)

    weak_topics = [
        {"topic_id": w_tid, "title": topic_map[w_tid].title if w_tid in topic_map else w_tid}
        for w_tid in weak_topic_ids
    ]

    return {
        "exam_id": exam.id,
        "subject": exam.subject,
        "exam_type": exam.exam_type,
        "correct_count": correct_count,
        "total": total,
        "primary_score": primary_score,
        "scaled_score": scaled_score,
        "grade_oge": grade_oge,
        "elapsed_sec": elapsed_sec,
        "weak_topics": weak_topics,
        "bonus_awarded": bonus_awarded,
        "mascot_summary": _build_mock_exam_mascot_summary(
            exam.subject, exam.exam_type, correct_count, total, scaled_score, grade_oge, weak_topics,
        ),
        "items": items,
    }


@router.get("/api/exams/history")
def list_mock_exam_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    exams = list(
        db.scalars(
            select(MockExam)
            .where(MockExam.user_id == user.id, MockExam.status == "finished")
            .order_by(desc(MockExam.finished_at), desc(MockExam.id))
        )
    )
    return [
        {
            "exam_id": e.id,
            "subject": e.subject,
            "exam_type": e.exam_type,
            "correct_count": e.correct_count,
            "total": e.total,
            "primary_score": e.primary_score,
            "scaled_score": e.scaled_score,
            "grade_oge": e.grade_oge,
            "weak_topics": [
                {"topic_id": w_tid, "title": topic_map[w_tid].title if w_tid in topic_map else w_tid}
                for w_tid in (e.weak_topic_ids or [])
            ],
            "finished_at": e.finished_at.isoformat() if e.finished_at else None,
        }
        for e in exams
    ]
