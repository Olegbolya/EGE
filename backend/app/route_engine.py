from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import settings
from app.helpers import _compute_topic_progress
from app.llm_gateway import MASCOT_META, ask_mascot
from app.models import Attempt, BonusLedger, MockExam, Task, TestSubmission, Topic, User, utcnow
from app.security import anonymize_text

logger = logging.getLogger(__name__)

INTENSITY_CONFIG: dict[str, dict[str, Any]] = {
    "light": {
        "label": "Лёгкий",
        "target_min": 15,
        "practice_count": 3,
        "practice_min": 6,
    },
    "normal": {
        "label": "Обычный",
        "target_min": 25,
        "practice_count": 5,
        "practice_min": 10,
    },
    "intense": {
        "label": "Интенсивный",
        "target_min": 45,
        "practice_count": 8,
        "practice_min": 15,
    },
}


def _ru_plural(n: int, form1: str, form2: str, form5: str) -> str:
    n_abs = abs(int(n))
    if 11 <= (n_abs % 100) <= 14:
        return form5
    r = n_abs % 10
    if r == 1:
        return form1
    if 2 <= r <= 4:
        return form2
    return form5


TOPIC_STATE_LABELS: dict[str, str] = {
    "not_started": "Не изучалась",
    "recommended": "Рекомендуемая",
    "in_progress": "В процессе",
    "needs_review": "Требует повторения",
    "good": "Хороший результат",
    "excellent": "Отличный результат",
}


def compute_neutral_topic_state(tp: dict[str, Any] | None, *, is_recommended: bool = False, is_due: bool = False) -> tuple[str, str]:
    p = tp or {}
    best = p.get("best_test_score_pct")
    lec_done = bool(p.get("lecture_completed"))
    solved = int(p.get("solved_tasks") or 0)
    attempts = int(p.get("attempts_total") or 0)
    if best is not None:
        if best >= 90:
            return "excellent", TOPIC_STATE_LABELS["excellent"]
        if best >= 70:
            return "good", TOPIC_STATE_LABELS["good"]
        return "needs_review", TOPIC_STATE_LABELS["needs_review"]
    if is_due:
        return "needs_review", TOPIC_STATE_LABELS["needs_review"]
    if lec_done or solved > 0 or attempts > 0:
        return "in_progress", TOPIC_STATE_LABELS["in_progress"]
    if is_recommended:
        return "recommended", TOPIC_STATE_LABELS["recommended"]
    return "not_started", TOPIC_STATE_LABELS["not_started"]


def normalize_route_prefs(raw: dict[str, Any] | None) -> dict[str, Any]:
    src = raw if isinstance(raw, dict) else {}
    intensity = str(src.get("intensity") or "normal").lower()
    if intensity not in INTENSITY_CONFIG:
        intensity = "normal"
    enabled = bool(src.get("enabled", True))
    mode = str(src.get("mode") or ("personal" if enabled else "free")).lower()
    if mode not in ("personal", "free", "custom"):
        mode = "personal" if enabled else "free"
    skipped = [str(x) for x in (src.get("skipped_topics") or []) if x]
    deferred = [str(x) for x in (src.get("deferred_topics") or []) if x]
    pinned = [str(x) for x in (src.get("pinned_order") or []) if x]
    if "custom_topics" in src and isinstance(src.get("custom_topics"), list):
        custom_topics = [str(x) for x in src["custom_topics"] if x]
    else:
        custom_topics = [str(x) for x in pinned if x]
    custom_raw = src.get("custom_tasks") if isinstance(src.get("custom_tasks"), dict) else {}
    custom_tasks = {str(k): str(v) for k, v in custom_raw.items() if k and v}
    return {
        "enabled": enabled,
        "mode": mode,
        "onboarding_done": bool(src.get("onboarding_done", False)),
        "intensity": intensity,
        "skipped_topics": list(dict.fromkeys(skipped)),
        "deferred_topics": list(dict.fromkeys(deferred)),
        "pinned_order": list(dict.fromkeys(pinned)),
        "custom_topics": list(dict.fromkeys(custom_topics)),
        "custom_tasks": custom_tasks,
    }


def _count_open_mistakes(db: Session, user_id: int) -> int:
    rows = list(
        db.scalars(
            select(Attempt)
            .where(Attempt.user_id == user_id)
            .order_by(Attempt.created_at.asc())
        )
    )
    by_task: dict[int, dict[str, Any]] = {}
    for a in rows:
        st = by_task.setdefault(a.task_id, {"wrong_at": None, "correct_at": None})
        if a.correct:
            st["correct_at"] = a.created_at
        else:
            st["wrong_at"] = a.created_at
    open_cnt = 0
    for st in by_task.values():
        if st["wrong_at"] is not None:
            if st["correct_at"] is None or st["correct_at"] <= st["wrong_at"]:
                open_cnt += 1
    return open_cnt


def _collect_recent_mistake(db: Session, user_id: int) -> dict[str, Any] | None:
    since = utcnow() - timedelta(days=14)
    row = db.execute(
        select(Attempt, Task, Topic)
        .join(Task, Attempt.task_id == Task.id)
        .join(Topic, Task.topic_id == Topic.id)
        .where(
            Attempt.user_id == user_id,
            Attempt.correct.is_(False),
            Attempt.created_at >= since,
        )
        .order_by(desc(Attempt.created_at))
        .limit(1)
    ).first()
    if not row:
        return None
    attempt, task, topic = row
    days_ago = (utcnow().date() - attempt.created_at.date()).days
    return {
        "task_id": task.id,
        "topic_id": topic.id,
        "topic_title": topic.title,
        "kim_number": topic.kim_number,
        "subject": topic.subject,
        "is_yesterday": days_ago == 1,
        "days_ago": days_ago,
    }


