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
from app.config import settings
from app.quick_lessons import preview as quick_preview
from app.generators_kim44 import geometry_review
from app.content_governance import (
    apply_task_publishable_sql_filter,
    available_practice,
    compute_norm_hash,
    compute_structural_family_id,
    infer_answer_type,
    is_task_publishable,
    is_version_publishable,
    is_commercial_mode,
    lecture_version,
)
from app.database import get_db
from app.generators import generate_batch_for_topic, generate_task
from app.helpers import (
    _add_bonus,
    _answers_match,
    _build_student_summary,
    _compute_all_topics_progress_batched,
    _compute_topic_progress,
    _create_notification,
    _ensure_smart_notifications,
    _ensure_test_tasks,
    effective_answer_type,
    evaluate_task_answer,
    evaluate_typed_answer,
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
    AssessmentSession,
    Attempt,
    BonusLedger,
    Bookmark,
    ContentItem,
    ContentVersion,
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
    BookmarkSaveIn,
    ChallengeClaimIn,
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
    RouteDeferIn,
    RoutePrefsPatchIn,
    RouteReorderIn,
    RouteSkipIn,
    RouteSwapStepIn,
    RouteTransitionAdviceIn,
    SiteAssistantIn,
    SprintSubmitIn,
    TARIFFS,
    TARIFF_MAP,
    TestAnswerItem,
    TestSubmitIn,
    TtsIn,
    TutorChatIn,
)
from app.route_engine import (
    build_personal_route,
    build_progress_insights,
    compute_weekly_challenges,
    generate_transition_advice,
    normalize_route_prefs,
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


@router.get("/api/dashboard")
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    summary = _build_student_summary(db, user)
    now = utcnow()
    reviews = list(
        db.scalars(
            select(SpacedReview)
            .where(SpacedReview.user_id == user.id)
            .order_by(SpacedReview.next_review_at)
        )
    )
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    spaced_list = [
        {
            "topic_id": r.topic_id,
            "title": topic_map[r.topic_id].title if r.topic_id in topic_map else r.topic_id,
            "subject": topic_map[r.topic_id].subject if r.topic_id in topic_map else "math",
            "interval_days": r.interval_days,
            "stage": r.stage,
            "last_score_pct": r.last_score_pct,
            "next_review_at": r.next_review_at.isoformat(),
            "due_now": r.next_review_at <= now,
        }
        for r in reviews
    ]

    # Build actionable today plan (diagnostic weak topics first, then current exam_type)
    diag = user.diag if isinstance(user.diag, dict) else None
    diag_weak = set(diag.get("weak_topics") or []) if diag else set()
    user_exam = (user.exam_type or "ege").lower()

    def _plan_sort_key(tp: dict[str, Any]) -> tuple[int, int, str]:
        tid = tp["topic_id"]
        in_weak = 0 if tid in diag_weak else 1
        exam_match = 0 if (tp.get("exam_type") or "").lower() == user_exam else 1
        return (in_weak, exam_match, tid)

    today_plan: list[dict[str, Any]] = []
    for r in spaced_list:
        if r["due_now"]:
            today_plan.append({
                "kind": "review",
                "topic_id": r["topic_id"],
                "title": f"Повторить тему «{r['title']}»",
                "subtitle": f"Интервал {r['interval_days']} дн. • прошлый результат {r['last_score_pct']}%",
                "minutes": 10,
                "priority": r["topic_id"] in diag_weak,
            })
    for tp in sorted(summary["topics_progress"], key=_plan_sort_key):
        is_prio = tp["topic_id"] in diag_weak
        prio_prefix = "Приоритет по диагностике • " if is_prio else ""
        if not tp["lecture_completed"]:
            today_plan.append({
                "kind": "lecture",
                "topic_id": tp["topic_id"],
                "title": f"Лекция: {tp['title']}",
                "subtitle": f"{prio_prefix}{'Кот Пифагор' if tp['subject'] == 'math' else 'Бобёр Байт'} • +5 бонусов",
                "minutes": tp["estimated_minutes"],
                "priority": is_prio,
            })
        elif not tp["test_passed"]:
            today_plan.append({
                "kind": "test",
                "topic_id": tp["topic_id"],
                "title": f"Контрольная (9 задач): {tp['title']}",
                "subtitle": f"{prio_prefix}Порог зачёта 70% • +10 бонусов за первый зачёт",
                "minutes": 20,
                "priority": is_prio,
            })

    personal_route = build_personal_route(db, user, summary, spaced_list)
    progress_insights = build_progress_insights(db, user, summary)
    weekly_challenges = compute_weekly_challenges(db, user)

    return {
        "stats": {
            "solved_total": summary["solved_total"],
            "accuracy_pct": summary["accuracy_pct"],
            "tests_passed": summary["tests_passed"],
            "mock_exams_count": summary["mock_exams_count"],
            "streak_days": summary["streak_days"],
            "bonus_points": summary["bonus_points"],
            "predicted_scores": summary["predicted_scores"],
            "training_accuracy": summary["training_accuracy"],
            "score_kind": summary["score_kind"],
            "predicted_untested": summary.get("predicted_untested", {"math": False, "inf": False}),
        },
        "today_plan": today_plan[:6],
        "personal_route": personal_route,
        "progress_insights": progress_insights,
        "weekly_challenges": weekly_challenges,
        "spaced_reviews": spaced_list,
        "topics_progress": summary["topics_progress"],
        "diagnostic": diag,
    }


def _practice_solution(task: Task) -> str:
    # Do not rewrite stored versions, commercial materials or historical results.
    if settings.PUBLICATION_MODE == "development" and task.topic_id == "oge-math-10":
        return geometry_review(task.statement_md, task.answer) or task.solution_md
    return task.solution_md


def _has_topic_tariff_access(db: Session, user: User | None, topic: Topic) -> bool:
    """Tariff/commercial gate ONLY (zero prerequisite or sequence locks!)."""
    if settings.BETA_MODE:
        from app.beta import account_allowed
        return bool(user and account_allowed(user) and user.role in ("student", "admin"))
    if topic.is_free_trial:
        return True
    if user is None:
        return False
    if user.role == "admin":
        return True
    sub = _get_active_subscription(db, user.id)
    if not sub:
        return False
    subj_list = [str(s).lower() for s in (sub.subjects or [])]
    return topic.subject.lower() in subj_list


def _require_topic_tariff_access(db: Session, user: User | None, topic: Topic) -> None:
    if not _has_topic_tariff_access(db, user, topic):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Эта тема входит в платный доступ по выбранному предмету. В бесплатном режиме открыты стартовые темы по каждому направлению.",
        )


def _neutral_test_result_meta(correct_count: int, total: int, score_pct: int, is_graded: bool, topic_title: str) -> tuple[str, str, str]:
    if not is_graded:
        return (
            "ungraded",
            "Ещё не проверено",
            f"Тренировочный результат: {correct_count} из {total} ({score_pct}%). Доступ ко всем темам тарифа остаётся открытым.",
        )
    if score_pct >= 90:
        return (
            "excellent",
            "Отличный результат",
            f"Отличный результат: {correct_count} из {total} ({score_pct}%) по теме «{topic_title}». Все материалы остаются доступны в любом порядке.",
        )
    if score_pct >= 70:
        return (
            "confident",
            "Уверенное владение",
            f"Ты правильно решил {correct_count} из {total} заданий ({score_pct}%). Уверенный уровень владения темой «{topic_title}»!",
        )
    if score_pct >= 50:
        return (
            "good",
            "Хороший результат",
            f"Ты правильно решил {correct_count} из {total} заданий ({score_pct}%). Рекомендуем повторить сложные задания темы «{topic_title}». Для уверенного владения попробуй достичь 70% и выше.",
        )
    if score_pct >= 25:
        return (
            "repeat_recommended",
            "Рекомендуем повторить",
            f"Ты правильно решил {correct_count} из {total} заданий ({score_pct}%). Рекомендуем повторить тему «{topic_title}». Для уверенного владения темой попробуй достичь результата 70% и выше.",
        )
    return (
        "initial",
        "Начальный результат",
        f"Ты правильно решил {correct_count} из {total} заданий ({score_pct}%). Это стартовая точка — можно разобрать ошибки, повторить тему «{topic_title}» или перейти к другой теме.",
    )


