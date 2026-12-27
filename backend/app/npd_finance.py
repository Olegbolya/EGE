from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import settings
from app.content_governance import log_audit_event
from app.models import (
    ExternalNpdIncome,
    NpdReceipt,
    Order,
    OrderRefund,
    PlatformSetting,
    utcnow,
)

NPD_PAUSE_SETTING_KEY = "payments_paused_npd"
NPD_WARNING_THRESHOLDS: tuple[int, ...] = (70, 80, 90, 95, 100)
MSK_TZ = timezone(timedelta(hours=3))
VALID_PAYMENT_ENVS: tuple[str, ...] = ("demo", "sandbox", "production")
OFFICIAL_FNS_DISCLAIMER = (
    "Внутренний расчёт платформы носит справочный характер и НЕ является официальными данными "
    "ФНС России или сервиса «Мой налог»."
)


def to_msk(dt: datetime | None) -> datetime:
    """Convert naive-UTC or tz-aware datetime to Europe/Moscow (UTC+3)."""
    if dt is None:
        return datetime.now(MSK_TZ)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc).astimezone(MSK_TZ)
    return dt.astimezone(MSK_TZ)


def parse_iso_utc_naive(raw: str | None) -> datetime | None:
    if not raw:
        return None
    s = str(raw).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def normalize_payment_env(raw: str | None, *, default: str = "demo") -> str:
    val = str(raw or default).strip().lower()
    return val if val in VALID_PAYMENT_ENVS else default


def format_npd_service_name(tariff: dict[str, Any]) -> str:
    """Truthful service description matching actual NPD software-information access service."""
    code = str(tariff.get("code") or "")
    days = int(tariff.get("duration_days") or 0)
    if tariff.get("is_booster") or code == "booster":
        return "Предоставление расширенного доступа к функциональным возможностям сервиса «без Шпор»"
    if days > 0:
        return f"Предоставление доступа к сервису «без Шпор» на {days} календарных дней"
    return "Предоставление доступа к программно-информационному сервису «без Шпор»"


def is_payments_paused_npd(db: Session) -> bool:
    if settings.PAYMENTS_PAUSED_NPD_LIMIT:
        return True
    row = db.get(PlatformSetting, NPD_PAUSE_SETTING_KEY)
    if row and isinstance(row.value, dict):
        return bool(row.value.get("paused", False))
    return False


def set_payments_paused_npd(
    db: Session,
    paused: bool,
    *,
    actor_id: int | None = None,
    reason: str | None = None,
) -> dict[str, Any]:
    row = db.get(PlatformSetting, NPD_PAUSE_SETTING_KEY)
    old_val = bool(row.value.get("paused", False)) if (row and isinstance(row.value, dict)) else False
    payload = {
        "paused": bool(paused),
        "reason": reason or (
            "Приостановка новых оплат в связи с контролем лимита НПД"
            if paused
            else "Приём новых оплат возобновлён"
        ),
        "updated_by": actor_id,
    }
    if row:
        row.value = payload
        row.updated_at = utcnow()
    else:
        db.add(PlatformSetting(key=NPD_PAUSE_SETTING_KEY, value=payload, updated_at=utcnow()))
    log_audit_event(
        db,
        actor_id=actor_id,
        object_type="npd_payments_pause",
        object_id=NPD_PAUSE_SETTING_KEY,
        old_status="paused" if old_val else "active",
        new_status="paused" if paused else "active",
        reason=payload["reason"],
    )
    return payload


def ensure_npd_receipt_for_order(
    db: Session,
    order: Order,
    *,
    event_key: str,
    tariff: dict[str, Any],
    is_demo: bool = True,
    payment_env: str | None = None,
) -> tuple[NpdReceipt, bool]:
    """Strictly idempotent NPD receipt event: 1 confirmed payment = 1 receipt record."""
    existing = db.scalar(select(NpdReceipt).where(NpdReceipt.order_id == order.id))
    if existing:
        return existing, False
    existing_by_key = db.scalar(select(NpdReceipt).where(NpdReceipt.event_key == event_key))
    if existing_by_key:
        return existing_by_key, False

    eff_env = normalize_payment_env(payment_env or getattr(order, "payment_env", None), default="demo" if is_demo else "production")
    eff_demo = eff_env != "production"

    receipt = NpdReceipt(
        order_id=order.id,
        event_key=event_key,
        receipt_number=None,
        status="pending_manual_or_partner",
        service_name=format_npd_service_name(tariff),
        amount_rub=int(order.final_price_rub),
        refund_amount_rub=0,
        tax_mode="npd_422fz",
        is_demo=eff_demo,
        payment_env=eff_env,
    )
    db.add(receipt)
    db.flush()
    order.payment_env = eff_env
    order.npd_receipt_status = receipt.status
    return receipt, True


