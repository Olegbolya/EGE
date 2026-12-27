from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import settings
from app.content_governance import log_audit_event
from app.models import (
    ExternalNpdIncome,
    NpdReceipt,
    Order,
    PlatformSetting,
    utcnow,
)

NPD_PAUSE_SETTING_KEY = "payments_paused_npd"
NPD_WARNING_THRESHOLDS: tuple[int, ...] = (70, 80, 90, 95, 100)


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


def set_payments_paused_npd(db: Session, paused: bool, *, actor_id: int | None = None, reason: str | None = None) -> dict[str, Any]:
    row = db.get(PlatformSetting, NPD_PAUSE_SETTING_KEY)
    old_val = bool(row.value.get("paused", False)) if (row and isinstance(row.value, dict)) else False
    payload = {
        "paused": bool(paused),
        "reason": reason or ("Приостановка новых оплат в связи с контролем лимита НПД" if paused else "Приём новых оплат возобновлён"),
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
) -> tuple[NpdReceipt, bool]:
    """Strictly idempotent NPD receipt event: 1 confirmed payment = 1 receipt record."""
    existing = db.scalar(select(NpdReceipt).where(NpdReceipt.order_id == order.id))
    if existing:
        return existing, False
    existing_by_key = db.scalar(select(NpdReceipt).where(NpdReceipt.event_key == event_key))
    if existing_by_key:
        return existing_by_key, False

    receipt = NpdReceipt(
        order_id=order.id,
        event_key=event_key,
        receipt_number=None,
        status="pending_manual_or_partner",
        service_name=format_npd_service_name(tariff),
        amount_rub=int(order.final_price_rub),
        refund_amount_rub=0,
        tax_mode="npd_422fz",
        is_demo=is_demo,
    )
    db.add(receipt)
    db.flush()
    order.npd_receipt_status = receipt.status
    return receipt, True


def apply_order_refund(
    db: Session,
    order: Order,
    *,
    refund_amount_rub: int | None,
    reason: str,
    actor_id: int | None,
    complete_now: bool = False,
) -> dict[str, Any]:
    """Support full and partial refunds while keeping NPD receipt state consistent."""
    paid_amount = int(order.final_price_rub or 0)
    amount = paid_amount if refund_amount_rub is None else max(1, min(paid_amount, int(refund_amount_rub)))
    is_full = amount >= paid_amount
    old_status = order.refund_status or "none"

    order.refund_amount_rub = amount
    order.refund_status = "completed" if complete_now else "requested"
    order.auto_renew = False

    receipt = db.scalar(select(NpdReceipt).where(NpdReceipt.order_id == order.id))
    if receipt:
        receipt.refund_amount_rub = amount
        if complete_now:
            if is_full:
                receipt.status = "cancelled"
                receipt.cancelled_at = utcnow()
            else:
                receipt.status = "corrected"
            order.npd_receipt_status = receipt.status

    log_audit_event(
        db,
        actor_id=actor_id,
        object_type="order_refund",
        object_id=order.id,
        old_status=old_status,
        new_status=order.refund_status,
        reason=reason,
        meta={
            "refund_amount_rub": amount,
            "is_full_refund": is_full,
            "paid_amount_rub": paid_amount,
        },
    )
    return {
        "refund_amount_rub": amount,
        "is_full_refund": is_full,
        "refund_status": order.refund_status,
        "npd_receipt_status": receipt.status if receipt else None,
    }


def build_npd_finance_summary(db: Session, year: int | None = None) -> dict[str, Any]:
    """Build Admin Finance → Самозанятость summary including external NPD incomes and 2.4M limit warnings."""
    now = utcnow()
    eff_year = int(year or now.year)
    eff_month = now.month if eff_year == now.year else 12
    annual_limit = int(settings.NPD_ANNUAL_LIMIT_RUB or 2_400_000)

    paid_orders = list(
        db.scalars(
            select(Order).where(Order.status == "paid").order_by(desc(Order.paid_at), desc(Order.id))
        )
    )
    receipts = list(db.scalars(select(NpdReceipt).order_by(desc(NpdReceipt.id))))
    receipt_by_order = {r.order_id: r for r in receipts}

    ext_rows = list(
        db.scalars(
            select(ExternalNpdIncome)
            .where(ExternalNpdIncome.year == eff_year)
            .order_by(desc(ExternalNpdIncome.month), desc(ExternalNpdIncome.id))
        )
    )

    platform_month = 0
    platform_year = 0
    refunds_year = 0
    payments_year_count = 0
    receipts_issued_count = 0
    payments_without_receipt_count = 0
    receipt_errors_count = 0

    for o in paid_orders:
        dt = o.paid_at or o.created_at
        if dt.year != eff_year:
            continue
        payments_year_count += 1
        amt = int(o.final_price_rub or 0)
        platform_year += amt
        if dt.month == eff_month:
            platform_month += amt
        if o.refund_status in ("completed", "approved") and o.refund_amount_rub:
            refunds_year += int(o.refund_amount_rub)

        rec = receipt_by_order.get(o.id)
        if rec is None:
            payments_without_receipt_count += 1
        else:
            if rec.status == "issued":
                receipts_issued_count += 1
            elif rec.status == "error":
                receipt_errors_count += 1
            elif rec.status == "pending_manual_or_partner":
                payments_without_receipt_count += 1

    external_month = sum(int(e.amount_rub or 0) for e in ext_rows if e.month == eff_month)
    external_year = sum(int(e.amount_rub or 0) for e in ext_rows)

    current_month_income = platform_month + external_month
    calendar_year_income = platform_year + external_year
    net_year_income = max(0, calendar_year_income - refunds_year)
    remaining_limit = max(0, annual_limit - net_year_income)
    limit_used_pct = round((net_year_income / annual_limit) * 100, 2) if annual_limit > 0 else 0.0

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

    return {
        "year": eff_year,
        "month": eff_month,
        "current_month_income_rub": current_month_income,
        "platform_month_income_rub": platform_month,
        "external_month_income_rub": external_month,
        "calendar_year_income_rub": calendar_year_income,
        "platform_year_income_rub": platform_year,
        "external_year_income_rub": external_year,
        "refunds_total_rub": refunds_year,
        "net_year_income_rub": net_year_income,
        "payments_count": payments_year_count,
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
        "external_incomes": [
            {
                "id": e.id,
                "year": e.year,
                "month": e.month,
                "amount_rub": e.amount_rub,
                "description": e.description,
                "created_at": e.created_at.isoformat(),
            }
            for e in ext_rows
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
                "partner_ref": r.partner_ref,
                "error_message": r.error_message,
                "created_at": r.created_at.isoformat(),
            }
            for r in receipts[:50]
        ],
    }
