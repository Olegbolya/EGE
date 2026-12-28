from __future__ import annotations

import logging
import re
import secrets
from datetime import date, timedelta
from fractions import Fraction
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app import student_bank
from app.content_governance import (
    apply_task_publishable_sql_filter,
    compute_norm_hash,
    compute_structural_family_id,
    infer_answer_type,
    is_family_withdrawn,
    is_task_publishable,
    origin_display_label,
    register_task_governance,
)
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
        "email": None if user.password_hash == "!social" else user.email,
        "login_provider": user.email.split(":")[1] if user.password_hash == "!social" else None,
        "role": user.role,
        "grade": user.grade,
        "exam_type": user.exam_type,
        "subjects": user.subjects or ["math", "inf"],
        "target_score": user.target_score,
        "exam_date": user.exam_date.isoformat() if user.exam_date else None,
        "consent_pdn": user.consent_pdn,
        "consent_parent": user.consent_parent,
        "age_category": getattr(user, "age_category", "adult_18_plus") or "adult_18_plus",
        "offer_accepted": bool(getattr(user, "offer_accepted", False)),
        "offer_version": getattr(user, "offer_version", None),
        "consent_marketing": bool(getattr(user, "consent_marketing", False)),
        "consent_recorded_at": user.consent_recorded_at.isoformat() if getattr(user, "consent_recorded_at", None) else None,
        "email_verified": bool(getattr(user, "email_verified", False)),
        "parent_confirmed_at": user.parent_confirmed_at.isoformat() if getattr(user, "parent_confirmed_at", None) else None,
        "parent_consent_status": getattr(user, "parent_consent_status", "not_required") or "not_required",
        "parent_consent_version": getattr(user, "parent_consent_version", None),
        "parent_stats_enabled": bool(getattr(user, "parent_stats_enabled", True)),
        "docs_accepted_version": getattr(user, "docs_accepted_version", None),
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
        "tariff_version": getattr(sub, "tariff_version", "2026-03") or "2026-03",
        "terms_version": getattr(sub, "terms_version", "draft-2026-03") or "draft-2026-03",
        "terms_snapshot": getattr(sub, "terms_snapshot", None),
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
        "payment_env": getattr(order, "payment_env", "demo") or "demo",
        "auto_renew": order.auto_renew,
        "subscription_id": order.subscription_id,
        "receipt_demo": order.receipt_demo,
        "payment_method_revoked": bool(getattr(order, "payment_method_revoked", False)),
        "refund_status": getattr(order, "refund_status", None),
        "refund_amount_rub": getattr(order, "refund_amount_rub", None),
        "npd_receipt_status": getattr(order, "npd_receipt_status", None),
        "tariff_version": getattr(order, "tariff_version", "2026-03") or "2026-03",
        "terms_version": getattr(order, "terms_version", "draft-2026-03") or "draft-2026-03",
        "terms_snapshot": getattr(order, "terms_snapshot", None),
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
    s = (raw or "").strip().lower().replace(",", ".").replace(" ", "")
    s = s.replace("−", "-").replace("–", "-").replace("—", "-").replace("ё", "е")
    if not s:
        return ""
    if re.fullmatch(r"0\d+", s):
        # Preserve leading zeros in bitstrings / codes (e.g. "001" != "1")
        return s
    if re.fullmatch(r"-?\d+/-?\d+", s):
        try:
            num_s, den_s = s.split("/", 1)
            den = int(den_s)
            if den != 0:
                fr = Fraction(int(num_s), den)
                if fr.denominator == 1:
                    return str(fr.numerator)
                return f"{fr.numerator}/{fr.denominator}"
        except ValueError:
            pass
    try:
        fr = Fraction(s)
        if fr.denominator == 1:
            return str(fr.numerator)
        return f"{fr.numerator}/{fr.denominator}"
    except (ValueError, ZeroDivisionError):
        return s


def _parse_numeric_fraction(raw: str) -> Fraction | None:
    s = (raw or "").strip().replace(",", ".").replace(" ", "")
    s = s.replace("−", "-").replace("–", "-").replace("—", "-")
    if not s:
        return None
    if re.fullmatch(r"-?\d+/-?\d+", s):
        num_s, den_s = s.split("/", 1)
        den = int(den_s)
        if den == 0:
            return None
        return Fraction(int(num_s), den)
    if re.fullmatch(r"-?\d+(?:\.\d+)?", s):
        try:
            return Fraction(s)
        except (ValueError, ZeroDivisionError):
            return None
    return None