@router.get("/api/topics")
def list_topics(
    subject: str | None = None,
    exam_type: str | None = None,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    from app.route_engine import compute_neutral_topic_state

    stmt = select(Topic).order_by(Topic.subject, Topic.order_index)
    if subject:
        stmt = stmt.where(Topic.subject == subject)
    if exam_type:
        stmt = stmt.where(Topic.exam_type == exam_type)
    topics = list(db.scalars(stmt))
    topic_by_id = {t.id: t for t in topics}
    if user:
        rows = _compute_all_topics_progress_batched(db, user.id, topics)
        for row in rows:
            t_obj = topic_by_id.get(row["topic_id"])
            row["accessible_by_tariff"] = _has_topic_tariff_access(db, user, t_obj) if t_obj else False
            sc, sl = compute_neutral_topic_state(row)
            row["topic_state"] = sc
            row["topic_state_label"] = sl
        return rows
    return [
        {
            "topic_id": t.id,
            "subject": t.subject,
            "exam_type": t.exam_type,
            "title": t.title,
            "description": t.description,
            "kim_number": t.kim_number,
            "mascot": t.mascot,
            "is_free_trial": t.is_free_trial,
            "accessible_by_tariff": bool(t.is_free_trial),
            "topic_state": "not_started",
            "topic_state_label": "Не изучалась",
            "estimated_minutes": t.estimated_minutes,
            "lecture_completed": False,
            "solved_tasks": 0,
            "attempts_total": 0,
            "accuracy_pct": 0,
            "best_test_score_pct": None,
            "test_passed": False,
            "progress_pct": 0,
            "next_review_at": None,
            "review_interval_days": None,
        }
        for t in topics
    ]


@router.get("/api/topics/{topic_id}")
def get_topic_detail(
    topic_id: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    _require_topic_tariff_access(db, user, topic)
    counts = {}
    for diff in (1, 2, 3):
        c_stmt = apply_task_publishable_sql_filter(
            select(func.count(Task.id)).where(
                Task.topic_id == topic_id,
                Task.difficulty == diff,
            )
        )
        counts[str(diff)] = db.scalar(c_stmt) or 0
    p_stmt = apply_task_publishable_sql_filter(
        select(Task).where(Task.topic_id == topic_id)
    ).order_by(Task.difficulty.asc(), Task.id.asc()).limit(3)
    practice_rows = [t for t in db.scalars(p_stmt) if is_task_publishable(db, t, channel="free_practice")[0]]
    if len(practice_rows) < 3:
        _ensure_test_tasks(db, topic_id)
        p_stmt = apply_task_publishable_sql_filter(
            select(Task).where(Task.topic_id == topic_id)
        ).order_by(Task.difficulty.asc(), Task.id.asc()).limit(3)
        practice_rows = [t for t in db.scalars(p_stmt) if is_task_publishable(db, t, channel="free_practice")[0]]

    # R03: Filter out any lecture segment whose registered ContentVersion or dependency was withdrawn
    raw_lec = get_lecture(topic_id)
    safe_lec = raw_lec
    if is_commercial_mode():
        # No implicit permission for the intro, short lesson, or an unregistered segment.
        visible = [{**s, **({"content_version_id": v.id} if settings.BETA_MODE else {})}
                   for s in (raw_lec or {}).get("segments", [])
                   if (v := lecture_version(db, s, "free_practice"))]
        safe_lec = {"topic_id": topic_id, "requires_audio_release": True, "segments": visible or [{
            "id": f"{topic_id}-unavailable", "withdrawn": True,
            "title": "Лекция пока недоступна", "speech": "", "formula_or_code": "",
            "withdrawn_reason": "Материалы проходят проверку.",
        }]}
    elif raw_lec and isinstance(raw_lec.get("segments"), list):
        safe_segs: list[dict[str, Any]] = []
        for seg in raw_lec["segments"]:
            sid = seg.get("id")
            if sid:
                item = db.scalar(select(ContentItem).where(ContentItem.ref_key == f"lecture_seg:{sid}"))
                if item:
                    ver = db.scalar(
                        select(ContentVersion)
                        .where(ContentVersion.item_id == item.id)
                        .order_by(desc(ContentVersion.revision), desc(ContentVersion.id))
                        .limit(1)
                    )
                    ok_seg, seg_reason = is_version_publishable(db, ver, channel="free_practice")
                    if not ok_seg:
                        safe_segs.append({
                            "id": sid,
                            "title": seg.get("title") or "Блок временно недоступен",
                            "withdrawn": True,
                            "withdrawn_reason": seg_reason,
                            "speech": "",
                            "formula_or_code": "",
                            "kind": seg.get("kind") or topic.subject,
                            "widget": None,
                        })
                        continue
            safe_segs.append(seg)
        safe_lec = {**raw_lec, "segments": safe_segs}
        quick = quick_preview(topic_id, safe_segs, settings.PUBLICATION_MODE)
        if quick:
            safe_lec["quick"] = quick

    if settings.BETA_MODE and user and user.role == 'student':
        from app.beta_analytics import record_event
        record_event(db, user, 'lecture_open', topic=topic)
        db.commit()
    return {
        "topic": {
            "id": topic.id,
            "subject": topic.subject,
            "exam_type": topic.exam_type,
            "title": topic.title,
            "description": topic.description,
            "kim_number": topic.kim_number,
            "mascot": topic.mascot,
            "is_free_trial": topic.is_free_trial,
            "estimated_minutes": topic.estimated_minutes,
        },
        "lecture": safe_lec,
        "task_counts": counts,
        "practice_tasks": [_serialize_task_public(t) for t in practice_rows],
    }


@router.post("/api/topics/{topic_id}/lecture-complete")
def complete_lecture(
    topic_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    _require_topic_tariff_access(db, user, topic)
    if is_commercial_mode():
        segments = (get_lecture(topic_id) or {}).get("segments", [])
        if not segments or not all(lecture_version(db, s, "free_practice") for s in segments):
            raise HTTPException(403, "Лекция пока не выпущена полностью.")
    existing = db.scalar(
        select(LectureCompletion).where(
            LectureCompletion.user_id == user.id,
            LectureCompletion.topic_id == topic_id,
        )
    )
    bonus_awarded = 0
    if not existing:
        db.add(LectureCompletion(user_id=user.id, topic_id=topic_id))
        bonus_awarded = 5
        _add_bonus(db, user, bonus_awarded, "lecture_complete", f"Лекция: {topic.title}")
        _unlock_achievement(db, user.id, "first_lecture")
        _touch_streak(user)
        db.commit()
        db.refresh(user)
    return {
        "ok": True,
        "bonus_awarded": bonus_awarded,
        "bonus_points": user.bonus_points,
    }


@router.get("/api/practice/catalog")
def practice_catalog(db: Session = Depends(get_db)):
    """Count practice on all tariffs separately from administration and tests."""
    stmt = apply_task_publishable_sql_filter(select(Task))
    by_track = {}
    topics = set()
    for task in available_practice(db, stmt):
        track = f"{task.exam_type}_{task.subject}"
        by_track[track] = by_track.get(track, 0) + 1
        topics.add(task.topic_id)
    return {
        "publication_mode": settings.PUBLICATION_MODE,
        "catalog": {
            "student_bank_only": True,
            "topics_total": len(topics),
            "active_tasks_total": sum(by_track.values()),
            "by_track": by_track,
        },
    }


@router.get("/api/tasks")
def list_tasks(
    response: Response,
    subject: str | None = None,
    exam_type: str | None = None,
    topic_id: str | None = None,
    difficulty: int | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if topic_id:
        t_obj = db.get(Topic, topic_id)
        if t_obj:
            _require_topic_tariff_access(db, user, t_obj)
    base_stmt = apply_task_publishable_sql_filter(select(Task))
    if subject:
        base_stmt = base_stmt.where(Task.subject == subject)
    if exam_type:
        base_stmt = base_stmt.where(Task.exam_type == exam_type)
    if topic_id:
        base_stmt = base_stmt.where(Task.topic_id == topic_id)
    if difficulty is not None:
        base_stmt = base_stmt.where(Task.difficulty == difficulty)

    # Filter publishable governance rules & tariff access BEFORE LIMIT and COUNT
    all_candidates = available_practice(db, base_stmt.order_by(Task.difficulty, Task.id))
    topic_cache = {tp.id: tp for tp in db.scalars(select(Topic))}
    eligible = [
        t for t in all_candidates
        if (t.topic_id in topic_cache and _has_topic_tariff_access(db, user, topic_cache[t.topic_id]))
    ]
    if not topic_id:
        eligible.sort(key=lambda t: (t.seed_value, t.id))
    response.headers["X-Total-Count"] = str(len(eligible))
    page = eligible[offset:offset+limit]
    solved = set(db.scalars(select(Attempt.task_id).where(
        Attempt.user_id == user.id, Attempt.correct.is_(True),
        Attempt.task_id.in_([t.id for t in page])))) if user and page else set()
    return [dict(_serialize_task_public(t), solved=t.id in solved, topic_title=topic_cache[t.topic_id].title) for t in page]


@router.post("/api/tasks/{task_id}/hint")
def get_task_hint(
    task_id: int,
    payload: HintIn,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task or not is_task_publishable(db, task, channel="free_practice")[0]:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    _require_topic_tariff_access(db, user, db.get(Topic, task.topic_id))
    hints = task.hints or []
    if not hints:
        raise HTTPException(status_code=404, detail="Для этой задачи нет подсказок.")
    idx = min(payload.step, len(hints)) - 1
    if user:
        ev_name = f"task_hint:{task.id}"
        exists = db.scalar(
            select(AnalyticsEvent.id).where(
                AnalyticsEvent.user_id == user.id,
                AnalyticsEvent.event == ev_name,
            )
        )
        if not exists:
            db.add(
                AnalyticsEvent(
                    user_id=user.id,
                    event=ev_name,
                    meta={"task_id": task.id, "step": idx + 1},
                )
            )
            db.commit()
    return {
        "step": idx + 1,
        "hint": hints[idx],
        "total_hints": len(hints),
    }


@router.post("/api/tasks/{task_id}/attempt")
def submit_attempt(
    task_id: int,
    payload: AttemptIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task or not is_task_publishable(db, task, channel="free_practice")[0]:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    _require_topic_tariff_access(db, user, db.get(Topic, task.topic_id))

    used_hints_int = int(payload.used_hints) if not isinstance(payload.used_hints, bool) else (1 if payload.used_hints else 0)
    # R08: Server-side hint audit — cannot bypass hint penalty by reloading or sending used_hints=0
    hint_ev = db.scalar(
        select(AnalyticsEvent.id).where(
            AnalyticsEvent.user_id == user.id,
            AnalyticsEvent.event == f"task_hint:{task.id}",
        )
    ) is not None
    prev_hinted_att = db.scalar(
        select(Attempt.id).where(
            Attempt.user_id == user.id,
            Attempt.task_id == task.id,
            Attempt.used_hints > 0,
        )
    ) is not None
    effective_hints = max(used_hints_int, 1 if (hint_ev or prev_hinted_att) else 0)

    eval_res = evaluate_task_answer(payload.answer, task)
    is_correct = bool(eval_res["ok"])

    already_solved = db.scalar(
        select(Attempt.id).where(
            Attempt.user_id == user.id,
            Attempt.task_id == task.id,
            Attempt.correct.is_(True),
        )
    ) is not None

    db.add(
        Attempt(
            user_id=user.id,
            task_id=task.id,
            topic_id=task.topic_id,
            user_answer=payload.answer.strip(),
            correct=is_correct,
            used_hints=effective_hints,
        )
    )
    _touch_streak(user)

    bonus_awarded = 0
    if is_correct:
        if not already_solved:
            bonus_awarded = 2 if effective_hints == 0 else 1
            _add_bonus(
                db,
                user,
                bonus_awarded,
                "task_solve",
                f"Верное решение задачи #{task.id}" + (" (без подсказок)" if effective_hints == 0 else " (с подсказкой)"),
            )
        _unlock_achievement(db, user.id, "first_solve")
        no_hints_solved = db.scalar(
            select(func.count(func.distinct(Attempt.task_id))).where(
                Attempt.user_id == user.id,
                Attempt.correct.is_(True),
                Attempt.used_hints == 0,
            )
        ) or 0
        # Account for the current unflushed attempt
        if not already_solved and effective_hints == 0:
            no_hints_solved += 1
        if no_hints_solved >= 5:
            _unlock_achievement(db, user.id, "no_hints_5")

    db.commit()
    db.refresh(user)

    comment = "Верно. Сравни свой ход решения с разбором." if is_correct else "Попробуй ещё раз или открой разбор."

    return {
        "correct": is_correct,
        "expected_answer": task.answer,
        "solution_md": _practice_solution(task),
        "mascot_comment": comment,
        "format_hint": eval_res.get("format_hint"),
        "bonus_awarded": bonus_awarded,
        "bonus_points": user.bonus_points,
    }


def _lecture_statement_norm_hashes(topic_id: str) -> set[str]:
    lec = get_lecture(topic_id)
    out: set[str] = set()
    if not lec:
        return out
    for seg in lec.get("segments") or []:
        ps = (seg.get("problem_statement") or "").strip()
        if ps:
            out.add(compute_norm_hash(ps))
        chk = seg.get("check") or {}
        cq = (chk.get("q") or "").strip()
        if cq:
            out.add(compute_norm_hash(cq))
    return out


def _lecture_structural_family_ids(topic_id: str) -> set[str]:
    lec = get_lecture(topic_id)
    out: set[str] = set()
    if not lec:
        return out
    for seg in lec.get("segments") or []:
        ps = (seg.get("problem_statement") or "").strip()
        if ps:
            out.add(compute_structural_family_id(topic_id, ps))
        chk = seg.get("check") or {}
        cq = (chk.get("q") or "").strip()
        if cq:
            out.add(compute_structural_family_id(topic_id, cq))
    return out


@router.get("/api/topics/{topic_id}/test")
def get_topic_test(
    topic_id: str,
    practice_only: bool = Query(default=False),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    _require_topic_tariff_access(db, user, topic)
    # Spaced review intentionally revisits approved material. It is not a new,
    # independent attestation and never grants another first-pass reward.
    due_review = db.scalar(select(SpacedReview).where(
        SpacedReview.user_id == user.id, SpacedReview.topic_id == topic_id,
        SpacedReview.next_review_at <= utcnow())) if user and not practice_only else None
    prior_pass = db.scalar(select(TestSubmission.id).where(
        TestSubmission.user_id == user.id, TestSubmission.topic_id == topic_id,
        TestSubmission.graded.is_(True), TestSubmission.passed.is_(True))) if due_review else None
    is_review = bool(due_review is not None and prior_pass is not None)
    # R13: Exclude the 3 inline lecture practice tasks (+ student's already solved tasks) from the control test
    practice_ids = set(
        db.scalars(
            apply_task_publishable_sql_filter(select(Task.id).where(Task.topic_id == topic_id))
            .order_by(Task.difficulty.asc(), Task.id.asc())
            .limit(3)
        )
    )
    if user and not is_review:
        solved_ids = set(
            db.scalars(
                select(Attempt.task_id).where(
                    Attempt.user_id == user.id,
                    Attempt.topic_id == topic_id,
                    Attempt.correct.is_(True),
                )
            )
        )
        practice_ids |= solved_ids
    # L03: Exclude any statement OR structural family shown as a worked example or check inside the lecture
    lec_hashes = _lecture_statement_norm_hashes(topic_id)
    lec_fams = _lecture_structural_family_ids(topic_id)
    tasks = _ensure_test_tasks(
        db,
        topic_id,
        exclude_ids=practice_ids,
        exclude_norm_hashes=lec_hashes,
        exclude_family_ids=lec_fams,
    )
    diff_counts = {1: 0, 2: 0, 3: 0}
    for t in tasks:
        if t.difficulty in diff_counts:
            diff_counts[t.difficulty] += 1
    is_complete = len(tasks) == 9 and diff_counts == {1: 4, 2: 3, 3: 2}
    is_graded = bool(is_complete and not practice_only)
    scope = "spaced_review" if is_review else "practice_test" if practice_only else "control_test"
    assessment_id: int | None = None
    if user:
        issued_snapshots = [
            {
                "task_id": t.id,
                "review_due_at": due_review.next_review_at.isoformat() if is_review else None,
                "content_version_id": t.content_version_id,
                "difficulty": t.difficulty,
                "statement_md": t.statement_md,
                "answer": t.answer,
                "answer_type": effective_answer_type(t),
                "answer_spec": t.answer_spec,
                "solution_md": t.solution_md,
                "family_id": t.family_id or compute_structural_family_id(t.topic_id, t.statement_md),
                "norm_hash": t.norm_hash or compute_norm_hash(t.statement_md),
            }
            for t in tasks
        ]
        sess = AssessmentSession(
            user_id=user.id,
            scope=scope,
            topic_id=topic_id,
            skill_matrix_version="2026-v2",
            issued_task_ids=[t.id for t in tasks],
            issued_version_ids=[t.content_version_id for t in tasks],
            issued_snapshots=issued_snapshots,
            expected_count=9,
            is_graded=is_graded,
            scoring_revision="v2",
            state="in_progress",
        )
        db.add(sess)
        db.commit()
        db.refresh(sess)
        assessment_id = sess.id
    notice = (
        "Режим тренировки без обязательной аттестации и оценки: результат не влияет на зачёт темы."
        if practice_only
        else (None if is_complete else "Пока не хватает новых задач для зачёта. Можно потренироваться без оценки. Твой прогресс сохранится.")
    )
    if is_review and is_complete:
        notice = "Интервальное повторение: знакомые задания допустимы. Это не новый независимый зачёт; повторная награда не начисляется."
    return {
        "topic_id": topic_id,
        "title": topic.title,
        "assessment_id": assessment_id,
        "is_spaced_review": is_review,
        "new_attestation": is_graded and not is_review,
        "score_kind": "training_percent",
        "scope": scope,
        "practice_only": practice_only,
        "is_graded": is_graded,
        "expected_count": 9,
        "threshold_pct": 70,
        "total": len(tasks),
        "incomplete_notice": notice,
        "tasks": [_serialize_task_public(t) for t in tasks],
    }


@router.post("/api/topics/{topic_id}/test/submit")
def submit_topic_test(
    topic_id: str,
    payload: TestSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    _require_topic_tariff_access(db, user, topic)

    session: AssessmentSession | None = None
    if payload.assessment_id is not None:
        session = db.get(AssessmentSession, payload.assessment_id)
        if not session or session.user_id != user.id or session.topic_id != topic_id:
            raise HTTPException(status_code=404, detail="Сессия контрольной не найдена.")
        # G07: Idempotent replay — return saved result with zero duplicate events/bonuses
        if session.state in ("finished", "withdrawn_mid_test") and isinstance(session.result_payload, dict):
            if any(
                not is_task_publishable(db, db.get(Task, tid), channel="assessment")[0]
                for tid in (session.issued_task_ids or [])
            ):
                return {**session.result_payload, "items": [], "bonus_awarded": 0, "idempotent_replay": True}
            return {**session.result_payload, "bonus_awarded": 0, "idempotent_replay": True}

    if session is not None:
        # Serialize rewards/review advancement for this pupil on PostgreSQL too.
        # SQLite serializes the following write transaction automatically.
        db.execute(select(User.id).where(User.id == user.id).with_for_update())
        claimed = db.execute(update(AssessmentSession).where(
            AssessmentSession.id == session.id, AssessmentSession.user_id == user.id,
            AssessmentSession.state == "in_progress").values(state="grading").execution_options(synchronize_session=False)).rowcount
        if not claimed:
            sid = session.id
            db.rollback()
            db.expire_all()
            current = db.get(AssessmentSession, sid)
            if current and current.state in {"finished", "withdrawn_mid_test"} and current.result_payload:
                if any(not is_task_publishable(db, db.get(Task, tid), channel="assessment")[0]
                       for tid in (current.issued_task_ids or [])):
                    return {**current.result_payload, "items": [], "bonus_awarded": 0, "idempotent_replay": True}
                return {**current.result_payload, "bonus_awarded": 0, "idempotent_replay": True}
            raise HTTPException(409, "Результат уже обрабатывается. Обновите страницу.")
        if session.scope == 'spaced_review':
            review_now = db.scalar(select(SpacedReview).where(
                SpacedReview.user_id == user.id, SpacedReview.topic_id == topic_id).with_for_update())
            expected_due = (session.issued_snapshots or [{}])[0].get('review_due_at')
            if not review_now or review_now.next_review_at > utcnow() or review_now.next_review_at.isoformat() != expected_due:
                db.rollback()
                raise HTTPException(409, "Это повторение уже выполнено или расписание изменилось. Открой актуальное повторение.")

    ans_by_id: dict[int, str] = {}
    for ans in payload.answers:
        if ans.task_id not in ans_by_id:
            ans_by_id[ans.task_id] = ans.answer

    items: list[dict[str, Any]] = []
    correct_count = 0
    ungraded_reason: str | None = None
    key_changed_during_test = False
    now = utcnow()

    if session is not None:
        issued_ids = list(session.issued_task_ids or [])
        snapshots_list = list(session.issued_snapshots or [])
        snap_by_id = {int(s["task_id"]): s for s in snapshots_list if isinstance(s, dict) and s.get("task_id") is not None}

        # Check mid-test withdrawal BEFORE grading (zero penalty, replacement available!)
        withdrawn_task_ids: list[int] = []
        for idx, tid in enumerate(issued_ids):
            task = db.get(Task, tid)
            issued_vid = (
                (snap_by_id.get(tid) or {}).get("content_version_id")
                if tid in snap_by_id
                else (session.issued_version_ids[idx] if idx < len(session.issued_version_ids or []) else None)
            )
            cv = None
            ver_withdrawn = False
            if issued_vid is not None:
                from app.models import ContentVersion

                cv = db.get(ContentVersion, issued_vid)
                if cv and cv.withdrawn:
                    ver_withdrawn = True
            # A revised key must not invalidate an otherwise valid issued version.
            issued_task = task
            snap = snap_by_id.get(tid)
            if (task and snap and cv and not ver_withdrawn and issued_vid != task.content_version_id
                    and snap.get("answer") is not None and snap.get("answer_type")):
                issued_task = Task(**{col.key: getattr(task, col.key) for col in Task.__table__.columns})
                issued_task.answer = snap["answer"]
                issued_task.answer_type = snap["answer_type"]
                issued_task.content_version_id = issued_vid
            if task is None or task.publish_status == "withdrawn" or ver_withdrawn or (
                not is_task_publishable(db, issued_task, channel="assessment")[0]
            ):
                withdrawn_task_ids.append(tid)

        if withdrawn_task_ids:
            inval_payload = {
                "assessment_id": session.id,
                "graded": False,
                "invalidated_by_withdrawal": True,
                "replacement_available": True,
                "withdrawn_task_ids": withdrawn_task_ids,
                "ungraded_reason": "withdrawn_mid_test",
                "expected_count": session.expected_count,
                "correct_count": 0,
                "total": len(issued_ids),
                "score_pct": 0,
                "threshold_pct": 70,
                "passed": False,
                "next_review_days": None,
                "notice": "Во время контрольной одно из заданий было отозвано. Результат не засчитан и не влияет на повторения — доступна бесплатная замена варианта.",
                "bonus_awarded": 0,
                "key_changed_during_test": False,
                "mascot_summary": "Одно из заданий контрольной отозвано на проверку. Штрафа нет — нажми «Начать новый вариант».",
                "items": [],
            }
            session.state = "withdrawn_mid_test"
            session.finished_at = now
            session.result_payload = inval_payload
            db.commit()
            return inval_payload

        # G06 + Snapshot grading: grade strictly against the saved issued_snapshot (never mutated live task.answer!)
        is_graded = bool(session.is_graded and len(issued_ids) == session.expected_count)
        if not is_graded:
            ungraded_reason = "incomplete_set"
        for tid in issued_ids:
            task = db.get(Task, tid)
            snap = snap_by_id.get(tid)
            if snap is not None:
                expected_ans = str(snap.get("answer") or "")
                a_type = snap.get("answer_type") or infer_answer_type(snap.get("statement_md"), expected_ans)
                a_spec = snap.get("answer_spec")
                stmt_md = str(snap.get("statement_md") or "")
                sol_md = str(snap.get("solution_md") or "")
                diff_val = snap.get("difficulty")
                if task is not None and str(task.answer or "").strip() != expected_ans.strip():
                    key_changed_during_test = True
                raw_ans = ans_by_id.get(tid, "")
                ok = bool(evaluate_typed_answer(raw_ans, expected_ans, answer_type=a_type, answer_spec=a_spec)["ok"]) if raw_ans.strip() else False
                items.append({
                    "task_id": tid,
                    "difficulty": diff_val,
                    "statement_md": stmt_md,
                    "user_answer": raw_ans.strip(),
                    "expected_answer": expected_ans,
                    "answer_type": a_type,
                    "correct": ok,
                    "solution_md": sol_md,
                    "graded_by_snapshot": True,
                    "key_changed_during_test": bool(task is not None and str(task.answer or "").strip() != expected_ans.strip()),
                })
            elif task and task.topic_id == topic_id:
                raw_ans = ans_by_id.get(tid, "")
                ok = bool(evaluate_task_answer(raw_ans, task)["ok"]) if raw_ans.strip() else False
                items.append({
                    "task_id": task.id,
                    "difficulty": task.difficulty,
                    "statement_md": task.statement_md,
                    "user_answer": raw_ans.strip(),
                    "expected_answer": task.answer,
                    "answer_type": effective_answer_type(task),
                    "correct": ok,
                    "solution_md": task.solution_md,
                    "graded_by_snapshot": False,
                })
            else:
                continue
            if ok:
                correct_count += 1
            db.add(
                Attempt(
                    user_id=user.id,
                    task_id=tid,
                    topic_id=topic_id,
                    user_answer=ans_by_id.get(tid, "").strip(),
                    correct=ok,
                    used_hints=0,
                )
            )
        total = len(issued_ids) or len(items)
    else:
        # Stage 2 rule: assessment_id is MANDATORY for graded зачёт!
        is_graded = False
        ungraded_reason = "missing_assessment_id"
        seen_ids: set[int] = set()
        for ans in payload.answers:
            if ans.task_id in seen_ids or len(seen_ids) >= 9:
                continue
            task = db.get(Task, ans.task_id)
            if not task or task.topic_id != topic_id or not is_task_publishable(db, task, channel="assessment")[0]:
                continue
            seen_ids.add(ans.task_id)
            ok = bool(evaluate_task_answer(ans.answer, task)["ok"]) if ans.answer.strip() else False
            if ok:
                correct_count += 1
            items.append({
                "task_id": task.id,
                "difficulty": task.difficulty,
                "statement_md": task.statement_md,
                "user_answer": ans.answer.strip(),
                "expected_answer": task.answer,
                "answer_type": effective_answer_type(task),
                "correct": ok,
                "solution_md": task.solution_md,
            })
            db.add(
                Attempt(
                    user_id=user.id,
                    task_id=task.id,
                    topic_id=topic_id,
                    user_answer=ans.answer.strip(),
                    correct=ok,
                    used_hints=0,
                )
            )
        total = len(items)

    # G05: Never divide an incomplete set by 9; mark incomplete/missing-session set as ungraded practice
    score_pct = round(correct_count / total * 100) if total > 0 else 0
    # G08: Exact integer comparison before rounding (6/9 => 600 < 630 False; 7/9 => 700 >= 630 True)
    passed = bool(is_graded and total > 0 and (correct_count * 100 >= 70 * total))

    bonus_awarded = 0
    next_days = 1
    if is_graded:
        already_passed = db.scalar(
            select(TestSubmission.id).where(
                TestSubmission.user_id == user.id,
                TestSubmission.topic_id == topic_id,
                TestSubmission.passed.is_(True),
            )
        ) is not None

        if passed and not already_passed:
            bonus_awarded = 10
            _add_bonus(db, user, bonus_awarded, "test_passed", f"Контрольная сдана: {topic.title}")
            _unlock_achievement(db, user.id, "test_passed")

        # Spaced repetition update: [1, 3, 7, 14, 30]
        review = db.scalar(
            select(SpacedReview).where(
                SpacedReview.user_id == user.id,
                SpacedReview.topic_id == topic_id,
            )
        )
        if passed:
            new_stage = min(len(REVIEW_INTERVALS) - 1, (review.stage + 1) if review else 0)
        else:
            new_stage = 0
        next_days = REVIEW_INTERVALS[new_stage]
        if not review:
            review = SpacedReview(
                user_id=user.id,
                topic_id=topic_id,
                stage=new_stage,
                interval_days=next_days,
                next_review_at=now + timedelta(days=next_days),
                last_score_pct=score_pct,
                updated_at=now,
            )
            db.add(review)
        else:
            review.stage = new_stage
            review.interval_days = next_days
            review.next_review_at = now + timedelta(days=next_days)
            review.last_score_pct = score_pct
            review.updated_at = now

    db.add(
        TestSubmission(
            user_id=user.id,
            topic_id=topic_id,
            correct_count=correct_count,
            total=total,
            score_pct=score_pct,
            passed=passed,
            details=items,
            assessment_id=session.id if session else None,
            graded=is_graded,
            scoring_revision="v2",
            needs_regrade=key_changed_during_test,
        )
    )
    _touch_streak(user)
    if is_graded and passed:
        _notify_linked_parents(
            db,
            user,
            "test_passed",
            f"{'Выполнено повторение' if session and session.scope == 'spaced_review' else 'Зачтена контрольная'}: {user.name}",
            f"Тема «{topic.title}»: {score_pct}% ({correct_count}/{total}) тренировочных ответов. Это не официальный балл экзамена.",
        )

    status_code_lbl, status_label, recommendation_text = _neutral_test_result_meta(
        correct_count, total, score_pct, is_graded, topic.title
    )
    if not is_graded:
        if ungraded_reason == "missing_assessment_id":
            notice_text = "Самопроверка отправлена без идентификатора сессии (assessment_id). Попытка сохранена как тренировка."
            mascot_summary = recommendation_text
        else:
            notice_text = "Пока не хватает новых задач для полной проверки. Можно потренироваться — прогресс сохранится."
            mascot_summary = recommendation_text
    else:
        notice_text = None
        mascot_summary = recommendation_text

    if session and session.scope == 'spaced_review':
        notice_text = "Интервальное повторение, не новый независимый зачёт. Повторная награда не начисляется."
    result_payload = {
        "assessment_id": session.id if session else None,
        "graded": is_graded,
        "assessment_kind": session.scope if session else "practice_test",
        "new_attestation": bool(is_graded and session and session.scope == "control_test"),
        "score_kind": "training_percent",
        "ungraded_reason": ungraded_reason,
        "invalidated_by_withdrawal": False,
        "replacement_available": False,
        "key_changed_during_test": key_changed_during_test,
        "needs_regrade": key_changed_during_test,
        "expected_count": 9,
        "correct_count": correct_count,
        "total": total,
        "score_pct": score_pct,
        "threshold_pct": 70,
        "passed": passed,
        "result_status_code": status_code_lbl,
        "result_status_label": status_label,
        "recommendation_text": recommendation_text,
        "next_topic_unlocked": True,
        "next_review_days": next_days if is_graded else None,
        "notice": notice_text,
        "bonus_awarded": bonus_awarded,
        "mascot_summary": mascot_summary,
        "items": items,
    }
    if session is not None:
        session.state = "finished"
        session.finished_at = now
        session.result_payload = result_payload
    db.commit()
    return result_payload


@router.post("/api/sprint/start")
def sprint_start(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    weak_tids: list[str] = []

    # 1. Wrong attempts
    wrong_rows = list(
        db.scalars(
            select(Attempt.topic_id)
            .where(Attempt.user_id == user.id, Attempt.correct.is_(False))
            .order_by(desc(Attempt.created_at))
            .limit(40)
        )
    )
    for tid in wrong_rows:
        if tid in topic_map and tid not in weak_tids:
            weak_tids.append(tid)

    # 2. Diagnostic weak topics
    if isinstance(user.diag, dict):
        for tid in user.diag.get("weak_topics") or []:
            if tid in topic_map and tid not in weak_tids:
                weak_tids.append(tid)

    # 3. Failed topic tests
    failed_tests = list(
        db.scalars(
            select(TestSubmission.topic_id)
            .where(TestSubmission.user_id == user.id, TestSubmission.passed.is_(False))
            .order_by(desc(TestSubmission.created_at))
            .limit(20)
        )
    )
    for tid in failed_tests:
        if tid in topic_map and tid not in weak_tids:
            weak_tids.append(tid)

    # Fallback to user's exam_type topics if fewer than 5 weak topics
    ex = (user.exam_type or "ege").lower()
    for t in sorted(topic_map.values(), key=lambda x: (x.exam_type != ex, x.order_index, x.id)):
        if len(weak_tids) >= 5:
            break
        if t.id not in weak_tids:
            weak_tids.append(t.id)

    picked: list[Task] = []
    picked_ids: set[int] = set()
    for tid in weak_tids:
        if len(picked) >= 5:
            break
        candidates = db.scalars(
            apply_task_publishable_sql_filter(select(Task).where(Task.topic_id == tid), channel="assessment")
            .order_by(Task.difficulty, Task.id)
        )
        task = next((t for t in candidates if t.id not in picked_ids
                     and is_task_publishable(db, t, channel="assessment")[0]), None)
        if task:
            picked.append(task)
            picked_ids.add(task.id)

    if len(picked) < 5:
        candidates = db.scalars(
            apply_task_publishable_sql_filter(select(Task), channel="assessment").order_by(Task.difficulty, Task.id)
        )
        for task in candidates:
            if task.id not in picked_ids and is_task_publishable(db, task, channel="assessment")[0]:
                picked.append(task)
                if len(picked) == 5:
                    break

    return {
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
            for t in picked
        ]
    }


@router.post("/api/sprint/submit")
def sprint_submit(
    payload: SprintSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.answers:
        raise HTTPException(status_code=400, detail="Передайте ответы спринта.")
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    correct_count = 0
    details: list[dict[str, Any]] = []
    now = utcnow()
    for ans in payload.answers[:5]:
        task = db.get(Task, ans.task_id)
        if not task or not is_task_publishable(db, task, channel="assessment")[0]:
            continue
        ok = bool(evaluate_task_answer(ans.answer, task)["ok"]) if ans.answer.strip() else False
        if ok:
            correct_count += 1
        db.add(
            Attempt(
                user_id=user.id,
                task_id=task.id,
                topic_id=task.topic_id,
                user_answer=ans.answer.strip(),
                correct=ok,
                used_hints=0,
            )
        )
        if ok:
            rev = db.scalar(
                select(SpacedReview).where(SpacedReview.user_id == user.id, SpacedReview.topic_id == task.topic_id)
            )
            if rev and rev.next_review_at <= now:
                rev.stage = min(len(REVIEW_INTERVALS) - 1, rev.stage + 1)
                rev.interval_days = REVIEW_INTERVALS[rev.stage]
                rev.next_review_at = now + timedelta(days=rev.interval_days)
                rev.updated_at = now
        details.append({
            "task_id": task.id,
            "topic_title": topic_map[task.topic_id].title if task.topic_id in topic_map else task.topic_id,
            "correct": ok,
            "expected_answer": task.answer,
        })

    total = len(details)
    perfect = total >= 5 and correct_count == total
    bonus_awarded = 0
    if perfect:
        today_start = datetime.combine(now.date(), datetime.min.time())
        already_sprint_today = (
            db.scalar(
                select(BonusLedger.id)
                .where(
                    BonusLedger.user_id == user.id,
                    BonusLedger.reason == "weak_sprint_perfect",
                    BonusLedger.created_at >= today_start,
                )
                .limit(1)
            )
            is not None
        )
        if not already_sprint_today:
            bonus_awarded = 8
            _add_bonus(db, user, bonus_awarded, "weak_sprint_perfect", "Спринт слабых мест 5/5 (100%)")
        _notify_linked_parents(
            db,
            user,
            "test_passed",
            f"Спринт закрыт на 100%: {user.name}",
            "Все 5 задач из слабых тем решены верно без подсказок!",
        )
    _touch_streak(user)
    db.commit()
    return {
        "correct_count": correct_count,
        "total": total,
        "perfect": perfect,
        "bonus_awarded": bonus_awarded,
        "details": details,
    }


@router.get("/api/exam-memo")
def get_exam_memo(user: User = Depends(get_current_user)):
    """Short formula/algorithm memo unlocked strictly within 3 days of exam_date."""
    if not user.exam_date:
        return {
            "unlocked": False,
            "days_left": None,
            "reason": "Укажи дату экзамена в «Профиле» — краткая памятка откроется ровно за 3 дня до экзамена (принцип «без шпор»).",
        }
    days_left = (user.exam_date - date.today()).days
    if days_left > 3 or days_left < -1:
        return {
            "unlocked": False,
            "days_left": days_left,
            "reason": f"Без шпор! Краткая памятка откроется за 3 дня до экзамена (осталось {max(0, days_left)} дн.).",
        }
    return {
        "unlocked": True,
        "days_left": max(0, days_left),
        "sections": [
            {
                "title": "Алгебра и анализ",
                "items": [
                    "D = b² − 4ac;  x₁,₂ = (−b ± √D) / (2a)",
                    "Виет: x₁ + x₂ = −b/a,  x₁·x₂ = c/a",
                    "logₐ(b·c) = logₐb + logₐc  (ОДЗ: a>0, a≠1, b>0, c>0)",
                    "(u·v)' = u'v + uv';  экстремум: смена знака f'(x)",
                ],
            },
            {
                "title": "Геометрия и тригонометрия",
                "items": [
                    "sin²α + cos²α = 1;  sin 2α = 2 sin α cos α",
                    "S△ = ½·a·h = ½·a·b·sin γ;  Sтрап = ½·(a+b)·h",
                    "Подобие: площади как k², объёмы как k³",
                    "Теорема косинусов: c² = a² + b² − 2ab cos γ",
                ],
            },
            {
                "title": "Python и алгоритмы",
                "items": [
                    "range(start, stop, step) — stop НЕ входит!",
                    "n // k — целая часть;  n % k — остаток",
                    "int(s, base) — в 10-чную;  bin(n).count('1') — единицы",
                    "@lru_cache(None) — кэш рекурсии для теории игр №19–21",
                ],
            },
            {
                "title": "Логика, кодирование и графы",
                "items": [
                    "A → B ложно только при A=1, B=0",
                    "НЕ(A И B) = НЕ A ИЛИ НЕ B (закон де Моргана)",
                    "Условие Фано: ни один код не является началом другого",
                    "|A ∪ B| = |A| + |B| − |A ∩ B|",
                ],
            },
        ],
    }


def _load_route_for_user(db: Session, user: User) -> dict[str, Any]:
    summary = _build_student_summary(db, user)
    now = utcnow()
    reviews = list(
        db.scalars(
            select(SpacedReview)
            .where(SpacedReview.user_id == user.id)
            .order_by(SpacedReview.next_review_at)
        )
    )
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    spaced_list = [
        {
            "topic_id": r.topic_id,
            "title": topic_map[r.topic_id].title if r.topic_id in topic_map else r.topic_id,
            "subject": topic_map[r.topic_id].subject if r.topic_id in topic_map else "math",
            "interval_days": r.interval_days,
            "stage": r.stage,
            "last_score_pct": r.last_score_pct,
            "next_review_at": r.next_review_at.isoformat(),
            "due_now": r.next_review_at <= now,
        }
        for r in reviews
    ]
    return build_personal_route(db, user, summary, spaced_list)


@router.get("/api/route")
def get_personal_route(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _load_route_for_user(db, user)


@router.patch("/api/route/preferences")
def patch_route_preferences(
    payload: RoutePrefsPatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = normalize_route_prefs(user.route_prefs)
    if payload.enabled is not None:
        prefs["enabled"] = payload.enabled
    if payload.mode is not None:
        prefs["mode"] = payload.mode
        if payload.mode == "free" and payload.enabled is None:
            prefs["enabled"] = False
        elif payload.mode in ("personal", "custom") and payload.enabled is None:
            prefs["enabled"] = True
    if payload.intensity is not None:
        prefs["intensity"] = payload.intensity
    if payload.pinned_order is not None:
        prefs["pinned_order"] = [str(x) for x in payload.pinned_order if x]
    if payload.custom_topics is not None:
        prefs["custom_topics"] = [str(x) for x in payload.custom_topics if x]
        prefs["pinned_order"] = list(prefs["custom_topics"])
    if payload.deferred_topics is not None:
        prefs["deferred_topics"] = [str(x) for x in payload.deferred_topics if x]
    if payload.reset_skipped:
        prefs["skipped_topics"] = []
    if payload.reset_deferred:
        prefs["deferred_topics"] = []
    if payload.onboarding_done is not None:
        prefs["onboarding_done"] = payload.onboarding_done
    user.route_prefs = dict(prefs)

    if payload.exam_type is not None:
        user.exam_type = payload.exam_type
    if payload.subjects is not None and len(payload.subjects) > 0:
        user.subjects = list(dict.fromkeys(payload.subjects))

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

    db.commit()
    db.refresh(user)
    return {"user": _serialize_user(user), "personal_route": _load_route_for_user(db, user)}


@router.post("/api/route/skip")
def skip_route_topic(
    payload: RouteSkipIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not db.get(Topic, payload.topic_id):
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    prefs = normalize_route_prefs(user.route_prefs)
    skipped = list(prefs["skipped_topics"])
    if payload.skip:
        if payload.topic_id not in skipped:
            skipped.append(payload.topic_id)
    else:
        skipped = [tid for tid in skipped if tid != payload.topic_id]
    prefs["skipped_topics"] = skipped
    user.route_prefs = dict(prefs)
    db.commit()
    db.refresh(user)
    return {"personal_route": _load_route_for_user(db, user)}


@router.post("/api/route/defer")
def defer_route_topic(
    payload: RouteDeferIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Defer a topic ('Вернуться позже') without blocking access to it."""
    if not db.get(Topic, payload.topic_id):
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    prefs = normalize_route_prefs(user.route_prefs)
    deferred = list(prefs["deferred_topics"])
    if payload.defer:
        if payload.topic_id not in deferred:
            deferred.append(payload.topic_id)
    else:
        deferred = [tid for tid in deferred if tid != payload.topic_id]
    prefs["deferred_topics"] = deferred
    user.route_prefs = dict(prefs)
    db.commit()
    db.refresh(user)
    return {"personal_route": _load_route_for_user(db, user)}


@router.post("/api/route/swap-step")
def swap_route_step(
    payload: RouteSwapStepIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not db.get(Topic, payload.topic_id):
        raise HTTPException(status_code=404, detail="Тема для замены не найдена.")
    prefs = normalize_route_prefs(user.route_prefs)
    custom = dict(prefs["custom_tasks"])
    custom[payload.step_id] = payload.topic_id
    prefs["custom_tasks"] = custom
    user.route_prefs = dict(prefs)
    db.commit()
    db.refresh(user)
    return {"personal_route": _load_route_for_user(db, user)}


@router.post("/api/route/reorder")
def reorder_route(
    payload: RouteReorderIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = normalize_route_prefs(user.route_prefs)
    prefs["pinned_order"] = list(dict.fromkeys(str(x) for x in payload.topic_ids if x))
    user.route_prefs = dict(prefs)
    db.commit()
    db.refresh(user)
    return {"personal_route": _load_route_for_user(db, user)}


@router.post("/api/route/transition-advice")
def route_transition_advice(
    payload: RouteTransitionAdviceIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_rate_limit(f"transition_advice:{user.id}", 30, 60)
    current_topic = db.get(Topic, payload.current_topic_id)
    if not current_topic:
        raise HTTPException(status_code=404, detail="Текущая тема не найдена.")
    next_topic: Topic | None = None
    if payload.next_topic_id:
        next_topic = db.get(Topic, payload.next_topic_id)
    else:
        route = _load_route_for_user(db, user)
        for item in route.get("sequence") or []:
            if item["topic_id"] != current_topic.id and not item.get("test_passed"):
                next_topic = db.get(Topic, item["topic_id"])
                break
        if next_topic is None:
            next_topic = db.scalar(
                select(Topic)
                .where(
                    Topic.exam_type == current_topic.exam_type,
                    Topic.subject == current_topic.subject,
                    Topic.order_index > current_topic.order_index,
                )
                .order_by(Topic.order_index)
                .limit(1)
            )
    return generate_transition_advice(db, user, current_topic, next_topic)


@router.get("/api/mistakes")
def list_mistakes(
    subject: str | None = None,
    exam_type: str | None = None,
    status: Literal["all", "open", "resolved"] = "all",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(Attempt)
            .where(Attempt.user_id == user.id)
            .order_by(Attempt.created_at.asc())
        )
    )
    by_task: dict[int, dict[str, Any]] = {}
    for a in rows:
        st = by_task.setdefault(
            a.task_id,
            {
                "wrong_count": 0,
                "last_wrong_answer": "",
                "last_wrong_at": None,
                "last_correct_at": None,
            },
        )
        if a.correct:
            st["last_correct_at"] = a.created_at
        else:
            st["wrong_count"] += 1
            st["last_wrong_answer"] = a.user_answer
            st["last_wrong_at"] = a.created_at

    mistake_task_ids = [tid for tid, st in by_task.items() if st["wrong_count"] >= 1]
    if not mistake_task_ids:
        return {"open_count": 0, "resolved_count": 0, "total_count": 0, "items": []}

    tasks = {t.id: t for t in db.scalars(select(Task).where(Task.id.in_(mistake_task_ids)))}
    topics = {tp.id: tp for tp in db.scalars(select(Topic))}

    all_items: list[dict[str, Any]] = []
    open_count = 0
    resolved_count = 0
    for tid in mistake_task_ids:
        task = tasks.get(tid)
        if not task or not is_task_publishable(db, task, channel="free_practice")[0]:
            continue
        topic = topics.get(task.topic_id)
        st = by_task[tid]
        last_w = st["last_wrong_at"]
        last_c = st["last_correct_at"]
        resolved = bool(last_c and last_w and last_c > last_w)
        if resolved:
            resolved_count += 1
        else:
            open_count += 1
        all_items.append({
            "task_id": task.id,
            "topic_id": task.topic_id,
            "topic_title": topic.title if topic else task.topic_id,
            "subject": task.subject,
            "exam_type": task.exam_type,
            "kim_number": task.kim_number,
            "difficulty": task.difficulty,
            "statement_md": task.statement_md,
            "hints_count": len(task.hints or []),
            "last_wrong_answer": st["last_wrong_answer"],
            "wrong_count": st["wrong_count"],
            "last_wrong_at": last_w.isoformat() if last_w else None,
            "resolved": resolved,
            "resolved_at": last_c.isoformat() if resolved and last_c else None,
        })

    all_items.sort(key=lambda x: (1 if x["resolved"] else 0, x["last_wrong_at"] or ""), reverse=False)
    open_items = sorted([x for x in all_items if not x["resolved"]], key=lambda x: x["last_wrong_at"] or "", reverse=True)
    res_items = sorted([x for x in all_items if x["resolved"]], key=lambda x: x["last_wrong_at"] or "", reverse=True)
    ordered = open_items + res_items

    if subject:
        ordered = [x for x in ordered if x["subject"] == subject]
    if exam_type:
        ordered = [x for x in ordered if x["exam_type"] == exam_type]
    open_count = sum(not item["resolved"] for item in ordered)
    resolved_count = sum(item["resolved"] for item in ordered)
    if status == "open":
        ordered = [x for x in ordered if not x["resolved"]]
    elif status == "resolved":
        ordered = [x for x in ordered if x["resolved"]]

    return {
        "open_count": open_count,
        "resolved_count": resolved_count,
        "total_count": open_count + resolved_count,
        "items": ordered,
    }


def _bookmark_ref_keys(db: Session, user_id: int) -> list[str]:
    rows = db.scalars(select(Bookmark).where(Bookmark.user_id == user_id))
    return [f"{b.kind}:{b.ref_id}" for b in rows]


@router.get("/api/bookmarks")
def list_bookmarks(
    kind: Literal["all", "task", "lecture"] = "all",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Bookmark).where(Bookmark.user_id == user.id).order_by(desc(Bookmark.created_at))
    if kind != "all":
        stmt = stmt.where(Bookmark.kind == kind)
    rows = list(db.scalars(stmt))

    topics = {tp.id: tp for tp in db.scalars(select(Topic))}
    task_ids = [int(b.ref_id) for b in rows if b.kind == "task" and b.ref_id.isdigit()]
    tasks = {t.id: t for t in db.scalars(select(Task).where(Task.id.in_(task_ids)))} if task_ids else {}

    items = []
    for b in rows:
        t_obj = tasks.get(int(b.ref_id)) if (b.kind == "task" and b.ref_id.isdigit()) else None
        if t_obj and not is_task_publishable(db, t_obj, channel="free_practice")[0]:
            t_obj = None
        tp_id = b.topic_id or (t_obj.topic_id if t_obj else (b.ref_id if b.kind == "lecture" else None))
        tp_obj = topics.get(tp_id) if tp_id else None
        items.append({
            "id": b.id,
            "kind": b.kind,
            "ref_id": b.ref_id,
            "topic_id": tp_id,
            "topic_title": tp_obj.title if tp_obj else "",
            "subject": t_obj.subject if t_obj else (tp_obj.subject if tp_obj else "math"),
            "kim_number": t_obj.kim_number if t_obj else (tp_obj.kim_number if tp_obj else ""),
            "statement_md": t_obj.statement_md if t_obj else "",
            "title": b.title or (tp_obj.title if tp_obj else ""),
            "note": b.note or "",
            "created_at": b.created_at.isoformat(),
        })
    return {
        "items": items,
        "ref_keys": _bookmark_ref_keys(db, user.id),
    }


@router.post("/api/bookmarks")
def save_bookmark(
    payload: BookmarkSaveIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bm = db.scalar(
        select(Bookmark).where(
            Bookmark.user_id == user.id,
            Bookmark.kind == payload.kind,
            Bookmark.ref_id == payload.ref_id,
        )
    )
    if bm:
        if payload.topic_id is not None:
            bm.topic_id = payload.topic_id
        if payload.title is not None:
            bm.title = payload.title
        bm.note = payload.note or ""
        bm.created_at = utcnow()
    else:
        bm = Bookmark(
            user_id=user.id,
            kind=payload.kind,
            ref_id=payload.ref_id,
            topic_id=payload.topic_id,
            title=payload.title or "",
            note=payload.note or "",
        )
        db.add(bm)
    db.commit()
    db.refresh(bm)
    return {
        "item": {
            "id": bm.id,
            "kind": bm.kind,
            "ref_id": bm.ref_id,
            "topic_id": bm.topic_id,
            "title": bm.title,
            "note": bm.note,
            "created_at": bm.created_at.isoformat(),
        },
        "ref_keys": _bookmark_ref_keys(db, user.id),
    }


@router.delete("/api/bookmarks/{bookmark_id}")
def delete_bookmark(
    bookmark_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bm = db.get(Bookmark, bookmark_id)
    if not bm or bm.user_id != user.id:
        raise HTTPException(status_code=404, detail="Закладка не найдена.")
    db.delete(bm)
    db.commit()
    return {
        "ok": True,
        "ref_keys": _bookmark_ref_keys(db, user.id),
    }


@router.post("/api/challenges/claim")
def claim_weekly_challenge(
    payload: ChallengeClaimIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wc = compute_weekly_challenges(db, user)
    target_item = next((x for x in wc["items"] if x["code"] == payload.code), None)
    if not target_item:
        raise HTTPException(status_code=404, detail="Челлендж не найден.")
    if target_item["claimed"]:
        raise HTTPException(status_code=400, detail="Награда за этот челлендж уже получена.")
    if not target_item["completed"]:
        raise HTTPException(status_code=400, detail="Челлендж ещё не выполнен до конца.")

    reason = f"challenge:{wc['week_key']}:{target_item['code']}"
    reward = int(target_item["reward"])
    _add_bonus(db, user, reward, reason, f"Челлендж недели: {target_item['title']}")
    db.commit()
    db.refresh(user)
    return {
        "ok": True,
        "bonus_awarded": reward,
        "bonus_points": user.bonus_points,
        "weekly_challenges": compute_weekly_challenges(db, user),
    }