def _recompute_order_refund_totals(db: Session, order: Order, *, effective_at: datetime | None = None) -> tuple[int, int, bool]:
    rows = list(db.scalars(select(OrderRefund).where(OrderRefund.order_id == order.id)))
    completed_sum = sum(int(r.amount_rub or 0) for r in rows if r.status == "completed")
    pending_sum = sum(int(r.amount_rub or 0) for r in rows if r.status in ("requested", "approved"))
    paid_amount = int(order.final_price_rub or 0)
    total_effective = completed_sum + pending_sum
    is_full = completed_sum >= paid_amount and paid_amount > 0

    if completed_sum > 0:
        order.refund_amount_rub = completed_sum
        order.refund_status = "completed"
    elif pending_sum > 0:
        order.refund_amount_rub = pending_sum
        order.refund_status = "requested"
    else:
        order.refund_amount_rub = 0
        order.refund_status = None

    receipt = db.scalar(select(NpdReceipt).where(NpdReceipt.order_id == order.id))
    if receipt:
        receipt.refund_amount_rub = completed_sum if completed_sum > 0 else 0
        if completed_sum >= paid_amount and paid_amount > 0:
            receipt.status = "cancelled"
            receipt.cancelled_at = effective_at or receipt.cancelled_at or utcnow()
            order.npd_receipt_status = receipt.status
        elif completed_sum > 0:
            receipt.status = "corrected"
            receipt.cancelled_at = None
            order.npd_receipt_status = receipt.status
        elif receipt.status in ("cancelled", "corrected"):
            receipt.status = "issued" if receipt.issued_at else "pending_manual_or_partner"
            receipt.cancelled_at = None
            order.npd_receipt_status = receipt.status
    return completed_sum, total_effective, is_full


NPD_STATUS_LOST_KEY = "npd_status_lost"


def get_npd_status_lost_info(db: Session) -> dict[str, Any]:
    row = db.get(PlatformSetting, NPD_STATUS_LOST_KEY)
    if row and isinstance(row.value, dict):
        return {
            "lost": bool(row.value.get("lost", False)),
            "year": row.value.get("year"),
            "reason": row.value.get("reason"),
            "recorded_at": row.value.get("recorded_at"),
            "manual_restore_required": True,
        }
    return {"lost": False, "year": None, "reason": None, "recorded_at": None, "manual_restore_required": True}


def set_npd_status_lost(
    db: Session,
    lost: bool,
    *,
    year: int | None = None,
    actor_id: int | None = None,
    reason: str | None = None,
) -> dict[str, Any]:
    row = db.get(PlatformSetting, NPD_STATUS_LOST_KEY)
    old_lost = bool(row.value.get("lost", False)) if (row and isinstance(row.value, dict)) else False
    payload = {
        "lost": bool(lost),
        "year": year,
        "reason": reason or ("Превышен годовой лимит НПД — право на НПД считается утраченным до ручного подтверждения статуса." if lost else "Ручной пересмотр статуса НПД администратором."),
        "recorded_at": utcnow().isoformat(),
        "updated_by": actor_id,
        "manual_restore_required": True,
    }
    if row:
        row.value = payload
        row.updated_at = utcnow()
    else:
        db.add(PlatformSetting(key=NPD_STATUS_LOST_KEY, value=payload, updated_at=utcnow()))
    log_audit_event(
        db,
        actor_id=actor_id,
        object_type="npd_status_lost",
        object_id=NPD_STATUS_LOST_KEY,
        old_status="lost" if old_lost else "active",
        new_status="lost" if lost else "active",
        reason=payload["reason"],
    )
    return payload