def build_personal_route(
    db: Session,
    user: User,
    summary: dict[str, Any],
    spaced_list: list[dict[str, Any]],
) -> dict[str, Any]:
    prefs = normalize_route_prefs(user.route_prefs)
    intensity_key = prefs["intensity"]
    cfg = INTENSITY_CONFIG[intensity_key]

    diag = user.diag if isinstance(user.diag, dict) else None
    diag_weak_ids = [
        (w.get("topic_id") if isinstance(w, dict) else str(w))
        for w in (diag.get("weak_topics") or [])
        if w
    ] if diag else []
    diag_weak_set = set(diag_weak_ids)

    # Weak topics from latest finished mock exams
    recent_exams = list(
        db.scalars(
            select(MockExam)
            .where(MockExam.user_id == user.id, MockExam.finished_at.is_not(None))
            .order_by(desc(MockExam.finished_at))
            .limit(4)
        )
    )
    mock_weak_ids: list[str] = []
    for ex in recent_exams:
        for tid in (ex.weak_topic_ids or []):
            if tid and tid not in mock_weak_ids:
                mock_weak_ids.append(str(tid))
    mock_weak_set = set(mock_weak_ids)

    has_diag = bool(diag and diag.get("completed_at"))
    has_mock = bool(recent_exams)
    if has_diag and has_mock:
        source = "diagnostic+mock"
        source_label = "по результатам диагностики и пробника"
    elif has_diag:
        source = "diagnostic"
        source_label = "по результатам входной диагностики"
    elif has_mock:
        source = "mock_exam"
        source_label = "по результатам пробного экзамена"
    else:
        source = "baseline"
        source_label = "по кодификатору ФИПИ (стартовый маршрут)"

    due_review_ids = {r["topic_id"] for r in spaced_list if r.get("due_now")}
    recent_mistake = _collect_recent_mistake(db, user.id)

    exam_type = (user.exam_type or "ege").lower()
    user_subjects = set(user.subjects or ["math", "inf"])
    all_progress = list(summary.get("topics_progress") or [])
    prog_by_id = {tp["topic_id"]: tp for tp in all_progress}

    db_topics = list(db.scalars(select(Topic).order_by(Topic.subject, Topic.order_index)))
    topic_by_id = {t.id: t for t in db_topics}

    candidate_topics = [
        t for t in db_topics
        if (t.exam_type or "").lower() == exam_type and t.subject in user_subjects
    ]
    if not candidate_topics:
        candidate_topics = [t for t in db_topics if (t.exam_type or "").lower() == exam_type]
    if not candidate_topics:
        candidate_topics = db_topics

    skipped_set = set(prefs["skipped_topics"])
    deferred_set = set(prefs["deferred_topics"])
    route_mode = prefs["mode"]
    effective_enabled = bool(prefs["enabled"] and route_mode != "free")
    custom_list = list(prefs["custom_topics"]) if prefs["custom_topics"] else list(prefs["pinned_order"])
    pinned_index = {tid: idx for idx, tid in enumerate(custom_list)}

    def _sort_key(t: Topic) -> tuple[int, int, int, int, int, int, int, int]:
        tp = prog_by_id.get(t.id, {})
        pin_rank = pinned_index.get(t.id, 10_000)
        is_pinned = 0 if t.id in pinned_index else 1
        is_deferred = 1 if t.id in deferred_set else 0
        is_weak = 0 if (t.id in mock_weak_set or t.id in diag_weak_set) else 1
        is_due = 0 if t.id in due_review_ids else 1
        is_done = 1 if tp.get("test_passed") else 0
        return (is_deferred, is_pinned, pin_rank, is_weak, is_due, is_done, t.order_index, 0 if t.subject == "math" else 1)

    if route_mode == "custom":
        # Custom route contains ONLY user-selected topics (remaining topics stay open in general catalog)
        active_topics = [topic_by_id[tid] for tid in custom_list if tid in topic_by_id and tid not in skipped_set]
    else:
        active_topics = [t for t in candidate_topics if t.id not in skipped_set]
        active_topics.sort(key=_sort_key)

    skipped_list = [
        {
            "topic_id": tid,
            "title": topic_by_id[tid].title if tid in topic_by_id else tid,
            "kim_number": topic_by_id[tid].kim_number if tid in topic_by_id else "",
            "subject": topic_by_id[tid].subject if tid in topic_by_id else "math",
        }
        for tid in prefs["skipped_topics"]
        if tid in topic_by_id
    ]
    deferred_list = [
        {
            "topic_id": tid,
            "title": topic_by_id[tid].title if tid in topic_by_id else tid,
            "kim_number": topic_by_id[tid].kim_number if tid in topic_by_id else "",
            "subject": topic_by_id[tid].subject if tid in topic_by_id else "math",
        }
        for tid in prefs["deferred_topics"]
        if tid in topic_by_id
    ]

    sequence: list[dict[str, Any]] = []
    first_next_assigned = False
    for t in active_topics:
        tp = prog_by_id.get(t.id, {})
        lec_done = bool(tp.get("lecture_completed"))
        test_done = bool(tp.get("test_passed"))
        solved_cnt = int(tp.get("solved_tasks") or 0)
        best_pct = tp.get("best_test_score_pct")
        if t.id in deferred_set:
            reason = "Отложено на потом"
            why_rec = f"Вы отложили тему «{t.title}», чтобы вернуться к ней позднее. Она остаётся полностью доступной в любое время."
        elif t.id in mock_weak_set:
            reason = "Повторить после пробника"
            why_rec = f"Мы рекомендуем повторить «{t.title}», потому что в последнем пробнике возникли сложности с заданиями этой темы."
        elif t.id in diag_weak_set:
            reason = "Рекомендуем по диагностике"
            why_rec = f"Мы рекомендуем обратить внимание на «{t.title}», потому что в добровольной диагностике здесь были ошибки."
        elif best_pct is not None and best_pct < 70:
            reason = f"Рекомендуем повторить ({best_pct}%)"
            why_rec = f"Мы рекомендуем повторить «{t.title}», потому что в прошлой самопроверке результат составил {best_pct}% (ориентир уверенного владения — 70%)."
        elif t.id in due_review_ids:
            reason = "Интервальное повторение"
            why_rec = f"Мы рекомендуем освежить «{t.title}» сейчас — подошёл удобный интервал для повторения."
        elif lec_done and not test_done:
            reason = "По желанию: проверить знания"
            why_rec = f"Вы уже посмотрели материалы по теме «{t.title}» — при желании можно пройти самопроверку."
        elif route_mode == "custom" and t.id in pinned_index:
            reason = "В вашем собственном маршруте"
            why_rec = f"Тема «{t.title}» добавлена вами в собственную последовательность подготовки."
        else:
            reason = "Рекомендуемый следующий шаг"
            why_rec = f"Тема «{t.title}» хорошо подходит как следующий шаг по выбранному предмету — при желании её можно пропустить."

        is_rec = (not first_next_assigned and not test_done and t.id not in deferred_set)
        if test_done:
            st_label = "done"
        elif lec_done or solved_cnt > 0:
            st_label = "in_progress"
        elif is_rec:
            st_label = "next"
            first_next_assigned = True
        else:
            st_label = "upcoming"

        t_state_code, t_state_label = compute_neutral_topic_state(
            tp,
            is_recommended=is_rec,
            is_due=(t.id in due_review_ids),
        )

        sequence.append({
            "topic_id": t.id,
            "title": t.title,
            "subject": t.subject,
            "exam_type": t.exam_type,
            "kim_number": t.kim_number,
            "mascot": t.mascot,
            "reason": reason,
            "why_recommended": why_rec,
            "status": st_label,
            "topic_state": t_state_code,
            "topic_state_label": t_state_label,
            "lecture_completed": lec_done,
            "solved_count": solved_cnt,
            "test_passed": test_done,
            "deferred": t.id in deferred_set,
            "estimated_minutes": int(t.estimated_minutes or 20),
        })

    # Pick topics for today's timed steps
    def _pick_override(step_id: str, fallback: Topic | None) -> Topic | None:
        oid = prefs["custom_tasks"].get(step_id)
        if oid and oid in topic_by_id:
            return topic_by_id[oid]
        return fallback

    first_active = active_topics[0] if active_topics else (None if route_mode == "custom" else (candidate_topics[0] if candidate_topics else None))
    second_active = active_topics[1] if len(active_topics) > 1 else first_active
    due_topic = next((topic_by_id[r["topic_id"]] for r in spaced_list if r.get("due_now") and r["topic_id"] in topic_by_id and r["topic_id"] not in skipped_set), None)
    weak_topic = next((t for t in active_topics if t.id in mock_weak_set or t.id in diag_weak_set), first_active)
    check_topic = next((t for t in active_topics if prog_by_id.get(t.id, {}).get("lecture_completed") and not prog_by_id.get(t.id, {}).get("test_passed")), weak_topic or first_active)

    today_start = datetime.combine(utcnow().date(), datetime.min.time())
    sprint_done_today = (
        db.scalar(
            select(BonusLedger.id)
            .where(
                BonusLedger.user_id == user.id,
                BonusLedger.reason.in_(("weak_sprint", "weak_sprint_perfect")),
                BonusLedger.created_at >= today_start,
            )
            .limit(1)
        )
        is not None
    )

    def _make_lecture_step(step_id: str, t: Topic, category: str, minutes: int) -> dict[str, Any]:
        tp = prog_by_id.get(t.id, {})
        lec_done = bool(tp.get("lecture_completed"))
        is_due = t.id in due_review_ids
        if is_due or lec_done:
            return {
                "id": step_id,
                "kind": "review",
                "icon": "🔁",
                "category": category,
                "topic_id": t.id,
                "topic_title": t.title,
                "subject": t.subject,
                "kim_number": t.kim_number,
                "title": f"Повторить «{t.title}»",
                "subtitle": "Короткое освежение ключевых формул и ловушек по расписанию" if is_due else "Быстрый повтор опорных правил и примеров темы",
                "minutes": min(minutes, 6),
                "action": "lecture",
                "cta_label": "Повторить лекцию",
                "progress_label": "Пора освежить тему" if is_due else "Лекция уже пройдена ✓",
                "done": lec_done and not is_due,
            }
        return {
            "id": step_id,
            "kind": "lecture",
            "icon": "🎬",
            "category": category,
            "topic_id": t.id,
            "topic_title": t.title,
            "subject": t.subject,
            "kim_number": t.kim_number,
            "title": f"Изучить тему «{t.title}»",
            "subtitle": "Интерактивная лекция с ИИ-репетитором, доской и примерами",
            "minutes": minutes,
            "action": "lecture",
            "cta_label": "Начать лекцию",
            "progress_label": "+5 бонусов за прохождение",
            "done": False,
        }

    def _make_practice_step(step_id: str, t: Topic, n_tasks: int, minutes: int, category: str = "Практика · Задачи") -> dict[str, Any]:
        kim_lbl = f"№ {t.kim_number}" if t.kim_number else t.title
        t_word = _ru_plural(n_tasks, "задание", "задания", "заданий")
        cta_word = _ru_plural(n_tasks, "задачу", "задачи", "задач")
        prac_solved = int(prog_by_id.get(t.id, {}).get("solved_tasks") or 0)
        prac_done = prac_solved >= n_tasks
        return {
            "id": step_id,
            "kind": "practice",
            "icon": "✍️",
            "category": category,
            "topic_id": t.id,
            "topic_title": t.title,
            "practice_count": n_tasks,
            "subject": t.subject,
            "kim_number": t.kim_number,
            "title": f"Решить {n_tasks} {t_word} {kim_lbl} ({t.title})",
            "subtitle": "Целевая практика в банке задач с подсказками",
            "minutes": minutes,
            "action": "bank",
            "cta_label": "Потренироваться ещё" if prac_done else f"Решить {n_tasks} {cta_word}",
            "progress_label": f"Выполнено: {min(prac_solved, n_tasks)} из {n_tasks} задач",
            "done": prac_done,
        }

    def _make_check_step(step_id: str, t: Topic, minutes: int = 5) -> dict[str, Any]:
        tp = prog_by_id.get(t.id, {})
        chk_passed = bool(tp.get("test_passed"))
        best_pct = tp.get("best_test_score_pct")
        return {
            "id": step_id,
            "kind": "check",
            "icon": "✅",
            "category": "Проверка знаний",
            "topic_id": t.id,
            "topic_title": t.title,
            "subject": t.subject,
            "kim_number": t.kim_number,
            "title": f"Пройти проверку знаний: «{t.title}»",
            "subtitle": "Контрольная закрепления темы • +10 бонусов за первый зачёт",
            "minutes": minutes,
            "action": "test",
            "cta_label": "Пройти ещё раз" if chk_passed else "Начать проверку",
            "progress_label": f"Зачёт сдан ({best_pct}%) ✓" if chk_passed else "9 задач · порог 70% · +10 бонусов",
            "done": chk_passed,
        }

    math_topics = [t for t in active_topics if t.subject == "math"]
    inf_topics = [t for t in active_topics if t.subject == "inf"]
    two_subj = ("math" in user_subjects and "inf" in user_subjects and bool(math_topics) and bool(inf_topics))

    today_steps: list[dict[str, Any]] = []
    if effective_enabled and first_active:
        if two_subj:
            if first_active.subject == "math":
                s1_list, s2_list = math_topics, inf_topics
            else:
                s1_list, s2_list = inf_topics, math_topics
            s1_due = next((t for t in s1_list if t.id in due_review_ids), None)
            s1_weak = next((t for t in s1_list if t.id in mock_weak_set or t.id in diag_weak_set), s1_list[0])
            s1_main = s1_due or s1_list[0]
            s2_due = next((t for t in s2_list if t.id in due_review_ids), None)
            s2_weak = next((t for t in s2_list if t.id in mock_weak_set or t.id in diag_weak_set), s2_list[0])
            s2_main = s2_due or s2_list[0]

            s1_lbl = "Математика" if s1_main.subject == "math" else "Информатика"
            s2_lbl = "Математика" if s2_main.subject == "math" else "Информатика"

            t1_lec = _pick_override("step_review", s1_main)
            if t1_lec:
                today_steps.append(_make_lecture_step("step_review", t1_lec, f"Теория · {s1_lbl}", 5 if intensity_key == "light" else 8))

            t1_prac = _pick_override("step_practice", s1_weak)
            if t1_prac:
                p_cnt = cfg["practice_count"]
                today_steps.append(_make_practice_step("step_practice", t1_prac, p_cnt, 6 if intensity_key == "light" else 8, f"Практика · {s1_lbl}"))

            if intensity_key == "light":
                t2 = _pick_override("step_second_subj", s2_main)
                if t2:
                    t2_prog = prog_by_id.get(t2.id, {})
                    if t2_prog.get("lecture_completed"):
                        today_steps.append(_make_practice_step("step_second_subj", t2, cfg["practice_count"], 6, f"Практика · {s2_lbl}"))
                    else:
                        today_steps.append(_make_lecture_step("step_second_subj", t2, f"Теория · {s2_lbl}", 6))
            elif intensity_key == "normal":
                t2_lec = _pick_override("step_mistake", s2_main)
                if t2_lec:
                    today_steps.append(_make_lecture_step("step_mistake", t2_lec, f"Теория · {s2_lbl}", 8))
                t2_chk_override = prefs["custom_tasks"].get("step_check")
                if t2_chk_override and t2_chk_override in topic_by_id:
                    today_steps.append(_make_check_step("step_check", topic_by_id[t2_chk_override], 6))
                elif recent_mistake and recent_mistake["subject"] == s2_main.subject:
                    when_lbl = "вчерашнюю" if recent_mistake["is_yesterday"] else "недавнюю"
                    today_steps.append({
                        "id": "step_check",
                        "kind": "mistake",
                        "icon": "🛠️",
                        "category": f"Ошибки · {s2_lbl}",
                        "topic_id": recent_mistake["topic_id"],
                        "topic_title": recent_mistake["topic_title"],
                        "subject": recent_mistake["subject"],
                        "kim_number": recent_mistake["kim_number"],
                        "title": f"Разобрать {when_lbl} ошибку: «{recent_mistake['topic_title']}»",
                        "subtitle": f"КИМ № {recent_mistake['kim_number']} • спринт закрытия ошибок",
                        "minutes": 5,
                        "action": "sprint",
                        "cta_label": "Разобрать ошибки",
                        "progress_label": "Точечная проработка ошибок",
                        "done": sprint_done_today,
                    })
                else:
                    t2_prog = prog_by_id.get(s2_main.id, {})
                    if t2_prog.get("lecture_completed") and int(t2_prog.get("solved_tasks") or 0) >= cfg["practice_count"]:
                        today_steps.append(_make_check_step("step_check", s2_main, 6))
                    else:
                        today_steps.append(_make_practice_step("step_check", s2_weak, cfg["practice_count"], 8, f"Практика · {s2_lbl}"))
            else:  # intense (5 steps covering both subjects)
                t2_lec = _pick_override("step_next_lecture", s2_main)
                if t2_lec:
                    today_steps.append(_make_lecture_step("step_next_lecture", t2_lec, f"Теория · {s2_lbl}", 10))
                t2_prac = _pick_override("step_second_practice", s2_weak)
                if t2_prac:
                    today_steps.append(_make_practice_step("step_second_practice", t2_prac, cfg["practice_count"], 10, f"Практика · {s2_lbl}"))
                t_chk = _pick_override("step_check", check_topic or first_active)
                if t_chk:
                    today_steps.append(_make_check_step("step_check", t_chk, 5))
        else:
            t_rev = _pick_override("step_review", due_topic or first_active)
            if t_rev:
                today_steps.append(_make_lecture_step("step_review", t_rev, "Теория · Лекция", 5 if intensity_key == "light" else 10))

            t_prac = _pick_override("step_practice", weak_topic or first_active)
            if t_prac:
                today_steps.append(_make_practice_step("step_practice", t_prac, cfg["practice_count"], cfg["practice_min"]))

            if intensity_key in ("normal", "intense"):
                mistake_override = prefs["custom_tasks"].get("step_mistake")
                if mistake_override and mistake_override in topic_by_id:
                    tm = topic_by_id[mistake_override]
                    today_steps.append({
                        "id": "step_mistake",
                        "kind": "mistake",
                        "icon": "🛠️",
                        "category": "Разбор ошибок",
                        "topic_id": tm.id,
                        "topic_title": tm.title,
                        "subject": tm.subject,
                        "kim_number": tm.kim_number,
                        "title": f"Разобрать ошибки по теме «{tm.title}»",
                        "subtitle": "Заменено вручную • точечная тренировка",
                        "minutes": 5,
                        "action": "bank",
                        "cta_label": "Разобрать ошибки",
                        "progress_label": "Точечная проработка ошибок",
                        "done": sprint_done_today,
                    })
                elif recent_mistake:
                    when_lbl = "вчерашнюю" if recent_mistake["is_yesterday"] else "недавнюю"
                    today_steps.append({
                        "id": "step_mistake",
                        "kind": "mistake",
                        "icon": "🛠️",
                        "category": "Разбор ошибок",
                        "topic_id": recent_mistake["topic_id"],
                        "topic_title": recent_mistake["topic_title"],
                        "subject": recent_mistake["subject"],
                        "kim_number": recent_mistake["kim_number"],
                        "title": f"Разобрать {when_lbl} ошибку: «{recent_mistake['topic_title']}»",
                        "subtitle": f"КИМ № {recent_mistake['kim_number']} • спринт закрытия ошибок",
                        "minutes": 5,
                        "action": "sprint",
                        "cta_label": "Разобрать ошибки",
                        "progress_label": "Точечная проработка ошибок",
                        "done": sprint_done_today,
                    })
                else:
                    today_steps.append({
                        "id": "step_mistake",
                        "kind": "mistake",
                        "icon": "⚡",
                        "category": "Разминка · Спринт",
                        "topic_id": (weak_topic or first_active).id,
                        "topic_title": "5 быстрых задач на внимательность",
                        "subject": (weak_topic or first_active).subject,
                        "kim_number": (weak_topic or first_active).kim_number,
                        "title": "Мини-разминка по слабым местам (Спринт)",
                        "subtitle": "5 коротких задач для проверки внимательности",
                        "minutes": 5,
                        "action": "sprint",
                        "cta_label": "Запустить спринт",
                        "progress_label": "5 задач · +8 бонусов за 5/5 (раз в день)",
                        "done": sprint_done_today,
                    })

            t_chk = _pick_override("step_check", check_topic or first_active)
            if t_chk:
                today_steps.append(_make_check_step("step_check", t_chk, 5))

            if intensity_key == "intense":
                t_next = _pick_override("step_next_lecture", second_active)
                if t_next:
                    today_steps.append(_make_lecture_step("step_next_lecture", t_next, "Новая тема · Интенсив", 15))

    why_by_topic = {s["topic_id"]: s["why_recommended"] for s in sequence}
    first_current_assigned = False
    for idx_s, s_item in enumerate(today_steps):
        s_item["step_num"] = idx_s + 1
        s_item["why_recommended"] = why_by_topic.get(
            s_item.get("topic_id", ""),
            "Рекомендуется на основе выбранного предмета и вашего темпа — можно пропустить или заменить.",
        )
        if not s_item.get("done") and not first_current_assigned:
            s_item["is_current"] = True
            first_current_assigned = True
        else:
            s_item["is_current"] = False

    days_left = max(0, (user.exam_date - date.today()).days) if user.exam_date else None
    target_score = user.target_score or (5 if exam_type == "oge" else 80)

    if exam_type == "oge":
        goal_phrase = f"Твоя цель — оценка {target_score}." if target_score <= 5 else f"Твоя цель — {target_score} {_ru_plural(target_score, 'балл', 'балла', 'баллов')}."
    else:
        goal_phrase = f"Твоя цель — {target_score} {_ru_plural(target_score, 'балл', 'балла', 'баллов')}."

    if days_left is not None:
        d_word = _ru_plural(days_left, "день", "дня", "дней")
        left_verb = "остался" if (days_left % 10 == 1 and days_left % 100 != 11) else "осталось"
        days_phrase = f"До экзамена {left_verb} {days_left} {d_word}."
    else:
        days_phrase = "Укажи дату экзамена в настройках плана, чтобы точно считать дни."

    mascot_intro = (
        f"{goal_phrase} {days_phrase} Рекомендации на сегодня (можно пропустить или выбрать любую тему):"
        if effective_enabled and route_mode == "personal"
        else f"{goal_phrase} {days_phrase} Вы в режиме собственного маршрута — порядок тем определяете вы:"
        if route_mode == "custom" and effective_enabled
        else f"{goal_phrase} {days_phrase} Режим свободной подготовки: выбирайте любые доступные темы и задания."
    )

    alternatives = [
        {
            "topic_id": t.id,
            "title": t.title,
            "subject": t.subject,
            "exam_type": t.exam_type,
            "kim_number": t.kim_number,
        }
        for t in (db_topics if route_mode == "custom" else candidate_topics)
    ]

    return {
        "enabled": prefs["enabled"],
        "mode": route_mode,
        "onboarding_done": prefs["onboarding_done"],
        "open_mistakes_count": _count_open_mistakes(db, user.id),
        "intensity": intensity_key,
        "intensity_label": cfg["label"],
        "daily_minutes_target": cfg["target_min"],
        "total_minutes": sum(s["minutes"] for s in today_steps) if effective_enabled else 0,
        "target_score": target_score,
        "exam_type": exam_type,
        "subjects": sorted(list(user_subjects)),
        "exam_date": user.exam_date.isoformat() if user.exam_date else None,
        "days_left": days_left,
        "source": source,
        "source_label": source_label,
        "mascot_intro": mascot_intro,
        "today_steps": today_steps,
        "sequence": sequence if route_mode == "custom" else sequence[:12],
        "skipped_topics": skipped_list,
        "deferred_topics": deferred_list,
        "custom_topics": custom_list,
        "available_alternatives": alternatives,
    }


