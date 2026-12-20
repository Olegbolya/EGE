from __future__ import annotations

import logging
import secrets
from datetime import date, timedelta
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.generators import generate_batch_for_topic
from app.models import (
    Achievement,
    Attempt,
    BonusLedger,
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
from app.schemas import REVIEW_INTERVALS, TARIFF_MAP
from app.security import generate_code

logger = logging.getLogger(__name__)


def _unique_code(db: Session, model_col, prefix: str) -> str:
    for _ in range(20):
        candidate = generate_code(prefix=prefix, length=6)
        exists = db.scalar(select(model_col).where(model_col == candidate))
        if not exists:
            return candidate
    return f"{prefix}-{secrets.token_hex(4).upper()}"


def _new_ticket_number() -> str:
    return f"BS-{secrets.randbelow(900000) + 100000}"


def _serialize_user(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "grade": user.grade,
        "exam_type": user.exam_type,
        "subjects": user.subjects or ["math", "inf"],
        "target_score": user.target_score,
        "exam_date": user.exam_date.isoformat() if user.exam_date else None,
        "consent_pdn": user.consent_pdn,
        "consent_parent": user.consent_parent,
        "referral_code": user.referral_code,
        "invite_code": user.invite_code,
        "bonus_points": user.bonus_points,
        "streak_days": user.streak_days,
        "diag": user.diag,
        "route_prefs": user.route_prefs or {},
        "created_at": user.created_at.isoformat(),
    }


def _get_active_subscription(db: Session, user_id: int) -> Subscription | None:
    now = utcnow()
    return db.scalar(
        select(Subscription)
        .where(
            Subscription.user_id == user_id,
            Subscription.status == "active",
            Subscription.expires_at > now,
        )
        .order_by(desc(Subscription.expires_at))
    )


def _serialize_subscription(sub: Subscription | None) -> dict[str, Any] | None:
    if not sub:
        return None
    return {
        "id": sub.id,
        "tariff_code": sub.tariff_code,
        "subjects": sub.subjects,
        "status": sub.status,
        "starts_at": sub.starts_at.isoformat(),
        "expires_at": sub.expires_at.isoformat(),
        "auto_renew": sub.auto_renew,
        "messages_limit": sub.messages_limit,
        "messages_used": sub.messages_used,
        "part2_limit": sub.part2_limit,
        "part2_used": sub.part2_used,
        "voice_minutes_limit": sub.voice_minutes_limit,
        "voice_minutes_used": sub.voice_minutes_used,
    }


def _get_quota(db: Session, user: User) -> dict[str, int]:
    sub = _get_active_subscription(db, user.id)
    if sub:
        return {
            "messages_used": sub.messages_used,
            "messages_limit": sub.messages_limit,
            "part2_used": sub.part2_used,
            "part2_limit": sub.part2_limit,
            "voice_minutes_used": sub.voice_minutes_used,
            "voice_minutes_limit": sub.voice_minutes_limit,
        }
    # Free trial quota: 15 tutor messages
    used_msgs = db.scalar(
        select(func.count(TutorMessage.id)).where(
            TutorMessage.user_id == user.id,
            TutorMessage.role == "user",
        )
    ) or 0
    return {
        "messages_used": used_msgs,
        "messages_limit": 15,
        "part2_used": 0,
        "part2_limit": 0,
        "voice_minutes_used": 0,
        "voice_minutes_limit": 0,
    }


def _serialize_order(order: Order) -> dict[str, Any]:
    return {
        "id": order.id,
        "order_number": order.order_number,
        "buyer_id": order.buyer_id,
        "beneficiary_id": order.beneficiary_id,
        "tariff_code": order.tariff_code,
        "tariff_title": order.tariff_title,
        "base_price_rub": order.base_price_rub,
        "discount_rub": order.discount_rub,
        "bonus_used": order.bonus_used,
        "final_price_rub": order.final_price_rub,
        "promo_code": order.promo_code,
        "payment_method": order.payment_method,
        "status": order.status,
        "auto_renew": order.auto_renew,
        "subscription_id": order.subscription_id,
        "receipt_demo": order.receipt_demo,
        "created_at": order.created_at.isoformat(),
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
    }


def _add_bonus(db: Session, user: User, amount: int, reason: str, description: str) -> None:
    if amount == 0:
        return
    user.bonus_points = max(0, (user.bonus_points or 0) + amount)
    db.add(BonusLedger(user_id=user.id, amount=amount, reason=reason, description=description))


def _unlock_achievement(db: Session, user_id: int, code: str) -> bool:
    ach = db.scalar(select(Achievement).where(Achievement.code == code))
    if not ach:
        return False
    exists = db.scalar(
        select(UserAchievement).where(
            UserAchievement.user_id == user_id,
            UserAchievement.achievement_id == ach.id,
        )
    )
    if exists:
        return False
    db.add(UserAchievement(user_id=user_id, achievement_id=ach.id))
    return True


def _touch_streak(user: User) -> None:
    today = date.today()
    if user.last_active_date == today:
        return
    if user.last_active_date == today - timedelta(days=1):
        user.streak_days = (user.streak_days or 0) + 1
    else:
        user.streak_days = 1
    user.last_active_date = today


def _normalize_token(raw: str) -> str:
    s = raw.strip().lower().replace(",", ".").replace(" ", "")
    s = s.replace("−", "-").replace("–", "-")
    if not s:
        return ""
    try:
        num = float(s)
        if num.is_integer():
            return str(int(num))
        # Trim trailing zeros
        return f"{num:.6f}".rstrip("0").rstrip(".")
    except ValueError:
        return s


def _answers_match(user_answer: str, expected_answer: str) -> bool:
    u_parts = [_normalize_token(p) for p in (user_answer or "").split(";")]
    e_parts = [_normalize_token(p) for p in (expected_answer or "").split(";")]
    u_parts = [p for p in u_parts if p]
    e_parts = [p for p in e_parts if p]
    if not u_parts or not e_parts:
        return False
    if len(u_parts) == 1 and len(e_parts) == 1:
        return u_parts[0] == e_parts[0]
    return sorted(u_parts) == sorted(e_parts)


def _compute_topic_progress(db: Session, user_id: int, topic: Topic) -> dict[str, Any]:
    lecture_done = db.scalar(
        select(LectureCompletion.id).where(
            LectureCompletion.user_id == user_id,
            LectureCompletion.topic_id == topic.id,
        )
    ) is not None

    attempts = list(
        db.scalars(
            select(Attempt).where(
                Attempt.user_id == user_id,
                Attempt.topic_id == topic.id,
            )
        )
    )
    solved_task_ids = {a.task_id for a in attempts if a.correct}
    total_attempts = len(attempts)
    correct_attempts = sum(1 for a in attempts if a.correct)
    accuracy_pct = round(correct_attempts / total_attempts * 100) if total_attempts else 0

    best_test = db.scalar(
        select(func.max(TestSubmission.score_pct)).where(
            TestSubmission.user_id == user_id,
            TestSubmission.topic_id == topic.id,
        )
    )
    passed_test = db.scalar(
        select(TestSubmission.id).where(
            TestSubmission.user_id == user_id,
            TestSubmission.topic_id == topic.id,
            TestSubmission.passed.is_(True),
        )
    ) is not None

    review = db.scalar(
        select(SpacedReview).where(
            SpacedReview.user_id == user_id,
            SpacedReview.topic_id == topic.id,
        )
    )

    progress_pct = 0
    if lecture_done:
        progress_pct += 30
    progress_pct += min(30, len(solved_task_ids) * 6)
    if passed_test:
        progress_pct += 40
    elif best_test:
        progress_pct += round(best_test * 0.4)
    progress_pct = min(100, progress_pct)

    return {
        "topic_id": topic.id,
        "subject": topic.subject,
        "exam_type": topic.exam_type,
        "title": topic.title,
        "description": topic.description,
        "kim_number": topic.kim_number,
        "mascot": topic.mascot,
        "is_free_trial": topic.is_free_trial,
        "estimated_minutes": topic.estimated_minutes,
        "lecture_completed": lecture_done,
        "solved_tasks": len(solved_task_ids),
        "attempts_total": total_attempts,
        "accuracy_pct": accuracy_pct,
        "best_test_score_pct": best_test,
        "test_passed": passed_test,
        "progress_pct": progress_pct,
        "next_review_at": review.next_review_at.isoformat() if review else None,
        "review_interval_days": review.interval_days if review else None,
    }


def _build_student_summary(db: Session, user: User) -> dict[str, Any]:
    attempts = list(db.scalars(select(Attempt).where(Attempt.user_id == user.id)))
    solved_total = len({a.task_id for a in attempts if a.correct})
    total_attempts = len(attempts)
    correct_attempts = sum(1 for a in attempts if a.correct)
    accuracy_pct = round(correct_attempts / total_attempts * 100) if total_attempts else 0

    tests_passed = db.scalar(
        select(func.count(func.distinct(TestSubmission.topic_id))).where(
            TestSubmission.user_id == user.id,
            TestSubmission.passed.is_(True),
        )
    ) or 0

    topics = list(db.scalars(select(Topic).order_by(Topic.subject, Topic.order_index)))
    topics_progress = [_compute_topic_progress(db, user.id, t) for t in topics]

    def _pred_score(subj: str) -> int:
        sub_topics = [tp for tp in topics_progress if tp["subject"] == subj]
        if not sub_topics:
            base = 45
        else:
            avg_prog = sum(tp["progress_pct"] for tp in sub_topics) / len(sub_topics)
            base = min(98, round(42 + avg_prog * 0.52))
        ege_exams = [
            e.scaled_score
            for e in finished_mock_exams
            if e.subject == subj and e.exam_type == "ege"
        ]
        if not ege_exams:
            return base
        avg_mock = sum(ege_exams) / len(ege_exams)
        mock_blend = 0.6 * ege_exams[0] + 0.4 * avg_mock
        return max(0, min(100, round(0.65 * base + 0.35 * mock_blend)))

    finished_mock_exams = list(
        db.scalars(
            select(MockExam)
            .where(MockExam.user_id == user.id, MockExam.status == "finished")
            .order_by(desc(MockExam.finished_at), desc(MockExam.id))
        )
    )

    weak_topics = [
        {
            "topic_id": tp["topic_id"],
            "title": tp["title"],
            "subject": tp["subject"],
            "progress_pct": tp["progress_pct"],
            "accuracy_pct": tp["accuracy_pct"],
        }
        for tp in sorted(topics_progress, key=lambda x: (x["progress_pct"], x["accuracy_pct"]))
        if tp["progress_pct"] < 70
    ][:3]

    return {
        "solved_total": solved_total,
        "accuracy_pct": accuracy_pct,
        "tests_passed": tests_passed,
        "mock_exams_count": len(finished_mock_exams),
        "streak_days": user.streak_days or 0,
        "bonus_points": user.bonus_points or 0,
        "predicted_scores": {
            "math": _pred_score("math"),
            "inf": _pred_score("inf"),
        },
        "topics_progress": topics_progress,
        "weak_topics": weak_topics,
    }


def _ensure_test_tasks(db: Session, topic_id: str) -> list[Task]:
    needed = {1: 4, 2: 3, 3: 2}
    chosen: list[Task] = []
    for diff in (1, 2, 3):
        existing = list(
            db.scalars(
                select(Task)
                .where(Task.topic_id == topic_id, Task.difficulty == diff, Task.is_active.is_(True))
                .order_by(Task.id)
                .limit(needed[diff])
            )
        )
        if len(existing) < needed[diff]:
            missing = needed[diff] - len(existing)
            batch = generate_batch_for_topic(topic_id, counts={diff: missing})
            for item in batch:
                new_t = Task(**item)
                db.add(new_t)
                db.flush()
                existing.append(new_t)
            db.commit()
        chosen.extend(existing[: needed[diff]])
    return chosen


def _serialize_task_public(task: Task) -> dict[str, Any]:
    return {
        "id": task.id,
        "topic_id": task.topic_id,
        "subject": task.subject,
        "exam_type": task.exam_type,
        "kim_number": task.kim_number,
        "difficulty": task.difficulty,
        "statement_md": task.statement_md,
        "hints_count": len(task.hints or []),
        "source": task.source,
    }


def _serialize_task_admin(task: Task) -> dict[str, Any]:
    data = _serialize_task_public(task)
    data.update({
        "answer": task.answer,
        "solution_md": task.solution_md,
        "hints": task.hints or [],
        "license": task.license,
        "is_active": task.is_active,
        "created_at": task.created_at.isoformat(),
    })
    return data


def _create_notification(
    db: Session,
    user_id: int,
    kind: str,
    title: str,
    body: str,
    action_tab: str | None = None,
    action_topic_id: str | None = None,
    dedup_key: str | None = None,
) -> Notification | None:
    if dedup_key:
        exists = db.scalar(
            select(Notification.id).where(
                Notification.user_id == user_id,
                Notification.dedup_key == dedup_key,
            )
        )
        if exists is not None:
            return None
    item = Notification(
        user_id=user_id,
        kind=kind,
        title=title[:160],
        body=body,
        action_tab=action_tab,
        action_topic_id=action_topic_id,
        dedup_key=dedup_key[:96] if dedup_key else None,
        is_read=False,
    )
    db.add(item)
    return item


def _notify_linked_parents(
    db: Session,
    child: User,
    kind: str,
    title: str,
    body: str,
    dedup_key_prefix: str | None = None,
) -> None:
    parent_ids = list(
        db.scalars(select(ParentLink.parent_id).where(ParentLink.child_id == child.id))
    )
    for pid in parent_ids:
        dk = f"{dedup_key_prefix}:{pid}" if dedup_key_prefix else None
        _create_notification(
            db,
            pid,
            kind,
            title,
            body,
            action_tab="parent",
            dedup_key=dk,
        )


def _ensure_smart_notifications(db: Session, user: User) -> None:
    today_d = date.today()
    today_s = today_d.isoformat()
    iso_cal = today_d.isocalendar()
    iso_week = f"{iso_cal.year}-W{iso_cal.week:02d}"
    now = utcnow()
    created = False

    if user.role == "student":
        due_cnt = db.scalar(
            select(func.count(SpacedReview.id)).where(
                SpacedReview.user_id == user.id,
                SpacedReview.next_review_at <= now,
            )
        ) or 0
        if due_cnt > 0:
            if _create_notification(
                db,
                user.id,
                "review_due",
                f"Пора повторить {due_cnt} тем(ы) по SM-2",
                "Интервальные повторения уже ждут в разделе «Сегодня» — это займёт ~10 минут и закрепит память.",
                action_tab="today",
                dedup_key=f"sm2:{user.id}:{today_s}",
            ):
                created = True
        if (user.streak_days or 0) >= 3:
            if _create_notification(
                db,
                user.id,
                "streak",
                f"Серия занятий: {user.streak_days} дн. подряд!",
                "Отличный темп! Продолжай заниматься каждый день, чтобы копить достижения и бонусы.",
                action_tab="achievements",
                dedup_key=f"streak:{user.id}:{iso_week}",
            ):
                created = True
        diag = user.diag if isinstance(user.diag, dict) else None
        if not (diag and diag.get("completed_at")):
            if _create_notification(
                db,
                user.id,
                "diagnostic",
                "Пройди входную диагностику за 5 минут",
                "Реши 6 задач — платформа сама определит слабые темы, соберёт план и начислит +35 бонусов.",
                action_tab="today",
                dedup_key=f"diag-tip:{user.id}",
            ):
                created = True
    elif user.role == "parent":
        links = list(db.scalars(select(ParentLink).where(ParentLink.parent_id == user.id)))
        week_ago = now - timedelta(days=7)
        for lnk in links:
            child = db.get(User, lnk.child_id)
            if not child:
                continue
            dk = f"parent-week:{user.id}:{child.id}:{iso_week}"
            exists = db.scalar(
                select(Notification.id).where(
                    Notification.user_id == user.id,
                    Notification.dedup_key == dk,
                )
            )
            if exists is not None:
                continue
            w_att = db.scalar(
                select(func.count(Attempt.id)).where(
                    Attempt.user_id == child.id,
                    Attempt.created_at >= week_ago,
                )
            ) or 0
            w_ok = db.scalar(
                select(func.count(Attempt.id)).where(
                    Attempt.user_id == child.id,
                    Attempt.created_at >= week_ago,
                    Attempt.correct.is_(True),
                )
            ) or 0
            acc = round(w_ok / w_att * 100) if w_att else 0
            summary = _build_student_summary(db, child)
            weak_name = (
                summary["weak_topics"][0]["title"]
                if summary["weak_topics"]
                else "закрепление пройденного"
            )
            _create_notification(
                db,
                user.id,
                "parent_weekly",
                f"Недельная сводка: {child.name}",
                (
                    f"За 7 дней: {w_att} попыток ({acc}% верных). "
                    f"Прогноз: Математика {summary['predicted_scores'].get('math', 0)}, "
                    f"Информатика {summary['predicted_scores'].get('inf', 0)}. "
                    f"Приоритет: {weak_name}."
                ),
                action_tab="parent",
                dedup_key=dk,
            )
            created = True

    if created:
        db.commit()
