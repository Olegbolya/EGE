from __future__ import annotations

import logging
import secrets
from datetime import date, datetime, timedelta
from typing import Any, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, func, select, text, update
from sqlalchemy.orm import Session

from app.code_sandbox import run_python_sandbox
from app.content_governance import (
    apply_task_publishable_sql_filter,
    is_task_publishable,
    preview_leaf_versions,
)
from app.database import get_db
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
    MockExamDraftIn,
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

from app.exam_state import (
    checked_answers, current_tasks, exam_clock, owned_exam, public_exam, save_draft, task_snapshot,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def _score_mock_exam(subject: str, exam_type: str, correct_count: int, total: int) -> tuple[int, int | None]:
    return round(correct_count * 100 / max(total, 1)), None


def _assemble_mock_exam_tasks(
    db: Session,
    subject: str,
    exam_type: str,
    mode: str = "quick",
    *, publication_mode: str | None = None,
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

    # One candidate query instead of a topic x difficulty N+1 scan. The full
    # rights gate runs lazily on each candidate before it can enter the exam.
    rows = list(db.scalars(apply_task_publishable_sql_filter(
        select(Task).where(Task.topic_id.in_(topic_map), Task.difficulty.in_((1, 2, 3))),
        channel="exam", mode=publication_mode).order_by(Task.id)))
    roots = preview_leaf_versions(db, rows)
    grouped: dict[tuple[int, str], list[Task]] = {}
    for row in rows:
        grouped.setdefault((row.difficulty, row.topic_id), []).append(row)
    rng = secrets.SystemRandom()
    for pool in grouped.values():
        rng.shuffle(pool)

    for diff, needed in plan_counts:
        buckets = {t.id: grouped.get((diff, t.id), []) for t in topics}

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
                while pool:
                    task = pool.pop()
                    if task.id in chosen_ids or not is_task_publishable(
                            db, task, channel="exam", mode=publication_mode, _clean_roots=roots)[0]:
                        continue
                    chosen.append(task)
                    chosen_ids.add(task.id)
                    topic_pick_counts[topic.id] += 1
                    global_cursor = (idx + 1) % len(topics)
                    picked_for_diff += 1
                    picked_this_round = True
                    break
                if picked_this_round:
                    break
            if not picked_this_round:
                raise HTTPException(status_code=409, detail="Пока недостаточно заданий для выбранного варианта.")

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
    score_text = f"{pct}% верных в этой тренировке"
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
        mode=payload.mode,
        issued_snapshots=[task_snapshot(t) for t in tasks],
        time_limit_sec=time_limit,
        total=len(tasks),
        started_at=now,
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)

    return public_exam(db, exam)


@router.post("/api/exams/{exam_id}/submit")
def submit_mock_exam(
    exam_id: int,
    payload: MockExamSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exam = owned_exam(db, exam_id, user)
    if exam.status == "in_progress":
        # Atomic write claim: concurrent submitters wait, then observe finished state.
        claimed = db.execute(update(MockExam).where(
            MockExam.id == exam.id, MockExam.user_id == user.id,
            MockExam.status == "in_progress",
        ).values(status="grading").execution_options(synchronize_session=False))
        db.refresh(exam)
        if claimed.rowcount == 1:
            current_tasks(db, exam)
        elif exam.status != "finished":
            raise HTTPException(409, "Попытка уже обрабатывается.")
    elif exam.status != "finished":
        raise HTTPException(409, "Попытка завершена без оценки.")

    topic_map = {t.id: t for t in db.scalars(select(Topic))}

    if exam.status == "finished":
        # Preserve the score even when the archived questions can no longer be shown.
        visible_items = []
        for item in exam.details or []:
            tid = item.get("task_id")
            task = db.get(Task, tid) if tid else None
            if (task and is_task_publishable(db, task, channel="exam")[0]
                    and item.get("statement_md") == task.statement_md
                    and item.get("solution_md") == task.solution_md):
                visible_items.append(item)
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
            "score_kind": "training_percent",
            "grade_oge": exam.grade_oge,
            "elapsed_sec": min(exam.time_limit_sec, max(0, elapsed)),
            "weak_topics": weak_topics,
            "bonus_awarded": 0,
            "mascot_summary": _build_mock_exam_mascot_summary(
                exam.subject, exam.exam_type, exam.correct_count, exam.total,
                exam.scaled_score, exam.grade_oge, weak_topics,
            ),
            "items": visible_items,
        }

    clock = exam_clock(exam)
    if payload.expected_revision is not None and payload.expected_revision != exam.draft_revision:
        db.rollback()
        raise HTTPException(409, "Ответы изменены в другой вкладке. Загрузите сохранённую версию.")
    received = checked_answers(exam, payload.answers)
    # Late requests may finish an exam, but cannot add/change answers after the deadline.
    draft = dict(exam.answer_draft or {})
    if not clock["expired"]:
        draft.update(received)
    answer_map = {int(key): value for key, value in draft.items()}
    exam.answer_draft = draft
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

    elapsed_sec = clock["elapsed_sec"]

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
    score_desc = f"{scaled_score}% верных в тренировке ({primary_score}/{total}); не официальный балл"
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
        "score_kind": "training_percent",
        "grade_oge": grade_oge,
        "elapsed_sec": elapsed_sec,
        "expired": clock["expired"],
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
            "score_kind": "training_percent",
            "grade_oge": e.grade_oge,
            "weak_topics": [
                {"topic_id": w_tid, "title": topic_map[w_tid].title if w_tid in topic_map else w_tid}
                for w_tid in (e.weak_topic_ids or [])
            ],
            "finished_at": e.finished_at.isoformat() if e.finished_at else None,
        }
        for e in exams
    ]


@router.get("/api/exams/active")
def list_active_exams(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exams = db.scalars(select(MockExam).where(MockExam.user_id == user.id,
                       MockExam.status == "in_progress").order_by(desc(MockExam.id))).all()
    return {"items": [{"exam_id": e.id, "subject": e.subject, "exam_type": e.exam_type,
                       "mode": e.mode, "answered_count": sum(bool(v) for v in (e.answer_draft or {}).values()),
                       "total": e.total, **exam_clock(e)} for e in exams]}


@router.get("/api/exams/{exam_id}")
def resume_mock_exam(exam_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return public_exam(db, owned_exam(db, exam_id, user))


@router.put("/api/exams/{exam_id}/draft")
def save_mock_exam_draft(exam_id: int, payload: MockExamDraftIn,
                         user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return save_draft(db, owned_exam(db, exam_id, user), payload.answers, payload.expected_revision)


@router.post("/api/exams/{exam_id}/abandon")
def abandon_mock_exam(exam_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exam = owned_exam(db, exam_id, user)
    db.execute(update(MockExam).where(MockExam.id == exam.id, MockExam.status == "in_progress")
               .values(status="abandoned", finished_at=utcnow(), answer_draft={}))
    db.commit()
    return {"exam_id": exam.id, "abandoned": exam.status == "abandoned"}
