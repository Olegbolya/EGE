from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models import (
    Attempt,
    LectureCompletion,
    MockExam,
    ParentConsentRequest,
    ParentLink,
    TestSubmission,
    Topic,
    User,
    utcnow,
)

PARENT_CONSENT_STATES: tuple[str, ...] = (
    "not_required",
    "pending",
    "verified",
    "rejected",
    "revoked",
    "expired",
)


def can_notify_parent_stats(child: User) -> bool:
    """Single guard determining whether progress/stat notifications may be sent to linked parents."""
    return bool(getattr(child, "parent_stats_enabled", True))


def is_parent_consent_valid(
    db: Session,
    user: User,
    *,
    commercial_mode: bool | None = None,
) -> bool:
    """Return True iff legal-representative consent is not required or properly verified.

    Demo/test delivery confirmations (``is_demo_verification=True``) are NEVER treated
    as valid when ``commercial_mode=True`` (or ``PUBLICATION_MODE == "commercial"``).
    """
    from app.config import settings

    is_comm = (
        bool(commercial_mode)
        if commercial_mode is not None
        else (getattr(settings, "PUBLICATION_MODE", "development") == "commercial")
    )
    status = getattr(user, "parent_consent_status", "not_required") or "not_required"
    if status == "not_required":
        # This checks representative approval, not eligibility for free use.
        return getattr(user, "age_category", None) == "adult_18_plus"
    if status != "verified" or getattr(user, "parent_confirmed_at", None) is None:
        return False

    latest_verified = db.scalar(
        select(ParentConsentRequest)
        .where(
            ParentConsentRequest.student_id == user.id,
            ParentConsentRequest.status == "verified",
        )
        .order_by(desc(ParentConsentRequest.verified_at), desc(ParentConsentRequest.id))
        .limit(1)
    )
    if latest_verified is None:
        # Legacy verified flag without traceable confirmation record cannot pass commercial mode
        return not is_comm
    if is_comm:
        if bool(latest_verified.is_demo_verification):
            return False
        if (getattr(latest_verified, "delivery_status", "demo_link") or "demo_link") != "sent":
            return False
        if getattr(latest_verified, "email_verified_at", None) is None:
            return False
        if getattr(latest_verified, "parent_action_at", None) is None:
            return False
        if getattr(latest_verified, "authority_checked_at", None) is None:
            return False
        if latest_verified.student_id != user.id:
            return False
        user_ver = getattr(user, "parent_consent_version", None)
        if user_ver and latest_verified.consent_version != user_ver:
            return False
    return True


def build_parent_child_view(
    db: Session,
    child: User,
    link: ParentLink,
    *,
    include_full_analytics: bool = True,
) -> dict[str, Any]:
    """Unified privacy-safe projection of a child's data for ALL parent endpoints.

    Guarantees:
    - Respects ``child.parent_stats_enabled`` on initial link, re-link, cabinet,
      weekly reports, analytics, and milestones.
    - NEVER exposes AI chat history (``TutorMessage``) under any setting.
    """
    from app.helpers import _build_student_summary, _get_active_subscription, _serialize_subscription
    from app.route_engine import _ru_plural

    stats_enabled = can_notify_parent_stats(child)
    hidden_notice = None if stats_enabled else "Ученик ограничил показ подробной статистики."
    base: dict[str, Any] = {
        "id": child.id,
        "name": child.name,
        "grade": child.grade,
        "exam_type": child.exam_type,
        "subjects": child.subjects or ["math", "inf"],
        "target_score": child.target_score,
        "access_basis": "По коду-приглашению ученика",
        "linked_at": link.created_at.isoformat() if link.created_at else None,
        "parent_consent_status": getattr(child, "parent_consent_status", "not_required") or "not_required",
        "parent_consent_version": getattr(child, "parent_consent_version", None),
        "stats_enabled": stats_enabled,
        "stats_hidden_notice": hidden_notice,
    }

    if not stats_enabled:
        empty_view: dict[str, Any] = {
            **base,
            "stats": {
                "solved_total": 0,
                "accuracy_pct": 0,
                "tests_passed": 0,
                "streak_days": 0,
                "predicted_scores": {"math": 0, "inf": 0},
            },
            "weak_topics": [],
        }
        if include_full_analytics:
            sub = _get_active_subscription(db, child.id)
            empty_view.update({
                "email": None if child.password_hash == "!social" else child.email,
                "topics_progress": [],
                "subscription": _serialize_subscription(sub),
                "mock_exams": [],
                "weekly_dynamics": [],
                "activity_heatmap": [],
                "pace_status": None,
                "recent_milestones": [],
                "weekly_report": {
                    "attempts": 0,
                    "correct": 0,
                    "accuracy_pct": 0,
                    "tests_taken": 0,
                    "summary_text": hidden_notice,
                },
            })
        return empty_view

    summary = _build_student_summary(db, child)
    view: dict[str, Any] = {
        **base,
        "stats": {
            "solved_total": summary["solved_total"],
            "accuracy_pct": summary["accuracy_pct"],
            "tests_passed": summary["tests_passed"],
            "streak_days": summary["streak_days"],
            "predicted_scores": summary["predicted_scores"],
        },
        "weak_topics": summary["weak_topics"],
    }
    if not include_full_analytics:
        return view

    now = utcnow()
    week_ago = now - timedelta(days=7)
    four_weeks_ago = now - timedelta(days=28)
    all_topics = {t.id: t for t in db.scalars(select(Topic))}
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
    weekly_dynamics = [
        {
            "label": b["label"],
            "attempts": b["attempts"],
            "correct": b["correct"],
            "accuracy_pct": b["accuracy_pct"],
            "tests_passed": b["tests_passed"],
            "score_math": scored_fwd[idx_b][0],
            "score_inf": scored_fwd[idx_b][1],
        }
        for idx_b, b in enumerate(raw_buckets)
    ]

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
                "title": f"Самопроверка по теме «{t_obj.title if t_obj else ts.topic_id}» ({ts.score_pct}%)",
                "date": ts.created_at.isoformat(),
            })
    milestones.sort(key=lambda x: x["date"] or "", reverse=True)

    view.update({
        "email": None if child.password_hash == "!social" else child.email,
        "topics_progress": summary["topics_progress"],
        "subscription": _serialize_subscription(sub),
        "mock_exams": mock_exams_list,
        "weekly_dynamics": weekly_dynamics,
        "activity_heatmap": activity_heatmap,
        "pace_status": pace_status,
        "recent_milestones": milestones[:5],
        "weekly_report": {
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
        },
    })
    return view