def generate_transition_advice(
    db: Session,
    user: User,
    current_topic: Topic,
    next_topic: Topic | None,
) -> dict[str, Any]:
    prog = _compute_topic_progress(db, user.id, current_topic)
    mascot = "bayt" if current_topic.subject == "inf" else "pifagor"
    subj_key = "inf" if current_topic.subject == "inf" else "math"
    mascot_name = MASCOT_META.get(subj_key, {}).get("name", "Кот Пифагор" if mascot == "pifagor" else "Бобёр Байт")

    next_label = f"«{next_topic.title}» (№ {next_topic.kim_number})" if next_topic else "следующему заданию"
    if not prog["test_passed"]:
        fallback_advice = (
            f"Ты уже проделал отличную работу с темой «{current_topic.title}» — лекция и практика дали тебе прочную базу. "
            f"Но если прямо сейчас без паузы прыгнуть к теме {next_label}, свежие правила могут перемешаться в памяти, "
            f"и через пару дней часть деталей сотрётся. "
            f"Я советую сначала закрепить результат короткой контрольной (это займёт около 10 минут) "
            f"или дать мозгу отдохнуть 10–15 минут — так знания улягутся намного надёжнее."
        )
    else:
        fallback_advice = (
            f"Ты уверенно закрыл тему «{current_topic.title}» и прошёл проверку — этим правда можно гордиться! "
            f"Тем не менее резкий переход подряд к {next_label} снижает концентрацию и продуктивность: "
            f"оперативная память ещё перерабатывает свежие шаблоны решений. "
            f"Короткая перезагрузка на 10–15 минут (вода, разминка, взгляд в окно) поможет усвоить материал "
            f"и зайти в новую тему со свежей головой."
        )

    advice_md = fallback_advice
    provider = "coach-local"

    if settings.LLM_API_KEY:
        try:
            prompt = anonymize_text(
                f"Ученик только что изучил тему «{current_topic.title}» (решено задач: {prog.get('solved_tasks', 0)}, "
                f"лекция пройдена: {prog['lecture_completed']}, контрольная сдана: {prog['test_passed']}) "
                f"и хочет сразу перейти к {next_label}. "
                "Напиши тепло и по-человечески в 3 коротких предложениях, почему резкий переход без закрепления "
                "или паузы может снизить усвоение знаний и продуктивность, и мягко предложи оптимальный следующий шаг. "
                "Без шпаргалок, без эмодзи-спама."
            )
            res = ask_mascot(
                subject=subj_key,
                message=prompt,
                topic_id=current_topic.id,
                lite_mode=True,
            )
            txt = (res.get("reply") or "").strip()
            if len(txt) >= 40:
                advice_md = txt
                provider = str(res.get("provider") or "llm")
        except Exception as exc:  # pragma: no cover - defensive fallback
            logger.warning("transition advice LLM fallback: %s", exc)

    return {
        "mascot": mascot,
        "mascot_name": mascot_name,
        "headline": "Ты уверен, что хочешь перейти к другой теме сейчас?",
        "subheadline": "Вы можете менять порядок тем в любой момент — это лишь дружеская рекомендация",
        "advice_md": advice_md,
        "science_bullets": [
            "Мозгу нужно 10–15 минут, чтобы перевести новые формулы и приёмы из кратковременной памяти в долговременную.",
            "Смешивание двух тем подряд создаёт интерференцию — на экзамене шаги решений начинают путаться.",
            "Короткое закрепление или перерыв сейчас дают до +35% к сохранению материала через неделю.",
        ],
        "current_topic": {
            "id": current_topic.id,
            "title": current_topic.title,
            "kim_number": current_topic.kim_number,
            "subject": current_topic.subject,
            "lecture_completed": bool(prog["lecture_completed"]),
            "solved_count": int(prog.get("solved_tasks", 0)),
            "test_passed": bool(prog["test_passed"]),
        },
        "next_topic": (
            {
                "id": next_topic.id,
                "title": next_topic.title,
                "kim_number": next_topic.kim_number,
                "subject": next_topic.subject,
            }
            if next_topic
            else None
        ),
        "recommended_action": "test" if not prog["test_passed"] else "break",
        "provider": provider,
    }