def cancel_order_refund(
    db: Session,
    refund_id: int,
    *,
    actor_id: int | None = None,
    reason: str = "Отмена возврата администратором",
) -> dict[str, Any] | None:
    """Cancel a refund entry, recompute order & receipt state, and restore original-period NPD income."""
    row = db.get(OrderRefund, refund_id)
    if not row:
        return None
    order = db.get(Order, row.order_id)
    if not order:
        return None
    old_st = row.status
    row.status = "cancelled"
    completed_sum, _, is_full = _recompute_order_refund_totals(db, order)
    receipt = db.scalar(select(NpdReceipt).where(NpdReceipt.order_id == order.id))
    orig_msk = to_msk(order.paid_at or order.created_at)
    log_audit_event(
        db,
        actor_id=actor_id,
        object_type="order_refund",
        object_id=order.id,
        old_status=old_st,
        new_status="cancelled",
        reason=reason,
        meta={"refund_id": row.id, "amount_rub": int(row.amount_rub or 0), "total_refunded_rub": completed_sum},
    )
    return {
        "refund_id": row.id,
        "order_id": order.id,
        "refund_status": row.status,
        "order_refund_status": order.refund_status,
        "total_refunded_rub": completed_sum,
        "is_full_refund": is_full,
        "npd_receipt_status": receipt.status if receipt else None,
        "original_payment_year": orig_msk.year,
        "original_payment_month": orig_msk.month,
    }


def apply_order_refund(
    db: Session,
    order: Order,
    *,
    refund_amount_rub: int | None,
    reason: str,
    actor_id: int | None,
    complete_now: bool = False,
    event_key: str | None = None,
    completed_at: datetime | None = None,
) -> dict[str, Any]:
    """Support single, multiple partial, full-after-partial, and cross-year refunds via OrderRefund ledger."""
    if event_key:
        existing = db.scalar(select(OrderRefund).where(OrderRefund.event_key == event_key))
        if existing:
            completed_sum, _, is_full = _recompute_order_refund_totals(db, order)
            receipt = db.scalar(select(NpdReceipt).where(NpdReceipt.order_id == order.id))
            return {
                "refund_id": existing.id,
                "refund_amount_rub": int(existing.amount_rub),
                "total_refunded_rub": completed_sum,
                "remaining_refundable_rub": max(0, int(order.final_price_rub or 0) - completed_sum),
                "is_full_refund": is_full,
                "refund_status": order.refund_status,
                "npd_receipt_status": receipt.status if receipt else None,
                "idempotent_replay": True,
            }

    paid_amount = int(order.final_price_rub or 0)
    existing_rows = list(db.scalars(select(OrderRefund).where(OrderRefund.order_id == order.id)))
    completed_before = sum(int(r.amount_rub or 0) for r in existing_rows if r.status == "completed")
    pending_rows = [r for r in existing_rows if r.status in ("requested", "approved")]
    eff_env = normalize_payment_env(getattr(order, "payment_env", "demo"), default="demo")
    eff_dt = completed_at or utcnow()
    old_status = order.refund_status or "none"

    # If completing an existing pending refund request without requesting an extra amount
    if complete_now and pending_rows and refund_amount_rub is None:
        target = pending_rows[0]
        target.status = "completed"
        target.completed_at = eff_dt
        target.reason = reason or target.reason
        last_amount = int(target.amount_rub)
        refund_row = target
    elif complete_now and pending_rows and refund_amount_rub is not None and int(refund_amount_rub) == int(pending_rows[0].amount_rub):
        target = pending_rows[0]
        target.status = "completed"
        target.completed_at = eff_dt
        target.reason = reason or target.reason
        last_amount = int(target.amount_rub)
        refund_row = target
    else:
        remaining = max(0, paid_amount - completed_before)
        if remaining <= 0:
            receipt = db.scalar(select(NpdReceipt).where(NpdReceipt.order_id == order.id))
            return {
                "refund_id": None,
                "refund_amount_rub": 0,
                "total_refunded_rub": completed_before,
                "remaining_refundable_rub": 0,
                "is_full_refund": True,
                "refund_status": order.refund_status or "completed",
                "npd_receipt_status": receipt.status if receipt else None,
                "idempotent_replay": True,
            }
        amount = remaining if refund_amount_rub is None else max(1, min(remaining, int(refund_amount_rub)))
        last_amount = amount
        # Cancel stale pending row if admin completes a custom override amount
        if complete_now and pending_rows:
            for pr in pending_rows:
                pr.status = "rejected"
        refund_row = OrderRefund(
            order_id=order.id,
            event_key=event_key,
            amount_rub=amount,
            status="completed" if complete_now else "requested",
            reason=reason,
            payment_env=eff_env,
            actor_id=actor_id,
            completed_at=eff_dt if complete_now else None,
        )
        db.add(refund_row)
        db.flush()

    order.auto_renew = False
    completed_sum, _, is_full = _recompute_order_refund_totals(db, order, effective_at=eff_dt)
    receipt = db.scalar(select(NpdReceipt).where(NpdReceipt.order_id == order.id))
    remaining_after = max(0, paid_amount - completed_sum)

    log_audit_event(
        db,
        actor_id=actor_id,
        object_type="order_refund",
        object_id=order.id,
        old_status=old_status,
        new_status=order.refund_status,
        reason=reason,
        meta={
            "refund_id": refund_row.id,
            "refund_amount_rub": last_amount,
            "total_refunded_rub": completed_sum,
            "remaining_refundable_rub": remaining_after,
            "is_full_refund": is_full,
            "paid_amount_rub": paid_amount,
            "payment_env": eff_env,
            "completed_at_msk": to_msk(eff_dt).isoformat(),
        },
    )
    return {
        "refund_id": refund_row.id,
        "refund_amount_rub": last_amount,
        "total_refunded_rub": completed_sum,
        "remaining_refundable_rub": remaining_after,
        "is_full_refund": is_full,
        "refund_status": order.refund_status,
        "npd_receipt_status": receipt.status if receipt else None,
        "idempotent_replay": False,
    }


