#!/usr/bin/env python3
"""Safe migration script for Stage 2 governance statuses.

Before downgrading any legacy auto-approved rows (without a real RightsBasis):
- Always take a DB backup first (`scripts/backup_db.sh backup` or `--backup` for SQLite).
- Inspect exact counts with `--dry-run`.
- Only mutate with `--apply`.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select  # noqa: E402

from app.content_governance import (  # noqa: E402
    DEFAULT_PREVIEW_CHANNELS,
    compute_structural_family_id,
    is_valid_agreement_ref,
    map_legacy_origin,
)
from app.database import SessionLocal, engine  # noqa: E402
from app.main import _apply_schema_migrations  # noqa: E402
from app.models import (  # noqa: E402
    AuditEvent,
    ContentPermission,
    ContentRelease,
    ContentReview,
    RightsBasis,
    Task,
)


def _backup_sqlite() -> str | None:
    url = str(engine.url)
    if not url.startswith("sqlite:///"):
        return None
    db_path = Path(url.replace("sqlite:///", "", 1))
    if not db_path.is_file():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    dst = db_path.with_name(f"{db_path.stem}.backup-{stamp}{db_path.suffix}")
    shutil.copy2(db_path, dst)
    return str(dst)


def run_migration(*, apply: bool, do_backup: bool) -> int:
    _apply_schema_migrations(engine)
    if do_backup:
        bkp = _backup_sqlite()
        if bkp:
            print(f"[backup] SQLite backup saved: {bkp}")
        else:
            print("[backup] Non-SQLite DB: run ./scripts/backup_db.sh backup before --apply")

    with SessionLocal() as db:
        fake_bases = [
            b for b in db.scalars(select(RightsBasis))
            if not is_valid_agreement_ref(b.agreement_ref) and b.status in ("approved", "limited")
        ]
        tasks = list(db.scalars(select(Task).order_by(Task.id)))

        to_downgrade_live = []
        to_fix_family = []
        to_fix_license = []
        to_fix_channels = []
        already_verified = []

        for t in tasks:
            has_real_basis = False
            if t.rights_basis_id:
                b = db.get(RightsBasis, t.rights_basis_id)
                if b and b.status in ("approved", "limited") and is_valid_agreement_ref(b.agreement_ref):
                    has_real_basis = True

            if has_real_basis:
                already_verified.append(t.id)
                continue

            if t.publish_status == "live" or t.rights_status in ("approved", "limited") or t.commercial_publish_allowed or t.external_ai_allowed:
                to_downgrade_live.append(t)

            struct_fid = compute_structural_family_id(t.topic_id, t.statement_md)
            if t.family_id != struct_fid:
                to_fix_family.append((t, struct_fid))

            if t.license in ("internal_template", "own"):
                to_fix_license.append(t)

            if "external_ai" in (t.allowed_channels or []) or "paid_practice" in (t.allowed_channels or []):
                to_fix_channels.append(t)

        print("=== Governance Status Migration Summary ===")
        print(f"Mode: {'APPLY' if apply else 'DRY-RUN'}")
        print(f"Total tasks scanned: {len(tasks)}")
        print(f"Tasks with real verified RightsBasis: {len(already_verified)}")
        print(f"Fake/placeholder RightsBasis rows to mark unknown: {len(fake_bases)}")
        print(f"Tasks to downgrade from auto-approved/live -> unknown/draft/staged: {len(to_downgrade_live)}")
        print(f"Tasks to update family_id -> structural hash: {len(to_fix_family)}")
        print(f"Tasks to update license -> unverified: {len(to_fix_license)}")
        print(f"Tasks to strip external_ai/paid_practice channels: {len(to_fix_channels)}")

        if not apply:
            sample = [f"#{t.id}({t.topic_id}: {t.publish_status}/{t.rights_status}/{t.review_status})" for t in to_downgrade_live[:10]]
            if sample:
                print(f"Sample downgrade rows: {', '.join(sample)}")
            print("[dry-run] No database rows were modified.")
            return 0

        for b in fake_bases:
            b.status = "unknown"
            b.reason = "Автоматическое подтверждение INTERNAL-TEMPLATE-2026 снято на этапе 2 (нет реального договора)."
            for p in db.scalars(select(ContentPermission).where(ContentPermission.basis_id == b.id)):
                p.allowed = False
                p.commercial = False

        downgraded_ids: set[int] = set()
        for t in to_downgrade_live:
            downgraded_ids.add(t.id)
            t.origin = map_legacy_origin(t.origin or t.source)
            t.rights_status = "unknown"
            t.review_status = "draft"
            t.subject_review_status = "draft"
            t.editorial_review_status = "draft"
            t.audio_review_status = "draft"
            t.commercial_publish_allowed = False
            t.external_ai_allowed = False
            t.territory = "unknown"
            t.term_type = "unknown"
            t.rights_basis_id = None
            if t.publish_status == "live":
                t.publish_status = "staged" if t.origin == "internal_template" and t.is_active else "blocked"
            if t.publish_status == "staged":
                t.allowed_channels = list(DEFAULT_PREVIEW_CHANNELS)
            else:
                t.allowed_channels = []
                t.is_active = False
            if t.content_version_id:
                for rel in db.scalars(select(ContentRelease).where(ContentRelease.version_id == t.content_version_id, ContentRelease.status == "live")):
                    rel.status = "staged" if t.publish_status == "staged" else "blocked"
                    rel.reason = "Автопубликация снята на этапе 2: требуется реальное основание прав и ревью."
                db.add(ContentReview(
                    version_id=t.content_version_id,
                    subject_status="draft",
                    legal_status="unknown",
                    editorial_status="draft",
                    audio_status="draft",
                    reviewer_id=None,
                    comment="Снято автоподтверждение этапа 1 (INTERNAL-TEMPLATE-2026).",
                ))

        for t, fid in to_fix_family:
            t.family_id = fid
        for t in to_fix_license:
            t.license = "unverified"
        for t in to_fix_channels:
            if t.id not in downgraded_ids:
                t.allowed_channels = [c for c in (t.allowed_channels or []) if c not in ("external_ai", "paid_practice")]

        db.add(AuditEvent(
            actor_id=None,
            object_type="governance_migration",
            object_id="stage2",
            old_status="auto_approved_stage1",
            new_status="unverified_staged_stage2",
            reason="Stage 2 removal of automatic rights/review approval without legal proof.",
            meta={
                "downgraded_tasks": len(to_downgrade_live),
                "downgraded_bases": len(fake_bases),
                "updated_families": len(to_fix_family),
            },
        ))
        db.commit()
        print(f"[apply] Migration committed successfully ({len(to_downgrade_live)} tasks downgraded, {len(fake_bases)} fake bases reset).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 2 governance status migration")
    parser.add_argument("--dry-run", action="store_true", help="Print changes without modifying DB")
    parser.add_argument("--apply", action="store_true", help="Apply migration to DB")
    parser.add_argument("--backup", action="store_true", help="Backup SQLite DB before running")
    args = parser.parse_args()
    if args.apply and args.dry_run:
        print("Pass either --dry-run or --apply, not both.", file=sys.stderr)
        return 2
    return run_migration(apply=bool(args.apply), do_backup=bool(args.backup))


if __name__ == "__main__":
    raise SystemExit(main())