def build_progress_insights(
    db: Session,
    user: User,
    summary: dict[str, Any],
) -> dict[str, Any]:
    """Build 4-week dynamics, KIM heatmap, and '+N points' booster simulator."""
    now = utcnow()
    today_date = now.date()
    exam_type = (user.exam_type or "ege").lower()
    user_subjects = set(user.subjects or ["math", "inf"])
    pred = summary.get("predicted_scores") or {}
    cur_math = int(pred.get("math") or 0)
    cur_inf = int(pred.get("inf") or 0)
    current_score = max(cur_math, cur_inf) if user_subjects else max(cur_math, cur_inf)
    target_score = int(user.target_score or (5 if exam_type == "oge" else 80))

    # 4 weekly dynamics buckets (oldest -> newest)
    since_28 = now - timedelta(days=28)
    attempts_28 = list(
        db.scalars(
            select(Attempt).where(Attempt.user_id == user.id, Attempt.created_at >= since_28)
        )
    )
    tests_28 = list(
        db.scalars(
            select(TestSubmission).where(TestSubmission.user_id == user.id, TestSubmission.created_at >= since_28)
        )
    )
    labels = ["Нед −3", "Нед −2", "Прошлая", "Эта неделя"]
    weekly_dynamics: list[dict[str, Any]] = []
    for idx in range(4):
        w_start = today_date - timedelta(days=(3 - idx) * 7 + 6)
        w_end = today_date - timedelta(days=(3 - idx) * 7)
        w_att = [a for a in attempts_28 if w_start <= a.created_at.date() <= w_end]
        w_tst = [t for t in tests_28 if w_start <= t.created_at.date() <= w_end]
        w_correct = sum(1 for a in w_att if a.correct)
        w_acc = round(w_correct / len(w_att) * 100) if w_att else 0
        w_passed = sum(1 for t in w_tst if t.passed)
        # Approximate historical score progression
        est_math = min(100, max(0, round(cur_math * (0.62 + idx * 0.12) if (idx < 3 and (cur_math > 0)) else cur_math)))
        est_inf = min(100, max(0, round(cur_inf * (0.62 + idx * 0.12) if (idx < 3 and (cur_inf > 0)) else cur_inf)))
        weekly_dynamics.append({
            "label": labels[idx],
            "attempts": len(w_att),
            "correct": w_correct,
            "accuracy_pct": w_acc,
            "tests_passed": w_passed,
            "score_math": est_math,
            "score_inf": est_inf,
        })

    # KIM heatmap across topics of student's exam_type
    diag = user.diag if isinstance(user.diag, dict) else None
    diag_weak = {
        (w.get("topic_id") if isinstance(w, dict) else str(w))
        for w in (diag.get("weak_topics") or [])
        if w
    } if diag else set()

    topics_progress = list(summary.get("topics_progress") or [])
    filtered_tp = [tp for tp in topics_progress if (tp.get("exam_type") or "").lower() == exam_type]
    if not filtered_tp:
        filtered_tp = topics_progress

    kim_heatmap: list[dict[str, Any]] = []
    boosters_pool: list[dict[str, Any]] = []
    for tp in filtered_tp:
        pct = int(tp.get("progress_pct") or 0)
        acc = int(tp.get("accuracy_pct") or 0)
        passed = bool(tp.get("test_passed"))
        if passed or pct >= 75:
            status_color = "green"
        elif pct >= 30 or int(tp.get("attempts_total") or 0) > 0:
            status_color = "yellow"
        else:
            status_color = "red"
        gain = 0 if passed else (7 if tp.get("topic_id") in diag_weak else (5 if status_color == "red" else 4))
        item = {
            "topic_id": tp["topic_id"],
            "subject": tp["subject"],
            "kim_number": tp.get("kim_number") or "—",
            "title": tp["title"],
            "progress_pct": pct,
            "accuracy_pct": acc,
            "test_passed": passed,
            "status": status_color,
            "potential_gain": gain,
        }
        kim_heatmap.append(item)
        if not passed and tp["subject"] in user_subjects:
            boosters_pool.append(item)

    boosters_pool.sort(key=lambda x: (-x["potential_gain"], x["progress_pct"], x["subject"]))
    top_boosters = boosters_pool[:3]
    total_gain = sum(b["potential_gain"] for b in top_boosters)
    projected_score = min(100, current_score + total_gain)

    if top_boosters:
        nums = ", ".join(f"№ {b['kim_number']}" for b in top_boosters)
        pts_word = _ru_plural(projected_score, "балл", "балла", "баллов")
        summary_text = (
            f"Закрой {nums} → прогноз вырастет с {current_score} до {projected_score} {pts_word}"
            + (f" (цель — {target_score})." if exam_type == "ege" else ".")
        )
    else:
        summary_text = "Все основные номера текущего трека закрыты — держи темп пробниками!"

    attempts_by_subject: dict[str, int] = {"math": 0, "inf": 0}
    for tp in topics_progress:
        s = tp.get("subject")
        if s in attempts_by_subject:
            attempts_by_subject[s] += int(tp.get("attempts_total") or 0)

    target_subjects = [s for s in ("math", "inf") if s in user_subjects] or ["math", "inf"]
    by_subject: dict[str, dict[str, Any]] = {}
    for subj in target_subjects:
        subj_label = "Математика" if subj == "math" else "Информатика"
        subj_cur = cur_math if subj == "math" else cur_inf
        subj_att = attempts_by_subject[subj]
        subj_pool = [b for b in boosters_pool if b["subject"] == subj]
        subj_pool.sort(key=lambda x: (-x["potential_gain"], x["progress_pct"]))
        subj_top = subj_pool[:3]
        subj_gain = min(max(0, 100 - subj_cur), sum(b["potential_gain"] for b in subj_top))
        subj_proj = min(100, subj_cur + subj_gain)
        if subj_top:
            s_nums = ", ".join(f"№ {b['kim_number']}" for b in subj_top)
            s_pts_word = _ru_plural(subj_proj, "балл", "балла", "баллов")
            s_summary = (
                f"{subj_label}: закрой {s_nums} → прогноз {subj_cur} → {subj_proj} {s_pts_word}"
                + (f" (цель — {target_score})." if exam_type == "ege" else ".")
            )
        else:
            s_summary = f"{subj_label}: все основные номера трека закрыты — держи темп пробниками!"
        by_subject[subj] = {
            "subject": subj,
            "subject_label": subj_label,
            "current_score": subj_cur,
            "projected_score": subj_proj,
            "target_score": target_score,
            "total_gain": subj_gain,
            "attempts_count": subj_att,
            "low_confidence": subj_att < 5,
            "top_boosters": subj_top,
            "summary_text": s_summary,
        }

    return {
        "exam_type": exam_type,
        "current_score": current_score,
        "projected_score": projected_score,
        "target_score": target_score,
        "total_gain": total_gain,
        "summary_text": summary_text,
        "top_boosters": top_boosters,
        "by_subject": by_subject,
        "weekly_dynamics": weekly_dynamics,
        "kim_heatmap": kim_heatmap,
    }