def _env_bucket_summary(orders: list[Order], refunds: list[OrderRefund], ext_rows: list[ExternalNpdIncome], env: str, eff_year: int) -> dict[str, Any]:
    paid_env = [o for o in orders if o.status == "paid" and normalize_payment_env(getattr(o, "payment_env", "demo")) == env and to_msk(o.paid_at or o.created_at).year == eff_year]
    failed_env = [o for o in orders if o.status == "failed" and normalize_payment_env(getattr(o, "payment_env", "demo")) == env and to_msk(o.created_at).year == eff_year]
    ref_env = [r for r in refunds if r.status == "completed" and normalize_payment_env(getattr(r, "payment_env", "demo")) == env and to_msk(r.completed_at or r.created_at).year == eff_year]
    ext_env = [e for e in ext_rows if normalize_payment_env(getattr(e, "payment_env", "production"), default="production") == env and e.year == eff_year]
    gross = sum(int(o.final_price_rub or 0) for o in paid_env)
    ref_sum = sum(int(r.amount_rub or 0) for r in ref_env)
    ext_sum = sum(int(e.amount_rub or 0) for e in ext_env)
    return {
        "payment_env": env,
        "payments_count": len(paid_env),
        "failed_payments_count": len(failed_env),
        "gross_income_rub": gross,
        "refunds_total_rub": ref_sum,
        "external_income_rub": ext_sum,
        "net_income_rub": max(0, gross - ref_sum + ext_sum),
    }


