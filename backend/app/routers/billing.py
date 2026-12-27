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
    NpdPaymentEventIn,
    OrderCreateIn,
    PROMO_CODES,
    ParentLinkIn,
    Part2CheckIn,
    ProfilePatchIn,
    REVIEW_INTERVALS,
    RefundRequestIn,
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
from app.route_engine import compute_weekly_challenges
from app.tts_service import synthesize_speech

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/api/gamification")
def get_gamification(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ledger = list(
        db.scalars(
            select(BonusLedger)
            .where(BonusLedger.user_id == user.id)
            .order_by(desc(BonusLedger.id))
            .limit(50)
        )
    )
    all_ach = list(db.scalars(select(Achievement).order_by(Achievement.id)))
    unlocked_rows = {
        ua.achievement_id: ua.unlocked_at
        for ua in db.scalars(select(UserAchievement).where(UserAchievement.user_id == user.id))
    }

    invited_users = list(db.scalars(select(User).where(User.referred_by_id == user.id)))
    paid_count = sum(1 for u in invited_users if u.referral_bonus_paid)
    earned_ref_points = db.scalar(
        select(func.coalesce(func.sum(BonusLedger.amount), 0)).where(
            BonusLedger.user_id == user.id,
            BonusLedger.reason == "referral_reward",
        )
    ) or 0

    lec_done_cnt = db.scalar(select(func.count(LectureCompletion.id)).where(LectureCompletion.user_id == user.id)) or 0
    tests_pass_cnt = db.scalar(
        select(func.count(func.distinct(TestSubmission.topic_id))).where(
            TestSubmission.user_id == user.id, TestSubmission.passed.is_(True)
        )
    ) or 0
    mocks_done_cnt = db.scalar(
        select(func.count(MockExam.id)).where(MockExam.user_id == user.id, MockExam.status == "finished")
    ) or 0
    solved_cnt = db.scalar(
        select(func.count(func.distinct(Attempt.task_id))).where(Attempt.user_id == user.id, Attempt.correct.is_(True))
    ) or 0
    no_hint_cnt = db.scalar(
        select(func.count(func.distinct(Attempt.task_id))).where(
            Attempt.user_id == user.id, Attempt.correct.is_(True), Attempt.used_hints == 0
        )
    ) or 0

    def _ach_progress(code: str, unlocked: bool) -> tuple[int, int, int]:
        if unlocked:
            return 1, 1, 100
        c = code.lower()
        if "streak_7" in c or "7" in c and "streak" in c:
            cur, tgt = int(user.streak_days or 0), 7
        elif "streak" in c:
            cur, tgt = int(user.streak_days or 0), 3
        elif "mock" in c or "exam" in c:
            cur, tgt = int(mocks_done_cnt), 1
        elif "test" in c:
            cur, tgt = int(tests_pass_cnt), 1
        elif "lecture" in c:
            cur, tgt = int(lec_done_cnt), 1
        elif "hint" in c:
            cur, tgt = int(no_hint_cnt), 5
        elif "ref" in c:
            cur, tgt = int(paid_count), 1
        elif "50" in c:
            cur, tgt = int(solved_cnt), 50
        elif "10" in c or "task" in c:
            cur, tgt = int(solved_cnt), 10
        else:
            cur, tgt = 0, 1
        cur_c = min(tgt, max(0, cur))
        return cur_c, tgt, round(cur_c / max(1, tgt) * 100)

    ach_items = []
    auto_unlocked = False
    for a in all_ach:
        unlocked = a.id in unlocked_rows
        pc, pt, pp = _ach_progress(a.code, unlocked)
        if not unlocked and pc >= pt and pt > 0:
            if _unlock_achievement(db, user.id, a.code):
                unlocked = True
                unlocked_rows[a.id] = utcnow()
                pp = 100
                auto_unlocked = True
        ach_items.append({
            "code": a.code,
            "title": a.title,
            "description": a.description,
            "icon": a.icon,
            "unlocked": unlocked,
            "unlocked_at": unlocked_rows[a.id].isoformat() if unlocked else None,
            "progress_current": pc,
            "progress_target": pt,
            "progress_pct": pp,
        })
    if auto_unlocked:
        db.commit()

    return {
        "bonus_points": user.bonus_points,
        "bonus_ledger": [
            {
                "id": item.id,
                "amount": item.amount,
                "reason": item.reason,
                "description": item.description,
                "created_at": item.created_at.isoformat(),
            }
            for item in ledger
        ],
        "achievements": ach_items,
        "weekly_challenges": compute_weekly_challenges(db, user),
        "referral": {
            "code": user.referral_code,
            "invited_count": len(invited_users),
            "paid_count": paid_count,
            "earned_points": int(earned_ref_points),
        },
    }


# ---------------------------------------------------------------------------
# 6. Tariffs, Orders & Billing (Demo)
# ---------------------------------------------------------------------------

@router.get("/api/tariffs")
def get_tariffs():
    return TARIFFS


@router.post("/api/orders")
def create_order(
    payload: OrderCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.npd_finance import format_npd_service_name, is_payments_paused_npd

    if is_payments_paused_npd(db) and user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Приём новых оплат временно приостановлен (контроль лимита НПД). Ранее оплаченный доступ сохраняется полностью.",
        )

    tariff = TARIFF_MAP.get(payload.tariff_code)
    if not tariff:
        raise HTTPException(status_code=404, detail="Тариф не найден.")

    # U02: Idempotent order creation when idempotency_key is provided
    idem_key = (payload.idempotency_key or "").strip() or None
    if idem_key:
        existing_order = db.scalar(
            select(Order).where(
                Order.buyer_id == user.id,
                Order.idempotency_key == idem_key,
            )
        )
        if existing_order:
            return {"order": _serialize_order(existing_order), "idempotent_replay": True}

    beneficiary_id = user.id
    if payload.beneficiary_id and payload.beneficiary_id != user.id:
        link = db.scalar(
            select(ParentLink).where(
                ParentLink.parent_id == user.id,
                ParentLink.child_id == payload.beneficiary_id,
            )
        )
        if not link and user.role != "admin":
            raise HTTPException(status_code=403, detail="Можно оплатить только свой аккаунт или привязанного ребёнка.")
        beneficiary_id = payload.beneficiary_id
    elif user.role == "student" and getattr(user, "age_category", "adult_18_plus") == "under_14":
        raise HTTPException(
            status_code=403,
            detail="Для учеников младше 14 лет заказчиком и плательщиком должен выступать родитель / законный представитель через родительский кабинет.",
        )

    if settings.PUBLICATION_MODE == "commercial":
        from app.parent_privacy import is_parent_consent_valid

        beneficiary_obj = db.get(User, beneficiary_id)
        if (
            beneficiary_obj
            and beneficiary_obj.role == "student"
            and getattr(beneficiary_obj, "age_category", "adult_18_plus") in ("under_14", "age_14_17")
            and not is_parent_consent_valid(db, beneficiary_obj, commercial_mode=True)
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="В коммерческом режиме для оформления платного доступа несовершеннолетнему требуется подтверждённое согласие законного представителя.",
            )

    base_price = tariff["price_rub"]
    discount_rub = 0
    promo_norm: str | None = None
    if payload.promo_code:
        code = payload.promo_code.strip().upper()
        # Anti-self-referral guard
        beneficiary = db.get(User, beneficiary_id)
        if code == user.referral_code or (beneficiary and code == beneficiary.referral_code):
            raise HTTPException(status_code=400, detail="Нельзя использовать собственный реферальный код.")
        pct = PROMO_CODES.get(code)
        if pct:
            discount_rub = round(base_price * pct / 100)
            promo_norm = code

    max_bonus = int(base_price * 0.15)
    requested_bonus = max(0, payload.use_bonus_points)
    bonus_used = min(requested_bonus, max_bonus, user.bonus_points or 0, max(0, base_price - discount_rub))
    final_price = max(1, base_price - discount_rub - bonus_used)

    auto_renew_default = bool(settings.ENABLE_AUTO_RENEW and not tariff["is_booster"])
    npd_service_name = format_npd_service_name(tariff)
    terms_snapshot = {
        "tariff_version": "2026-03",
        "terms_version": settings.LEGAL_DOCS_VERSION,
        "tariff_code": tariff["code"],
        "tariff_title": tariff["title"],
        "npd_service_name": npd_service_name,
        "tax_mode": "npd_422fz",
        "base_price_rub": base_price,
        "duration_days": tariff.get("duration_days", 0),
        "messages_limit": tariff.get("messages_limit", 0),
        "part2_limit": tariff.get("part2_limit", 0),
        "voice_minutes_limit": tariff.get("voice_minutes_limit", 0),
        "auto_renew_default": auto_renew_default,
        "auto_renew_enabled": bool(settings.ENABLE_AUTO_RENEW),
        "refund_policy": "russian_law_no_20pct_cap",
        "refund_note": "Без ограничения по объёму использования: возврат рассматривается по ст. 32 ЗоЗПП РФ / ст. 782 ГК РФ через электронное обращение в ЛК.",
        "frozen_at": utcnow().isoformat(),
    }

    order = Order(
        order_number=f"ORD-{secrets.randbelow(900000) + 100000}",
        buyer_id=user.id,
        beneficiary_id=beneficiary_id,
        tariff_code=tariff["code"],
        tariff_title=tariff["title"],
        base_price_rub=base_price,
        discount_rub=discount_rub,
        bonus_used=bonus_used,
        final_price_rub=final_price,
        promo_code=promo_norm,
        payment_method=payload.payment_method,
        status="pending",
        auto_renew=auto_renew_default,
        idempotency_key=idem_key,
        tariff_version="2026-03",
        terms_version=settings.LEGAL_DOCS_VERSION,
        terms_snapshot=terms_snapshot,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return {"order": _serialize_order(order)}


@router.post("/api/orders/{order_id}/confirm-demo")
def confirm_order_demo(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not settings.ENABLE_DEMO_LOGIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Демо-подтверждение заказов отключено в боевом режиме.",
        )
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден.")
    if order.buyer_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа к этому заказу.")
    if order.status == "paid":
        return {"order": _serialize_order(order), "receipt_demo": order.receipt_demo, "idempotent_replay": True}

    tariff = TARIFF_MAP[order.tariff_code]
    buyer = db.get(User, order.buyer_id)
    beneficiary = db.get(User, order.beneficiary_id)
    if not buyer or not beneficiary:
        raise HTTPException(status_code=404, detail="Пользователь заказа не найден.")

    # Deduct bonuses from buyer
    if order.bonus_used > 0:
        actual_deduct = min(order.bonus_used, buyer.bonus_points or 0)
        if actual_deduct > 0:
            _add_bonus(db, buyer, -actual_deduct, "order_spend", f"Оплата заказа {order.order_number} бонусами")

    now = utcnow()
    if tariff["is_booster"]:
        sub = _get_active_subscription(db, beneficiary.id)
        if not sub:
            sub = Subscription(
                user_id=beneficiary.id,
                tariff_code="booster",
                subjects=beneficiary.subjects or ["math", "inf"],
                status="active",
                starts_at=now,
                expires_at=now + timedelta(days=30),
                auto_renew=False,
                messages_limit=15,
                part2_limit=tariff["part2_limit"],
                voice_minutes_limit=tariff["voice_minutes_limit"],
                tariff_version=order.tariff_version or "2026-03",
                terms_version=order.terms_version or "draft-2026-03",
                terms_snapshot=order.terms_snapshot,
            )
            db.add(sub)
            db.flush()
        else:
            sub.part2_limit += tariff["part2_limit"]
            sub.voice_minutes_limit += tariff["voice_minutes_limit"]
    else:
        sub = Subscription(
            user_id=beneficiary.id,
            tariff_code=tariff["code"],
            subjects=tariff["subjects"],
            status="active",
            starts_at=now,
            expires_at=now + timedelta(days=tariff["duration_days"]),
            auto_renew=order.auto_renew,
            messages_limit=tariff["messages_limit"],
            part2_limit=tariff["part2_limit"],
            voice_minutes_limit=tariff["voice_minutes_limit"],
            tariff_version=order.tariff_version or "2026-03",
            terms_version=order.terms_version or "draft-2026-03",
            terms_snapshot=order.terms_snapshot,
        )
        db.add(sub)
        db.flush()

    # SBP cashback bonus
    if order.payment_method == "sbp":
        _add_bonus(db, buyer, 15, "sbp_bonus", f"Бонус за оплату по СБП ({order.order_number})")

    # Referral first-payment reward (+80 student, +80 referrer), with anti-self-referral guard
    if beneficiary.referred_by_id and not beneficiary.referral_bonus_paid and not tariff["is_booster"]:
        referrer = db.get(User, beneficiary.referred_by_id)
        if referrer and referrer.id != beneficiary.id and referrer.id != buyer.id:
            _add_bonus(db, beneficiary, 80, "referral_reward", "Реферальный бонус за первую оплату")
            _add_bonus(db, referrer, 80, "referral_reward", f"Реферальный бонус за друга ({beneficiary.name})")
            beneficiary.referral_bonus_paid = True

    from app.npd_finance import ensure_npd_receipt_for_order, format_npd_service_name

    npd_service_name = format_npd_service_name(tariff)
    receipt = {
        "fiscal_mode": "NPD-422FZ-DEMO",
        "is_fiscal_receipt": False,
        "is_npd_receipt": False,
        "receipt_id": f"DEMO-{secrets.randbelow(900000) + 100000}",
        "order_number": order.order_number,
        "item": npd_service_name,
        "amount_rub": order.final_price_rub,
        "payment_method": order.payment_method,
        "tax_system": "НПД (самозанятый, 422-ФЗ — тестовый режим)",
        "issued_at": now.isoformat(),
        "note": (
            "ДЕМО-КВИТАНЦИЯ (тестовый режим, без реального списания). "
            "Электронная квитанция платёжного провайдера НЕ является чеком НПД; "
            "чек формируется отдельно через «Мой налог» или уполномоченного партнёра ФНС."
        ),
    }

    order.status = "paid"
    order.payment_env = "demo"
    order.paid_at = now
    order.subscription_id = sub.id
    order.receipt_demo = receipt
    npd_rec, _ = ensure_npd_receipt_for_order(
        db,
        order,
        event_key=f"demo_confirm:order:{order.id}",
        tariff=tariff,
        is_demo=True,
        payment_env="demo",
    )
    db.commit()
    db.refresh(order)
    return {
        "order": _serialize_order(order),
        "receipt_demo": receipt,
        "npd_receipt": {
            "id": npd_rec.id,
            "event_key": npd_rec.event_key,
            "status": npd_rec.status,
            "service_name": npd_rec.service_name,
            "amount_rub": npd_rec.amount_rub,
        },
    }


@router.get("/api/orders")
def list_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = list(
        db.scalars(
            select(Order)
            .where((Order.buyer_id == user.id) | (Order.beneficiary_id == user.id))
            .order_by(desc(Order.id))
        )
    )
    active_sub = _get_active_subscription(db, user.id)
    return {
        "orders": [_serialize_order(o) for o in orders],
        "active_subscription": _serialize_subscription(active_sub),
    }


@router.post("/api/orders/{order_id}/cancel-renew")
def cancel_order_renew(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден.")
    if order.buyer_id != user.id and order.beneficiary_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа к этому заказу.")
    order.auto_renew = False
    if order.subscription_id:
        sub = db.get(Subscription, order.subscription_id)
        if sub:
            sub.auto_renew = False
    db.commit()
    db.refresh(order)
    return {
        "order": _serialize_order(order),
        "message": "Продление отключено. Следующего списания по этой подписке не будет.",
    }


@router.post("/api/orders/{order_id}/revoke-payment-method")
def revoke_order_payment_method(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.content_governance import log_audit_event

    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден.")
    if order.buyer_id != user.id and order.beneficiary_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа к этому заказу.")
    order.payment_method_revoked = True
    order.auto_renew = False
    if order.subscription_id:
        sub = db.get(Subscription, order.subscription_id)
        if sub:
            sub.auto_renew = False
    log_audit_event(
        db,
        actor_id=user.id,
        object_type="order_payment_method",
        object_id=order.id,
        old_status="saved",
        new_status="revoked",
        reason="Отказ от использования сохранённых реквизитов",
    )
    db.commit()
    db.refresh(order)
    return {
        "order": _serialize_order(order),
        "message": "Сохранённые реквизиты отозваны, автопродление отключено.",
    }


@router.post("/api/billing/payment-event")
def handle_payment_event(
    payload: NpdPaymentEventIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Idempotent provider payment event webhook (demo/admin safe — never duplicates NPD receipt)."""
    from app.npd_finance import (
        apply_order_refund,
        ensure_npd_receipt_for_order,
        normalize_payment_env,
        parse_iso_utc_naive,
    )

    order = db.get(Order, payload.order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден.")
    tariff = TARIFF_MAP.get(order.tariff_code, {"code": order.tariff_code, "duration_days": 30, "is_booster": False})
    eff_env = normalize_payment_env(payload.payment_env, default="production")
    occurred_dt = parse_iso_utc_naive(payload.occurred_at) if payload.occurred_at else None

    if payload.status == "failed":
        if order.status != "paid":
            order.status = "failed"
            order.payment_env = eff_env
            order.payment_webhook_id = payload.event_id
            db.commit()
            db.refresh(order)
        return {
            "ok": True,
            "receipt_created": False,
            "status": order.status,
            "payment_env": order.payment_env,
            "order": _serialize_order(order),
        }

    if payload.status == "refunded":
        ref_info = apply_order_refund(
            db,
            order,
            refund_amount_rub=payload.refund_amount_rub,
            reason=f"Уведомление провайдера о возврате ({payload.event_id})",
            actor_id=_admin.id,
            complete_now=True,
            event_key=f"webhook_refund:{payload.event_id}",
            completed_at=occurred_dt,
        )
        db.commit()
        db.refresh(order)
        return {"ok": True, "order": _serialize_order(order), **ref_info}

    now = occurred_dt or utcnow()
    if order.status != "paid":
        order.status = "paid"
        order.paid_at = now
    order.payment_env = eff_env
    order.payment_webhook_id = payload.event_id
    rec, created = ensure_npd_receipt_for_order(
        db,
        order,
        event_key=f"webhook:{payload.event_id}",
        tariff=tariff,
        is_demo=(eff_env != "production"),
        payment_env=eff_env,
    )
    db.commit()
    db.refresh(order)
    return {
        "ok": True,
        "idempotent_replay": not created,
        "receipt_created": created,
        "payment_env": rec.payment_env,
        "npd_receipt": {
            "id": rec.id,
            "order_id": rec.order_id,
            "event_key": rec.event_key,
            "status": rec.status,
            "service_name": rec.service_name,
            "amount_rub": rec.amount_rub,
            "is_demo": rec.is_demo,
            "payment_env": rec.payment_env,
        },
        "order": _serialize_order(order),
    }


@router.post("/api/orders/{order_id}/charge-renew")
def charge_order_renew(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Explicit guard ensuring disabled auto-renew never triggers a repeat charge (NPD-06)."""
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден.")
    if order.buyer_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа к этому заказу.")
    if not settings.ENABLE_AUTO_RENEW or not order.auto_renew or order.payment_method_revoked:
        raise HTTPException(
            status_code=400,
            detail="Автопродление отключено — повторное списание невозможно. Используйте разовую оплату нового периода.",
        )
    raise HTTPException(
        status_code=501,
        detail="Боевое автосписание не подключено в тестовом контуре.",
    )


@router.post("/api/orders/{order_id}/refund-request")
def request_order_refund(
    order_id: int,
    payload: RefundRequestIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.npd_finance import apply_order_refund

    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден.")
    if order.buyer_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа к этому заказу.")
    if order.status != "paid":
        raise HTTPException(status_code=400, detail="Возврат возможен только по оплаченному заказу.")
    already_refunded = int(order.refund_amount_rub or 0)
    if order.refund_status == "requested" or already_refunded >= int(order.final_price_rub or 0):
        return {
            "order": _serialize_order(order),
            "refund_status": order.refund_status,
            "refund_amount_rub": order.refund_amount_rub,
            "idempotent_replay": True,
        }

    ref_info = apply_order_refund(
        db,
        order,
        refund_amount_rub=payload.refund_amount_rub,
        reason=payload.reason,
        actor_id=user.id,
        complete_now=False,
    )
    if order.subscription_id:
        sub = db.get(Subscription, order.subscription_id)
        if sub:
            sub.auto_renew = False
    ticket_num = _new_ticket_number()
    db.add(Lead(
        ticket_number=ticket_num,
        kind="support",
        name=user.name,
        email="" if user.password_hash == "!social" else user.email,
        topic="refund_request",
        message=f"Запрос возврата ({ref_info['refund_amount_rub']} ₽) по заказу {order.order_number}: {payload.reason}",
        meta={
            "order_id": order.id,
            "order_number": order.order_number,
            "amount_rub": order.final_price_rub,
            "refund_amount_rub": ref_info["refund_amount_rub"],
            "is_full_refund": ref_info["is_full_refund"],
        },
        status="new",
    ))
    db.commit()
    db.refresh(order)
    return {
        "order": _serialize_order(order),
        "refund_status": order.refund_status,
        "refund_amount_rub": ref_info["refund_amount_rub"],
        "is_full_refund": ref_info["is_full_refund"],
        "ticket_number": ticket_num,
        "message": f"Заявка на возврат #{ticket_num} ({ref_info['refund_amount_rub']} ₽) зарегистрирована. Продление отключено.",
    }