def compute_weekly_challenges(db: Session, user: User) -> dict[str, Any]:
    """Compute 3 renewable weekly retention challenges and claim status."""
    now = utcnow()
    iso_year, iso_week, iso_weekday = now.isocalendar()
    week_key = f"{iso_year}-W{iso_week:02d}"
    week_start = (now - timedelta(days=iso_weekday - 1)).replace(hour=0, minute=0, second=0, microsecond=0)

    # Attempts this week and historical wrong attempts for 'closed mistakes'
    attempts_week = list(
        db.scalars(
            select(Attempt).where(Attempt.user_id == user.id, Attempt.created_at >= week_start)
        )
    )
    active_days = {a.created_at.date() for a in attempts_week}
    streak_progress = min(5, max(len(active_days), int(user.streak_days or 0)))

    no_hint_ids = {a.task_id for a in attempts_week if a.correct and int(a.used_hints or 0) == 0}
    no_hint_progress = min(15, len(no_hint_ids))

    all_attempts = list(
        db.scalars(
            select(Attempt)
            .where(Attempt.user_id == user.id)
            .order_by(Attempt.created_at.asc())
        )
    )
    by_task: dict[int, dict[str, Any]] = {}
    for a in all_attempts:
        st = by_task.setdefault(a.task_id, {"wrong_at": None, "correct_at": None})
        if a.correct:
            st["correct_at"] = a.created_at
        else:
            st["wrong_at"] = a.created_at
    closed_this_week = sum(
        1
        for st in by_task.values()
        if st["wrong_at"] is not None
        and st["correct_at"] is not None
        and st["correct_at"] > st["wrong_at"]
        and st["correct_at"] >= week_start
    )
    mistakes_progress = min(5, closed_this_week)

    claimed_reasons = set(
        db.scalars(
            select(BonusLedger.reason).where(
                BonusLedger.user_id == user.id,
                BonusLedger.reason.like(f"challenge:{week_key}:%"),
            )
        )
    )

    defs = [
        {
            "code": "wk_streak_5",
            "icon": "🔥",
            "title": "Ритм недели: 5 дней подряд",
            "description": "Занимайся минимум 5 дней на этой неделе",
            "current": streak_progress,
            "target": 5,
            "reward": 10,
        },
        {
            "code": "wk_no_hint_15",
            "icon": "🧠",
            "title": "Своей головой: 15 задач без подсказок",
            "description": "Реши 15 уникальных задач верно без открытия подсказок",
            "current": no_hint_progress,
            "target": 15,
            "reward": 15,
        },
        {
            "code": "wk_close_mistakes_5",
            "icon": "🛠️",
            "title": "Работа над ошибками: 5 закрытых",
            "description": "Исправь 5 ранее неверно решённых задач",
            "current": mistakes_progress,
            "target": 5,
            "reward": 12,
        },
    ]

    items = []
    for d in defs:
        completed = d["current"] >= d["target"]
        claimed = f"challenge:{week_key}:{d['code']}" in claimed_reasons
        items.append({
            **d,
            "pct": min(100, round(d["current"] / max(1, d["target"]) * 100)),
            "completed": completed,
            "claimed": claimed,
            "claimable": completed and not claimed,
        })

    return {
        "week_key": week_key,
        "items": items,
    }