def build_npd_finance_summary(db: Session, year: int | None = None, month: int | None = None) -> dict[str, Any]:
    """Build Admin Finance → Самозанятость summary strictly isolating production from demo/sandbox.

    All calendar year/month bucketing uses Europe/Moscow (UTC+3).
    """
    now_msk = to_msk(utcnow())
    eff_year = int(year or now_msk.year)
    eff_month = int(month) if month is not None else (now_msk.month if eff_year == now_msk.year else 12)
    annual_limit = int(settings.NPD_ANNUAL_LIMIT_RUB or 2_400_000)

    all_orders = list(db.scalars(select(Order).order_by(desc(Order.paid_at), desc(Order.id))))
    order_by_id = {o.id: o for o in all_orders}
    all_refunds = list(db.scalars(select(OrderRefund).order_by(desc(OrderRefund.completed_at), desc(OrderRefund.id))))
    receipts = list(db.scalars(select(NpdReceipt).order_by(desc(NpdReceipt.id))))
    receipt_by_order = {r.order_id: r for r in receipts}
    all_ext_rows = list(
        db.scalars(select(ExternalNpdIncome).order_by(desc(ExternalNpdIncome.month), desc(ExternalNpdIncome.id)))
    )

    platform_month = 0
    platform_year = 0
    refunds_year = 0
    refunds_month = 0
    cross_year_refunds_rub = 0
    payments_year_count = 0
    failed_payments_count = 0
    receipts_issued_count = 0
    payments_without_receipt_count = 0
    receipt_errors_count = 0

    for o in all_orders:
        env = normalize_payment_env(getattr(o, "payment_env", "demo"), default="demo")
        if env != "production":
            continue
        dt_msk = to_msk(o.paid_at or o.created_at)
        if o.status == "failed":
            if to_msk(o.created_at).year == eff_year:
                failed_payments_count += 1
            continue
        if o.status != "paid":
            continue
        if dt_msk.year != eff_year:
            continue
        payments_year_count += 1
        amt = int(o.final_price_rub or 0)
        platform_year += amt
        if dt_msk.month == eff_month:
            platform_month += amt

        rec = receipt_by_order.get(o.id)
        if rec is None:
            payments_without_receipt_count += 1
        elif rec.status == "issued":
            receipts_issued_count += 1
        elif rec.status == "error":
            receipt_errors_count += 1
        elif rec.status == "pending_manual_or_partner":
            payments_without_receipt_count += 1

    # Separate Cash Flow (actual cash movement date) vs NPD Income (422-ФЗ ст. 8 ч. 3: original payment tax period!)
    cash_month_outflow = 0
    cash_year_outflow = 0
    cross_year_refund_outflows = 0

    npd_month_refund_adj = 0
    npd_year_refund_adj = 0
    subsequent_period_refund_adj = 0

    for r in all_refunds:
        if r.status != "completed":
            continue
        if normalize_payment_env(getattr(r, "payment_env", "demo"), default="demo") != "production":
            continue
        r_amt = int(r.amount_rub or 0)
        r_msk = to_msk(r.completed_at or r.created_at)
        parent_order = order_by_id.get(r.order_id)
        orig_msk = to_msk(parent_order.paid_at or parent_order.created_at) if parent_order else r_msk

        # Cash Flow: attributed to actual refund completion date (Europe/Moscow)
        if r_msk.year == eff_year:
            cash_year_outflow += r_amt
            if r_msk.month == eff_month:
                cash_month_outflow += r_amt
            if orig_msk.year < eff_year:
                cross_year_refund_outflows += r_amt

        # NPD Income (422-ФЗ, ст. 8, ч. 3): reduces income of the ORIGINAL payment tax period!
        if orig_msk.year == eff_year:
            npd_year_refund_adj += r_amt
            if orig_msk.month == eff_month:
                npd_month_refund_adj += r_amt
            if (r_msk.year, r_msk.month) > (orig_msk.year, orig_msk.month):
                subsequent_period_refund_adj += r_amt

    prod_ext_rows = [
        e for e in all_ext_rows
        if e.year == eff_year and normalize_payment_env(getattr(e, "payment_env", "production"), default="production") == "production"
    ]
    external_month = sum(int(e.amount_rub or 0) for e in prod_ext_rows if e.month == eff_month)
    external_year = sum(int(e.amount_rub or 0) for e in prod_ext_rows)

    current_month_income = max(0, platform_month - npd_month_refund_adj + external_month)
    calendar_year_income = platform_year + external_year
    net_year_income = max(0, calendar_year_income - npd_year_refund_adj)
    remaining_limit = max(0, annual_limit - net_year_income)
    limit_used_pct = round((net_year_income / annual_limit) * 100, 2) if annual_limit > 0 else 0.0

    # NEVER automatically clear npd_status_lost when a later refund brings internal net income back under limit!
    lost_info = get_npd_status_lost_info(db)
    if net_year_income > annual_limit and not lost_info["lost"]:
        lost_info = set_npd_status_lost(
            db,
            True,
            year=eff_year,
            reason=f"Превышение годового лимита НПД ({net_year_income} > {annual_limit} ₽). Требуется ручная проверка статуса в ФНС.",
        )
        db.commit()

    triggered_thresholds = [th for th in NPD_WARNING_THRESHOLDS if limit_used_pct >= th]
    limit_warnings = [
        {
            "threshold_pct": th,
            "severity": "critical" if th >= 95 else ("high" if th >= 90 else "warning"),
            "message": (
                f"Достигнуто {th}% годового лимита НПД ({annual_limit:,} ₽). Рекомендуется приостановить новые оплаты."
                if th >= 100
                else f"Приближение к годовому лимиту НПД: превышен порог {th}% ({net_year_income:,} / {annual_limit:,} ₽)."
            ).replace(",", " "),
        }
        for th in triggered_thresholds
    ]
    if lost_info.get("lost"):
        limit_warnings.insert(0, {
            "threshold_pct": 100,
            "severity": "critical",
            "message": (
                "Зафиксирована утрата права на применение НПД. Автоматическое восстановление статуса "
                "при возвратах запрещено — требуется ручное подтверждение после проверки в ФНС."
            ),
        })

    demo_summary = _env_bucket_summary(all_orders, all_refunds, all_ext_rows, "demo", eff_year)
    sandbox_summary = _env_bucket_summary(all_orders, all_refunds, all_ext_rows, "sandbox", eff_year)

    cash_flow_block = {
        "month_inflow_rub": platform_month + external_month,
        "month_outflow_rub": cash_month_outflow,
        "month_net_rub": (platform_month + external_month) - cash_month_outflow,
        "year_inflow_rub": calendar_year_income,
        "year_outflow_rub": cash_year_outflow,
        "year_net_rub": calendar_year_income - cash_year_outflow,
        "cross_year_refund_outflows_rub": cross_year_refund_outflows,
    }
    npd_income_block = {
        "legal_basis": "Федеральный закон № 422-ФЗ, статья 8, часть 3",
        "month_gross_rub": platform_month + external_month,
        "month_refund_adjustments_rub": npd_month_refund_adj,
        "month_net_rub": current_month_income,
        "year_gross_rub": calendar_year_income,
        "year_refund_adjustments_rub": npd_year_refund_adj,
        "subsequent_period_refund_adjustments_rub": subsequent_period_refund_adj,
        "year_net_rub": net_year_income,
    }

    return {
        "environment_scope": "production_only",
        "timezone": "Europe/Moscow (UTC+3)",
        "npd_refund_legal_basis": "422-ФЗ, ст. 8, ч. 3",
        "official_fns_disclaimer": OFFICIAL_FNS_DISCLAIMER,
        "year": eff_year,
        "month": eff_month,
        "current_month_income_rub": current_month_income,
        "platform_month_income_rub": platform_month,
        "external_month_income_rub": external_month,
        "calendar_year_income_rub": calendar_year_income,
        "platform_year_income_rub": platform_year,
        "external_year_income_rub": external_year,
        "refunds_total_rub": npd_year_refund_adj,
        "refunds_month_rub": npd_month_refund_adj,
        "cross_year_refunds_rub": cross_year_refund_outflows,
        "net_year_income_rub": net_year_income,
        "cash_flow": cash_flow_block,
        "npd_income": npd_income_block,
        "npd_status_lost": bool(lost_info.get("lost", False)),
        "npd_status_lost_info": lost_info,
        "payments_count": payments_year_count,
        "failed_payments_count": failed_payments_count,
        "receipts_issued_count": receipts_issued_count,
        "payments_without_receipt_count": payments_without_receipt_count,
        "receipt_errors_count": receipt_errors_count,
        "npd_annual_limit_rub": annual_limit,
        "remaining_limit_rub": remaining_limit,
        "limit_used_pct": limit_used_pct,
        "triggered_thresholds": triggered_thresholds,
        "limit_warnings": limit_warnings,
        "payments_paused_npd": is_payments_paused_npd(db),
        "auto_renew_enabled": bool(settings.ENABLE_AUTO_RENEW),
        "demo_summary": demo_summary,
        "sandbox_summary": sandbox_summary,
        "external_incomes": [
            {
                "id": e.id,
                "year": e.year,
                "month": e.month,
                "amount_rub": e.amount_rub,
                "description": e.description,
                "payment_env": normalize_payment_env(getattr(e, "payment_env", "production"), default="production"),
                "created_at": e.created_at.isoformat(),
            }
            for e in prod_ext_rows
        ],
        "recent_receipts": [
            {
                "id": r.id,
                "order_id": r.order_id,
                "event_key": r.event_key,
                "receipt_number": r.receipt_number,
                "status": r.status,
                "service_name": r.service_name,
                "amount_rub": r.amount_rub,
                "refund_amount_rub": r.refund_amount_rub,
                "is_demo": r.is_demo,
                "payment_env": normalize_payment_env(getattr(r, "payment_env", "demo"), default="demo"),
                "partner_ref": r.partner_ref,
                "error_message": r.error_message,
                "created_at": r.created_at.isoformat(),
            }
            for r in receipts[:50]
        ],
    }
