from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)

_PBKDF2_ITERATIONS = 120_000

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+7|8|7)[\s\-()]*\d{3}[\s\-()]*\d{3}[\s\-()]*\d{2}[\s\-()]*\d{2}(?!\d)")
_TELEGRAM_RE = re.compile(r"(?<!\w)@[a-zA-Z][a-zA-Z0-9_]{4,31}")
_NAME_INTRO_RE = re.compile(r"(?i)(меня\s+зовут)\s+[А-ЯЁA-Z][а-яёa-z]+(?:\s+[А-ЯЁA-Z][а-яёa-z]+)?")
_SCHOOL_RE = re.compile(r"(?i)\b(?:школ[аыеу]|гимнази[яию]|лице[йяю]|сош|мбоу)\s*(?:№\s*)?\d+")


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
    except (ValueError, AttributeError):
        return False
    actual_hex = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(actual_hex, expected_hex)


def create_access_token(user_id: int, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=settings.JWT_EXPIRE_HOURS)).timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Срок действия токена истёк, войдите заново.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный токен авторизации.",
        ) from exc


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if not credentials or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (HTTPException, KeyError, ValueError):
        return None
    return db.get(User, user_id)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется авторизация.",
        )
    payload = decode_access_token(credentials.credentials)
    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Некорректный токен.",
        ) from exc
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден.",
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ только для администратора.",
        )
    return user


def anonymize_text(text: str) -> str:
    """Strip personal data (emails, phone numbers, social handles) before sending to external LLMs."""
    if not text:
        return ""
    cleaned = _EMAIL_RE.sub("[email]", text)
    cleaned = _PHONE_RE.sub("[phone]", cleaned)
    cleaned = _TELEGRAM_RE.sub("[handle]", cleaned)
    cleaned = _NAME_INTRO_RE.sub(r"\1 [name]", cleaned)
    cleaned = _SCHOOL_RE.sub("[school]", cleaned)
    return cleaned


def generate_code(prefix: str = "BS", length: int = 6) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    body = "".join(secrets.choice(alphabet) for _ in range(length))
    return f"{prefix}-{body}"


# ---------------------------------------------------------------------------
# Persistent DB-backed sliding-window rate limiter (multi-worker safe)
# ---------------------------------------------------------------------------
import os
import threading

from sqlalchemy import delete, func, select

from app.database import SessionLocal
from app.models import RateLimitEvent, utcnow

_RL_LOCK = threading.Lock()
_RL_CLEANUP_TICKS = 0


def check_rate_limit(bucket: str, max_calls: int, window_sec: int = 60) -> None:
    """Enforce sliding-window rate limit stored in DB; raises HTTP 429 on overflow."""
    if os.getenv("DISABLE_RATE_LIMIT") == "1":
        return

    global _RL_CLEANUP_TICKS
    should_gc = False
    with _RL_LOCK:
        _RL_CLEANUP_TICKS += 1
        if _RL_CLEANUP_TICKS >= 200:
            _RL_CLEANUP_TICKS = 0
            should_gc = True

    now = utcnow()
    cutoff = now - timedelta(seconds=window_sec)
    bucket_key = bucket[:120]

    with SessionLocal() as db:
        if should_gc:
            db.execute(
                delete(RateLimitEvent).where(
                    RateLimitEvent.created_at < (now - timedelta(hours=1))
                )
            )
        db.execute(
            delete(RateLimitEvent).where(
                RateLimitEvent.bucket == bucket_key,
                RateLimitEvent.created_at < cutoff,
            )
        )
        active_count = db.execute(
            select(func.count(RateLimitEvent.id)).where(
                RateLimitEvent.bucket == bucket_key,
                RateLimitEvent.created_at >= cutoff,
            )
        ).scalar_one()
        if active_count >= max_calls:
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Слишком много запросов подряд — подожди немного и попробуй снова.",
            )
        db.add(RateLimitEvent(bucket=bucket_key, created_at=now))
        db.commit()
