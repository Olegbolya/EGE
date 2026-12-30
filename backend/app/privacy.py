"""Closed-beta erasure of owned records and managed files, with restore tombstones.

This is application infrastructure, not a declaration that all operator/provider copies
have been removed. Encrypted tombstones live OUTSIDE snapshots until their expiry.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import shutil
from datetime import datetime, timedelta

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException
from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session

from app import models as m
from app.config import settings
from app.database import Base

IDENTITY_KEYS = {"user_id", "child_id", "parent_id", "student_id", "reporter_id", "actor_id", "account_id"}
USER_OBJECTS = {"user", "account", "beta_account", "profile", "parent_consent", "beta_password_reset"}


def ledger_config() -> tuple[Path, Fernet]:
    if not settings.BETA_ERASURE_LEDGER_DIR or not settings.BETA_ERASURE_LEDGER_KEY:
        raise HTTPException(503, "Независимый журнал удаления не настроен. Обратитесь к владельцу.")
    if not 1 <= settings.BETA_BACKUP_RETENTION_DAYS <= 30:
        raise HTTPException(503, "Срок хранения копий должен быть явно настроен (1–30 дней).")
    if not settings.BETA_LOCAL_TEST and not settings.BETA_ERASURE_POLICY_REF.strip():
        raise HTTPException(503, "Владелец ещё не утвердил политику удаления и хранения копий.")
    root = Path(settings.BETA_ERASURE_LEDGER_DIR).absolute()
    media = Path(settings.MEDIA_DIR).absolute()
    if root == media or media in root.parents or any(p.is_symlink() for p in (root, *root.parents)):
        raise HTTPException(503, "Журнал удаления должен находиться вне каталога медиа и резервных копий.")
    try:
        cipher = Fernet(settings.BETA_ERASURE_LEDGER_KEY.encode("ascii"))
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(root, 0o700)
    except (ValueError, UnicodeError, OSError) as exc:
        raise HTTPException(503, "Защищённый журнал удаления недоступен.") from exc
    return root, cipher


def subject_fingerprint(user: m.User) -> str:
    value = f"{user.id}|{user.created_at.isoformat()}|{user.email.lower()}|{user.beta_cohort}".encode()
    return hmac.new(settings.BETA_ERASURE_LEDGER_KEY.encode(), value, hashlib.sha256).hexdigest()


def persist_tombstone(request: m.DataErasureRequest, user: m.User) -> dict:
    root, cipher = ledger_config()
    path = root / (request.id + ".fernet")
    if path.exists():
        try:
            record = json.loads(cipher.decrypt(path.read_bytes()))
        except (InvalidToken, ValueError, OSError) as exc:
            raise HTTPException(503, "Журнал удаления повреждён; выполнение остановлено.") from exc
        if record.get("fingerprint") != subject_fingerprint(user):
            raise HTTPException(409, "Запись удаления не соответствует аккаунту.")
        return record
    expires = m.utcnow() + timedelta(days=settings.BETA_BACKUP_RETENTION_DAYS + 1)
    record = {"schema": 1, "receipt_id": request.id, "user_id": user.id,
              "cohort": user.beta_cohort, "fingerprint": subject_fingerprint(user),
              "created_at": m.utcnow().isoformat(), "expires_at": expires.isoformat()}
    tmp = root / ("." + secrets.token_hex(16) + ".tmp")
    try:
        with tmp.open("xb") as stream:
            os.chmod(tmp, 0o600)
            stream.write(cipher.encrypt(json.dumps(record, sort_keys=True).encode()))
            stream.flush(); os.fsync(stream.fileno())
        os.replace(tmp, path)
        directory_fd = os.open(root, os.O_RDONLY)
        try: os.fsync(directory_fd)
        finally: os.close(directory_fd)
    finally:
        tmp.unlink(missing_ok=True)
    return record


def erase_managed_files(user_id: int, media_dir: str | Path | None = None) -> int:
    media = Path(media_dir or settings.MEDIA_DIR).absolute()
    users = media / "users"
    target = users / str(user_id)
    # Never follow an operator misconfiguration into a different filesystem tree.
    for component in (target, *target.parents):
        if component.is_symlink():
            raise OSError("managed_media_symlink")
    if not target.exists():
        return 0
    if not target.is_dir():
        raise OSError("managed_media_not_directory")
    count = sum(1 for p in target.rglob("*") if p.is_file() or p.is_symlink())
    shutil.rmtree(target)  # unlink symlinks inside the directory; do not follow them.
    return count


def references_subject(value, user_id: int, email: str) -> bool:
    if isinstance(value, dict):
        return any((key in IDENTITY_KEYS and str(item) == str(user_id)) or
                   references_subject(item, user_id, email) for key, item in value.items())
    if isinstance(value, list):
        return any(references_subject(item, user_id, email) for item in value)
    return isinstance(value, str) and email.lower() in value.lower()


def assert_erasable(db: Session, user: m.User):
    if user.is_owner or user.role not in {"student", "parent"}:
        raise HTTPException(409, "Служебные аккаунты удаляются по отдельной процедуре.")
    order = db.scalar(select(m.Order.id).where(or_(m.Order.buyer_id == user.id, m.Order.beneficiary_id == user.id)).limit(1))
    if order is not None:
        raise HTTPException(409, "У аккаунта есть финансовые документы. Нужна отдельная проверка сроков хранения; автоматическое удаление не выполнено.")


def erase_database_records(db: Session, user: m.User) -> dict:
    """Caller controls commit. Deletion is constrained to an explicitly identified account."""
    assert_erasable(db, user)
    uid, email = user.id, user.email.lower()
    counts = {}
    leads = [row for row in db.scalars(select(m.Lead)) if row.email.lower() == email or
             references_subject(row.meta or {}, uid, email)]
    lead_ids = {row.id for row in leads}
    for row in leads: db.delete(row)
    counts["leads"] = len(leads)
    audit = [row for row in db.scalars(select(m.AuditEvent)) if row.actor_id == uid or
             (row.object_type in USER_OBJECTS and row.object_id == str(uid)) or
             (row.object_type == "beta_feedback" and row.object_id in {str(x) for x in lead_ids}) or
             references_subject(row.meta or {}, uid, email) or
             email in (row.reason or "").lower()]
    for row in audit: db.delete(row)
    counts["audit_events"] = len(audit)
    rates = [row for row in db.scalars(select(m.RateLimitEvent))
             if str(uid) in row.bucket.split(":")[1:] or email in row.bucket.lower()]
    for row in rates: db.delete(row)
    counts["rate_limit_events"] = len(rates)
    counts["beta_daily_spend"] = db.execute(delete(m.BetaDailySpend).where(m.BetaDailySpend.user_id == uid)).rowcount
    # Remove invitations and legacy consent records that carry the subject's email,
    # even when the invitation was not redeemed.
    db.execute(delete(m.BetaInvitation).where(or_(m.BetaInvitation.email == email,
               m.BetaInvitation.guardian_email == email, m.BetaInvitation.used_by == uid)))
    db.execute(delete(m.ParentConsentRequest).where(m.ParentConsentRequest.parent_email == email))
    # Deleting a parent does not delete the child's learning data. A minor without
    # the configured representative is suspended until a new relationship is verified.
    suspended = db.execute(update(m.User).where(m.User.beta_guardian_email == email,
        m.User.age_category == "age_14_17").values(is_active=False, parent_stats_enabled=False,
        parent_consent_status="pending", consent_parent=False,
        session_version=m.User.session_version + 1, beta_guardian_email=None)).rowcount
    db.execute(update(m.User).where(m.User.beta_guardian_email == email).values(beta_guardian_email=None))
    db.execute(update(m.User).where(m.User.referred_by_id == uid).values(referred_by_id=None))
    # Cover all direct user-owned rows, including nullable analytics/issue-report FKs.
    # Reversed dependency order keeps this valid when related tables are added later.
    for table in reversed(Base.metadata.sorted_tables):
        if table.name in {"users", "data_erasure_requests", "orders"}:
            continue
        columns = [column for column in table.c if any(fk.target_fullname == "users.id" for fk in column.foreign_keys)]
        if columns:
            count = db.execute(delete(table).where(or_(*(column == uid for column in columns)))).rowcount
            counts[table.name] = counts.get(table.name, 0) + count
    # Non-FK editorial references should never point at a pupil. Clear them without
    # changing content or decisions belonging to other accounts.
    for model, column in ((m.Task,"responsible_id"),(m.ContentItem,"responsible_id"),
                           (m.ContentReview,"reviewer_id"),(m.RightsBasis,"reviewed_by")):
        db.execute(update(model).where(getattr(model,column) == uid).values(**{column:None}))
    db.flush()
    db.execute(delete(m.User).where(m.User.id == uid))
    counts["users"] = 1
    return {"deleted_rows": counts, "related_minor_access_suspended": suspended}


def execute_erasure(db: Session, request: m.DataErasureRequest) -> dict:
    if request.state == "completed":
        return request.receipt or {}
    user = db.get(m.User, request.user_id)
    if user is None:
        raise HTTPException(409, "Аккаунт не найден; проверьте журнал восстановления.")
    assert_erasable(db, user)
    record = persist_tombstone(request, user)  # Durable BEFORE any irreversible deletion.
    user.is_active = False
    user.session_version += 1
    request.state = "processing"
    request.backup_expires_at = datetime.fromisoformat(record["expires_at"])
    db.commit()
    try:
        removed_files = erase_managed_files(user.id)
    except OSError as exc:
        request.state = "files_pending"; request.error_code = "managed_files_unavailable"
        db.commit()
        raise HTTPException(503, "Аккаунт отключён. Файлы удалить не удалось; владелец должен повторить операцию.") from exc
    try:
        result = erase_database_records(db, user)
        request.user_id = None
        request.state = "completed"; request.error_code = None; request.completed_at = m.utcnow()
        request.receipt = {"receipt_id": request.id, "scope": "application_database_and_managed_files",
                           "completed_at": request.completed_at.isoformat()+"Z",
                           "backup_expires_at": request.backup_expires_at.isoformat()+"Z",
                           "managed_files_removed": removed_files, **result,
                           "external_logs_and_provider_copies": "operator_retention_policy_required"}
        db.commit()
        return request.receipt
    except Exception:
        db.rollback()
        request = db.get(m.DataErasureRequest, request.id)
        request.state = "database_pending"; request.error_code = "database_cleanup_failed"
        db.commit()
        raise


def replay_erasure_ledger(db: Session, media_dir: Path) -> dict:
    """Run on a restored, isolated database BEFORE exposing it to any clients."""
    root, cipher = ledger_config()
    erased = skipped = 0
    for path in sorted(root.glob("*.fernet")):
        record = json.loads(cipher.decrypt(path.read_bytes()))  # Invalid key/corruption fails closed.
        user = db.get(m.User, int(record["user_id"]))
        if not user or subject_fingerprint(user) != record["fingerprint"]:
            skipped += 1; continue
        erase_managed_files(user.id, media_dir)
        erase_database_records(db, user)
        receipt = db.get(m.DataErasureRequest, record["receipt_id"])
        if receipt:
            receipt.user_id = None; receipt.state = "completed"; receipt.completed_at = m.utcnow()
            receipt.error_code = None
            receipt.receipt = {"receipt_id": record["receipt_id"], "scope": "restored_application_database_and_managed_files", "replayed_after_restore": True}
        db.commit(); erased += 1
    return {"erased": erased, "not_present_or_different_identity": skipped}
