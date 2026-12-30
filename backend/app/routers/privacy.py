"""Member erasure requests and explicit owner execution; never progress-reset aliases."""
from __future__ import annotations
import secrets
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, SecretStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import models as m
from app.beta import cohort
from app.config import settings
from app.database import get_db
from app.privacy import execute_erasure
from app.routers.beta import member, owner
from app.security import verify_password, check_rate_limit

router = APIRouter(tags=["privacy"])


class ErasureRequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: SecretStr = Field(min_length=1, max_length=128)
    confirmation: Literal["DELETE"]


class ErasureExecuteIn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    identity_verified: Literal[True]
    confirmation: Literal["DELETE"]


@router.post("/api/privacy/erasure")
def request_erasure(form: ErasureRequestIn, user: m.User=Depends(member), db: Session=Depends(get_db)):
    if user.role not in {"student", "parent"} or user.is_owner:
        raise HTTPException(403, "Для служебных аккаунтов действует отдельная процедура.")
    check_rate_limit(f"privacy_erasure:{user.id}", 10, 300)
    if not verify_password(form.password.get_secret_value(), user.password_hash):
        raise HTTPException(403, "Пароль не подтверждён.")
    current = db.scalar(select(m.DataErasureRequest).where(m.DataErasureRequest.user_id == user.id))
    if current is None:
        current = m.DataErasureRequest(id=secrets.token_hex(16),user_id=user.id,cohort=cohort())
        from sqlalchemy.exc import IntegrityError
        db.add(current)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            current = db.scalar(select(m.DataErasureRequest).where(m.DataErasureRequest.user_id == user.id))
            if current is None:
                raise HTTPException(409, "Состояние аккаунта изменилось. Обновите страницу.")
    return {"request_id":current.id,"state":current.state,
            "message":"Запрос принят. Владелец проверит личность и выполнит удаление. Это не сброс прогресса."}


@router.get("/api/privacy/erasure")
def erasure_status(user: m.User=Depends(member), db: Session=Depends(get_db)):
    row = db.scalar(select(m.DataErasureRequest).where(m.DataErasureRequest.user_id == user.id))
    return {"request_id":row.id if row else None,"state":row.state if row else "none",
            "technical_backup_retention_days":settings.BETA_BACKUP_RETENTION_DAYS,
            "policy_configured":bool(settings.BETA_ERASURE_POLICY_REF)}


@router.get("/api/beta/erasure-requests")
def erasure_requests(actor: m.User=Depends(owner), db: Session=Depends(get_db)):
    rows = db.scalars(select(m.DataErasureRequest).where(m.DataErasureRequest.cohort == cohort())
                     .order_by(m.DataErasureRequest.requested_at.desc()).limit(200)).all()
    return {"items":[{"id":r.id,"user_id":r.user_id,"state":r.state,"error_code":r.error_code,
                       "requested_at":r.requested_at.isoformat()+"Z", "receipt":r.receipt} for r in rows]}


@router.post("/api/beta/erasure-requests/{request_id}/execute")
def owner_execute_erasure(request_id: str, form: ErasureExecuteIn,
                          actor: m.User=Depends(owner), db: Session=Depends(get_db)):
    row = db.scalar(select(m.DataErasureRequest).where(m.DataErasureRequest.id == request_id,
                    m.DataErasureRequest.cohort == cohort()).with_for_update())
    if row is None:
        raise HTTPException(404, "Запрос не найден в этой группе.")
    return execute_erasure(db, row)