def _split_tuple_parts(raw: str) -> list[str]:
    s = (raw or "").strip()
    if (s.startswith("(") and s.endswith(")")) or (s.startswith("[") and s.endswith("]")):
        s = s[1:-1].strip()
    if ";" in s:
        return [p.strip() for p in s.split(";") if p.strip()]
    # Support "(−5, 6)" style comma-separated coordinates when there are no decimal commas
    if re.fullmatch(r"-?\d+(?:\.\d+)?\s*,\s*-?\d+(?:\.\d+)?(?:\s*,\s*-?\d+(?:\.\d+)?)*", s):
        return [p.strip() for p in s.split(",") if p.strip()]
    return [s] if s else []


def _single_answer_matches(
    user_answer: str,
    expected_answer: str,
    answer_type: str | None = None,
    answer_spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    u_raw = (user_answer or "").strip().replace("−", "-").replace("–", "-").replace("—", "-")
    e_raw = (expected_answer or "").strip().replace("−", "-").replace("–", "-").replace("—", "-")
    if not u_raw:
        return {"ok": False, "format_error": True, "format_hint": "Введите ответ перед проверкой."}

    atype = (answer_type or "").strip().lower() or None
    if atype == "ordered_pair":
        atype = "ordered_tuple"
    elif atype == "code":
        atype = "digit_string"

    if atype == "free_response":
        return {
            "ok": False,
            "format_only": True,
            "format_error": False,
            "format_hint": "Проверили оформление ответа. Правильность рассуждения ещё не оценена.",
        }

    # G01: Ordered tuple — order strictly enforced (e.g. "(-5, 6)" != "(6, -5)")
    if atype == "ordered_tuple" or (e_raw.startswith("(") and e_raw.endswith(")") and ";" in e_raw):
        u_parts = [_normalize_token(x) for x in _split_tuple_parts(u_raw)]
        e_parts = [_normalize_token(x) for x in _split_tuple_parts(e_raw)]
        if len(u_parts) != len(e_parts):
            return {
                "ok": False,
                "format_error": True,
                "format_hint": f"Ожидается упорядоченная пара из {len(e_parts)} чисел в заданном порядке (через точку с запятой).",
            }
        return {"ok": u_parts == e_parts, "format_error": False, "format_hint": None}

    # G02: Digit string / code — preserve leading zeros & exact length ("001" != "1")
    if atype == "digit_string" or re.fullmatch(r"0\d+", e_raw):
        u_clean = u_raw.strip()
        if not u_clean:
            return {"ok": False, "format_error": True, "format_hint": "Введите точную последовательность символов."}
        return {"ok": u_clean == e_raw.strip(), "format_error": False, "format_hint": None}

    # Boolean answers
    if atype == "boolean" or e_raw.lower() in ("true", "false"):
        ul = u_raw.lower()
        el = e_raw.lower()
        if ul in ("true", "false"):
            return {"ok": ul == el, "format_error": False, "format_hint": None}
        return {"ok": False, "format_error": True, "format_hint": "Введите True или False."}

    # G03: Exact numeric types (integer / decimal / exact_fraction)
    if atype == "integer":
        u_fr = _parse_numeric_fraction(u_raw)
        e_fr = _parse_numeric_fraction(e_raw)
        if u_fr is None or u_fr.denominator != 1:
            return {"ok": False, "format_error": True, "format_hint": "Ожидается целое число."}
        if e_fr is not None:
            return {"ok": u_fr == e_fr, "format_error": False, "format_hint": None}

    if atype in ("exact_fraction", "fraction"):
        u_fr = _parse_numeric_fraction(u_raw)
        e_fr = _parse_numeric_fraction(e_raw)
        if u_fr is None:
            return {"ok": False, "format_error": True, "format_hint": "Ожидается точная дробь (например, 1/3)."}
        if e_fr is not None:
            return {"ok": u_fr == e_fr, "format_error": False, "format_hint": None}

    if atype == "decimal":
        u_fr = _parse_numeric_fraction(u_raw)
        e_fr = _parse_numeric_fraction(e_raw)
        if u_fr is None:
            return {"ok": False, "format_error": True, "format_hint": "Ожидается десятичная дробь (например, 0,5)."}
        if e_fr is not None:
            tol = (answer_spec or {}).get("tolerance")
            if tol is not None:
                try:
                    return {"ok": abs(float(u_fr) - float(e_fr)) <= float(tol), "format_error": False, "format_hint": None}
                except (ValueError, TypeError):
                    pass
            return {"ok": u_fr == e_fr, "format_error": False, "format_hint": None}

    # G04: Unordered set separated by ";" — reject duplicates, missing, or extra elements
    if atype == "set" or ";" in e_raw:
        u_list = [p for p in (_normalize_token(x) for x in u_raw.split(";")) if p]
        e_list = [p for p in (_normalize_token(x) for x in e_raw.split(";")) if p]
        if not u_list or not e_list:
            return {"ok": False, "format_error": False, "format_hint": None}
        allow_dups = bool((answer_spec or {}).get("allow_duplicates", False))
        if not allow_dups and len(u_list) != len(set(u_list)):
            return {"ok": False, "format_error": True, "format_hint": "В множестве ответа есть повторяющиеся элементы."}
        if len(u_list) != len(e_list):
            return {"ok": False, "format_error": False, "format_hint": f"Ожидается ровно {len(e_list)} знач. через точку с запятой."}
        return {"ok": sorted(u_list) == sorted(e_list), "format_error": False, "format_hint": None}

    if atype == "text":
        u_norm = re.sub(r"\s+", " ", u_raw.lower().replace("ё", "е")).strip()
        e_norm = re.sub(r"\s+", " ", e_raw.lower().replace("ё", "е")).strip()
        return {"ok": u_norm == e_norm, "format_error": False, "format_hint": None}

    # Fallback single-value comparison with exact rational equality
    u_tok = _normalize_token(u_raw)
    e_tok = _normalize_token(e_raw)
    if u_tok == e_tok:
        return {"ok": True, "format_error": False, "format_hint": None}
    u_fr = _parse_numeric_fraction(u_raw)
    e_fr = _parse_numeric_fraction(e_raw)
    if u_fr is not None and e_fr is not None:
        return {"ok": u_fr == e_fr, "format_error": False, "format_hint": None}
    return {"ok": False, "format_error": False, "format_hint": None}


def evaluate_typed_answer(
    user_answer: str,
    expected_answer: str,
    answer_type: str | None = None,
    answer_spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Unified typed answer evaluator (G01–G04) supporting alternatives separated by '|'."""
    alternatives = [alt.strip() for alt in (expected_answer or "").split("|") if alt.strip()]
    if not alternatives:
        return {"ok": False, "format_error": False, "format_hint": None}
    last_res: dict[str, Any] = {"ok": False, "format_error": False, "format_hint": None}
    for alt in alternatives:
        res = _single_answer_matches(user_answer, alt, answer_type=answer_type, answer_spec=answer_spec)
        if res["ok"]:
            return res
        last_res = res
    return last_res


def effective_answer_type(task: Task) -> str:
    """Resolve legacy numeric keys only for tasks asking for a sequence of digits."""
    if task.answer_type not in (None, "", "integer"):
        return task.answer_type
    inferred = infer_answer_type(task.statement_md, task.answer)
    return inferred if not task.answer_type or inferred == "digit_string" else task.answer_type


def evaluate_task_answer(user_answer: str, task: Task) -> dict[str, Any]:
    atype = effective_answer_type(task)
    return evaluate_typed_answer(user_answer, task.answer, answer_type=atype, answer_spec=task.answer_spec)


def _answers_match(
    user_answer: str,
    expected_answer: str,
    answer_type: str | None = None,
    answer_spec: dict[str, Any] | None = None,
) -> bool:
    return bool(evaluate_typed_answer(user_answer, expected_answer, answer_type=answer_type, answer_spec=answer_spec)["ok"])


def _format_topic_progress_row(
    topic: Topic,
    lecture_done: bool,
    solved_task_ids: set[int],
    total_attempts: int,
    correct_attempts: int,
    best_test: int | None,
    passed_test: bool,
    review: SpacedReview | None,
) -> dict[str, Any]:
    accuracy_pct = round(correct_attempts / total_attempts * 100) if total_attempts else 0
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

    return _format_topic_progress_row(
        topic=topic,
        lecture_done=lecture_done,
        solved_task_ids=solved_task_ids,
        total_attempts=total_attempts,
        correct_attempts=correct_attempts,
        best_test=best_test,
        passed_test=passed_test,
        review=review,
    )


def _compute_all_topics_progress_batched(
    db: Session,
    user_id: int,
    topics: list[Topic],
    prefetched_attempts: list[Attempt] | None = None,
) -> list[dict[str, Any]]:
    """Compute progress across all topics in 4 batched SQL queries instead of N*5 (R19)."""
    done_lectures = set(
        db.scalars(
            select(LectureCompletion.topic_id).where(LectureCompletion.user_id == user_id)
        )
    )
    attempts = (
        prefetched_attempts
        if prefetched_attempts is not None
        else list(db.scalars(select(Attempt).where(Attempt.user_id == user_id)))
    )
    tests = list(
        db.scalars(select(TestSubmission).where(TestSubmission.user_id == user_id))
    )
    reviews = list(
        db.scalars(select(SpacedReview).where(SpacedReview.user_id == user_id))
    )

    att_solved: dict[str, set[int]] = {}
    att_total: dict[str, int] = {}
    att_correct: dict[str, int] = {}
    for a in attempts:
        att_total[a.topic_id] = att_total.get(a.topic_id, 0) + 1
        if a.correct:
            att_correct[a.topic_id] = att_correct.get(a.topic_id, 0) + 1
            att_solved.setdefault(a.topic_id, set()).add(a.task_id)

    best_by_topic: dict[str, int] = {}
    passed_by_topic: set[str] = set()
    for ts in tests:
        prev = best_by_topic.get(ts.topic_id)
        if prev is None or ts.score_pct > prev:
            best_by_topic[ts.topic_id] = ts.score_pct
        if ts.passed:
            passed_by_topic.add(ts.topic_id)

    review_by_topic = {r.topic_id: r for r in reviews}

    return [
        _format_topic_progress_row(
            topic=t,
            lecture_done=t.id in done_lectures,
            solved_task_ids=att_solved.get(t.id, set()),
            total_attempts=att_total.get(t.id, 0),
            correct_attempts=att_correct.get(t.id, 0),
            best_test=best_by_topic.get(t.id),
            passed_test=t.id in passed_by_topic,
            review=review_by_topic.get(t.id),
        )
        for t in topics
    ]


def _build_student_summary(db: Session, user: User) -> dict[str, Any]:
    attempts = list(db.scalars(select(Attempt).where(Attempt.user_id == user.id)))
    solved_total = len({a.task_id for a in attempts if a.correct})
    total_attempts = len(attempts)
    correct_attempts = sum(1 for a in attempts if a.correct)
    accuracy_pct = round(correct_attempts / total_attempts * 100) if total_attempts else 0

    topics = list(db.scalars(select(Topic).order_by(Topic.subject, Topic.order_index)))
    topics_progress = _compute_all_topics_progress_batched(db, user.id, topics, prefetched_attempts=attempts)

    tests_passed = sum(1 for tp in topics_progress if tp["test_passed"])

    finished_mock_exams = list(
        db.scalars(
            select(MockExam)
            .where(MockExam.user_id == user.id, MockExam.status == "finished")
            .order_by(desc(MockExam.finished_at), desc(MockExam.id))
        )
    )

    user_exam = (user.exam_type or "ege").lower()
    diag = user.diag if isinstance(user.diag, dict) else None
    diag_weak_set = {
        (w.get("topic_id") if isinstance(w, dict) else str(w))
        for w in (diag.get("weak_topics") or [])
        if w
    } if diag else set()

    def _has_subject_data(subj: str) -> bool:
        if any(
            tp["subject"] == subj
            and tp["exam_type"] == user_exam
            and (tp["attempts_total"] > 0 or tp["best_test_score_pct"] is not None)
            for tp in topics_progress
        ):
            return True
        return any(e.subject == subj and e.exam_type == user_exam for e in finished_mock_exams)

    def _pred_score(subj: str) -> tuple[int, bool]:
        """Return (score, untested_flag). Never fabricate 42 points on empty history (R16)."""
        if not _has_subject_data(subj):
            return 0, True
        sub_topics = [
            tp for tp in topics_progress
            if tp["subject"] == subj and tp["exam_type"] == user_exam
        ]
        if not sub_topics:
            sub_topics = [tp for tp in topics_progress if tp["subject"] == subj]
        avg_prog = (sum(tp["progress_pct"] for tp in sub_topics) / len(sub_topics)) if sub_topics else 0
        if user_exam == "oge":
            # For OGE keep average accuracy/progress percentage rather than EGE 100-pt formula
            exams_oge = [e.scaled_score for e in finished_mock_exams if e.subject == subj and e.exam_type == "oge"]
            if exams_oge:
                return max(0, min(100, round(0.5 * avg_prog + 0.5 * (sum(exams_oge) / len(exams_oge))))), False
            return max(0, min(100, round(avg_prog))), False
        base = min(98, round(42 + avg_prog * 0.52))
        ege_exams = [
            e.scaled_score
            for e in finished_mock_exams
            if e.subject == subj and e.exam_type == "ege"
        ]
        if not ege_exams:
            return base, False
        avg_mock = sum(ege_exams) / len(ege_exams)
        mock_blend = 0.6 * ege_exams[0] + 0.4 * avg_mock
        return max(0, min(100, round(0.65 * base + 0.35 * mock_blend))), False

    math_score, math_untested = _pred_score("math")
    inf_score, inf_untested = _pred_score("inf")

    weak_candidates = [
        tp for tp in topics_progress
        if tp["exam_type"] == user_exam
        and tp["progress_pct"] < 70
        and (tp["attempts_total"] > 0 or tp["best_test_score_pct"] is not None or tp["topic_id"] in diag_weak_set)
    ]
    weak_topics = [
        {
            "topic_id": tp["topic_id"],
            "title": tp["title"],
            "subject": tp["subject"],
            "progress_pct": tp["progress_pct"],
            "accuracy_pct": tp["accuracy_pct"],
        }
        for tp in sorted(weak_candidates, key=lambda x: (x["progress_pct"], x["accuracy_pct"]))
    ][:3]

    return {
        "solved_total": solved_total,
        "accuracy_pct": accuracy_pct,
        "tests_passed": tests_passed,
        "mock_exams_count": len(finished_mock_exams),
        "streak_days": user.streak_days or 0,
        "bonus_points": user.bonus_points or 0,
        "predicted_scores": {
            "math": math_score,
            "inf": inf_score,
        },
        "predicted_untested": {
            "math": math_untested,
            "inf": inf_untested,
        },
        "topics_progress": topics_progress,
        "weak_topics": weak_topics,
    }


def _ensure_test_tasks(
    db: Session,
    topic_id: str,
    exclude_ids: set[int] | None = None,
    exclude_norm_hashes: set[str] | None = None,
    exclude_family_ids: set[str] | None = None,
    allow_generate: bool = True,
) -> list[Task]:
    needed = {1: 4, 2: 3, 3: 2}
    excl = set(exclude_ids or ())
    excl_hashes = set(exclude_norm_hashes or ())
    excl_fams = set(exclude_family_ids or ())
    chosen: list[Task] = []
    existing_norm_hashes = {
        (nh or compute_norm_hash(st))
        for st, nh in db.execute(select(Task.statement_md, Task.norm_hash).where(Task.topic_id == topic_id)).all()
        if st
    }
    topic_withdrawn = is_family_withdrawn(db, topic_id)
    from app.content_governance import is_commercial_mode
    can_gen = bool(allow_generate and not topic_withdrawn and not student_bank.enabled() and not is_commercial_mode())

    for diff in (1, 2, 3):
        stmt = apply_task_publishable_sql_filter(
            select(Task).where(
                Task.topic_id == topic_id,
                Task.difficulty == diff,
            ), channel="assessment"
        )
        if excl:
            stmt = stmt.where(~Task.id.in_(excl))
        raw_candidates = list(db.scalars(stmt.order_by(Task.id).limit(needed[diff] * 8)))
        if student_bank.enabled():
            secrets.SystemRandom().shuffle(raw_candidates)
        existing: list[Task] = []
        for cand in raw_candidates:
            c_nh = cand.norm_hash or compute_norm_hash(cand.statement_md)
            if c_nh in excl_hashes:
                continue
            c_fid = compute_structural_family_id(cand.topic_id, cand.statement_md)
            if c_fid in excl_fams or (cand.family_id and cand.family_id in excl_fams):
                continue
            ok_pub, _ = is_task_publishable(db, cand, channel="assessment")
            if not ok_pub:
                continue
            existing.append(cand)
            if len(existing) >= needed[diff]:
                break

        if len(existing) < needed[diff] and can_gen:
            missing = needed[diff] - len(existing)
            batch = generate_batch_for_topic(
                topic_id,
                counts={diff: missing + 24},
                seed_prefix=1700 + len(existing_norm_hashes) + diff * 37,
                exclude_family_ids=excl_fams,
            )
            created_any = False
            for item in batch:
                if len(existing) >= needed[diff]:
                    break
                st_txt = (item.get("statement_md") or "").strip()
                nh = compute_norm_hash(st_txt)
                if nh in existing_norm_hashes or nh in excl_hashes:
                    continue
                fid = compute_structural_family_id(topic_id, st_txt)
                if fid in excl_fams:
                    continue
                item["family_id"] = fid
                new_t = Task(**item)
                db.add(new_t)
                db.flush()
                register_task_governance(db, new_t)
                existing_norm_hashes.add(nh)
                existing.append(new_t)
                created_any = True
            if created_any:
                db.commit()
        chosen.extend(existing[: needed[diff]])
    return chosen


def _serialize_task_public(task: Task) -> dict[str, Any]:
    atype = effective_answer_type(task)
    orig = task.origin or "legacy_unknown"
    return {
        "id": task.id,
        "topic_id": task.topic_id,
        "subject": task.subject,
        "exam_type": task.exam_type,
        "kim_number": task.kim_number,
        "difficulty": task.difficulty,
        "statement_md": task.statement_md,
        "hints_count": len(task.hints or []),
        "answer_type": atype,
        "answer_spec": task.answer_spec,
        "source": orig,
        "origin": orig,
        "origin_label": origin_display_label(orig, task.review_status, task.rights_status),
        "answer_checked": bool((task.family_id or "").startswith(("skill:", "check:"))
                               and student_bank.matches(
                                   task, "assessment" if (task.family_id or "").startswith("check:") else "free_practice")),
        "is_preview": task.publish_status == "staged",
        "family_id": task.family_id,
        "content_version_id": task.content_version_id,
        "attribution_text": task.attribution_text,
    }


def _serialize_task_admin(task: Task) -> dict[str, Any]:
    data = _serialize_task_public(task)
    data.update({
        "answer": task.answer,
        "solution_md": task.solution_md,
        "hints": task.hints or [],
        "license": task.license,
        "legacy_source": task.legacy_source,
        "rights_status": task.rights_status,
        "review_status": task.review_status,
        "subject_review_status": task.subject_review_status,
        "editorial_review_status": task.editorial_review_status,
        "audio_review_status": task.audio_review_status,
        "commercial_publish_allowed": bool(task.commercial_publish_allowed),
        "external_ai_allowed": bool(task.external_ai_allowed),
        "rights_basis_id": task.rights_basis_id,
        "publish_status": task.publish_status,
        "allowed_channels": task.allowed_channels or [],
        "territory": task.territory,
        "term_type": task.term_type,
        "valid_until": task.valid_until.isoformat() if task.valid_until else None,
        "raw_hash": task.raw_hash,
        "norm_hash": task.norm_hash,
        "template_version": task.template_version,
        "seed_value": task.seed_value,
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
    from app.parent_privacy import can_notify_parent_stats

    if not can_notify_parent_stats(child):
        return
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
                "Реши 6 задач — платформа сама определит слабые темы, соберёт план и начислит +15 бонусов.",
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
