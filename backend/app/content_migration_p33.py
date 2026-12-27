from __future__ import annotations

import argparse
import json
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.content_governance import (
    compute_norm_hash,
    compute_raw_hash,
    log_audit_event,
    register_task_governance,
)
from app.database import SessionLocal
from app.generators import generate_task
from app.models import (
    AssessmentSession,
    Attempt,
    Bookmark,
    ContentRelease,
    ContentVersion,
    MockExam,
    Task,
    TestSubmission,
    utcnow,
)
from app.topic_seeds import TOPIC_SEED_PREFIXES

MIGRATION_VERSION = "p33-cat-d-v1"
NEW_TEMPLATE_VERSION = "v2.1-p33"

LEGACY_CAT_D_PATTERNS: tuple[str, ...] = (
    "автомата продают кофе",
    "кофе закончится",
    "два стрелка независимо",
    "в партии из",
    "фонариков",
    "батареек",
    "билетов",
    "резервуар",
    "стоимость поездки",
    "первый цех производит",
    "лампочек",
    "ручек, из них",
)


def detect_legacy_cat_d(text: str | None) -> list[str]:
    low = str(text or "").lower()
    return [kw for kw in LEGACY_CAT_D_PATTERNS if kw in low]


def _collect_task_history_refs(db: Session, task_ids: set[int]) -> dict[str, Any]:
    if not task_ids:
        return {
            "attempt_counts": {},
            "test_submission_refs": {},
            "assessment_session_refs": {},
            "mock_exam_refs": {},
            "bookmark_refs": {},
        }

    attempt_counts: dict[int, int] = {}
    for tid, cnt in db.execute(
        select(Attempt.task_id, func.count(Attempt.id))
        .where(Attempt.task_id.in_(task_ids))
        .group_by(Attempt.task_id)
    ).all():
        attempt_counts[int(tid)] = int(cnt)

    test_refs: dict[int, int] = {}
    for sub in db.scalars(select(TestSubmission)):
        for item in (sub.details or []):
            if isinstance(item, dict) and item.get("task_id") in task_ids:
                tid = int(item["task_id"])
                test_refs[tid] = test_refs.get(tid, 0) + 1

    assess_refs: dict[int, int] = {}
    for sess in db.scalars(select(AssessmentSession)):
        for raw_tid in (sess.issued_task_ids or []):
            if raw_tid in task_ids:
                tid = int(raw_tid)
                assess_refs[tid] = assess_refs.get(tid, 0) + 1

    exam_refs: dict[int, int] = {}
    for ex in db.scalars(select(MockExam)):
        for raw_tid in (ex.task_ids or []):
            if raw_tid in task_ids:
                tid = int(raw_tid)
                exam_refs[tid] = exam_refs.get(tid, 0) + 1

    bm_refs: dict[int, int] = {}
    str_ids = {str(x) for x in task_ids}
    for bm in db.scalars(select(Bookmark).where(Bookmark.kind == "task", Bookmark.ref_id.in_(str_ids))):
        tid = int(bm.ref_id)
        bm_refs[tid] = bm_refs.get(tid, 0) + 1

    return {
        "attempt_counts": attempt_counts,
        "test_submission_refs": test_refs,
        "assessment_session_refs": assess_refs,
        "mock_exam_refs": exam_refs,
        "bookmark_refs": bm_refs,
    }


def audit_database_tasks(db: Session) -> dict[str, Any]:
    """Read-only full audit of all Task rows in the database."""
    tasks = list(db.scalars(select(Task).order_by(Task.topic_id, Task.difficulty, Task.id)))
    total_attempts = int(db.scalar(select(func.count(Attempt.id))) or 0)
    total_tests = int(db.scalar(select(func.count(TestSubmission.id))) or 0)

    legacy_active: list[Task] = []
    legacy_withdrawn: list[Task] = []
    by_topic_active: dict[str, int] = {}
    by_topic_withdrawn: dict[str, int] = {}
    by_rights: dict[str, int] = {}
    by_publish: dict[str, int] = {}
    manual_review_ids: list[int] = []
    matching_new_count = 0

    for t in tasks:
        rs = t.rights_status or "unknown"
        ps = t.publish_status or "blocked"
        by_rights[rs] = by_rights.get(rs, 0) + 1
        by_publish[ps] = by_publish.get(ps, 0) + 1

        if (t.template_version or "") == NEW_TEMPLATE_VERSION:
            matching_new_count += 1
        if (t.origin or "") in ("legacy_unknown", "third_party", "ai_draft") or (t.source or "") in ("manual", "unknown"):
            manual_review_ids.append(t.id)

        combined_text = f"{t.statement_md or ''}\n{t.solution_md or ''}\n{' '.join(t.hints or [])}"
        hits = detect_legacy_cat_d(combined_text)
        if hits:
            if t.is_active and ps != "withdrawn":
                legacy_active.append(t)
                by_topic_active[t.topic_id] = by_topic_active.get(t.topic_id, 0) + 1
            else:
                legacy_withdrawn.append(t)
                by_topic_withdrawn[t.topic_id] = by_topic_withdrawn.get(t.topic_id, 0) + 1

    flagged_ids = {t.id for t in legacy_active + legacy_withdrawn}
    refs = _collect_task_history_refs(db, flagged_ids)

    flagged_items = []
    for t in legacy_active + legacy_withdrawn:
        combined_text = f"{t.statement_md or ''}\n{t.solution_md or ''}\n{' '.join(t.hints or [])}"
        flagged_items.append({
            "id": t.id,
            "topic_id": t.topic_id,
            "difficulty": t.difficulty,
            "family_id": t.family_id,
            "template_version": t.template_version,
            "content_version_id": t.content_version_id,
            "raw_hash": (t.raw_hash or compute_raw_hash(t.statement_md))[:16],
            "norm_hash": (t.norm_hash or compute_norm_hash(t.statement_md))[:16],
            "source": t.source,
            "rights_status": t.rights_status,
            "publish_status": t.publish_status,
            "is_active": bool(t.is_active),
            "matched_phrases": detect_legacy_cat_d(combined_text),
            "attempts_count": refs["attempt_counts"].get(t.id, 0),
            "test_submission_refs": refs["test_submission_refs"].get(t.id, 0),
            "assessment_session_refs": refs["assessment_session_refs"].get(t.id, 0),
            "mock_exam_refs": refs["mock_exam_refs"].get(t.id, 0),
            "bookmark_refs": refs["bookmark_refs"].get(t.id, 0),
        })

    return {
        "migration_version": MIGRATION_VERSION,
        "total_tasks": len(tasks),
        "active_tasks": sum(1 for t in tasks if t.is_active and t.publish_status != "withdrawn"),
        "withdrawn_tasks": sum(1 for t in tasks if t.publish_status == "withdrawn"),
        "legacy_cat_d_active_count": len(legacy_active),
        "legacy_cat_d_withdrawn_count": len(legacy_withdrawn),
        "legacy_by_topic_active": by_topic_active,
        "legacy_by_topic_withdrawn": by_topic_withdrawn,
        "matching_new_generators_count": matching_new_count,
        "manual_review_needed_count": len(manual_review_ids),
        "by_rights_status": by_rights,
        "by_publish_status": by_publish,
        "total_attempts_in_db": total_attempts,
        "total_test_submissions_in_db": total_tests,
        "flagged_with_history_count": sum(
            1 for x in flagged_items
            if (x["attempts_count"] + x["test_submission_refs"] + x["assessment_session_refs"] + x["mock_exam_refs"] + x["bookmark_refs"]) > 0
        ),
        "flagged_items": flagged_items,
    }


def _generate_clean_replacement(
    topic_id: str,
    difficulty: int,
    *,
    existing_norm_hashes: set[str],
    seed_cursor: int,
) -> tuple[dict[str, Any], int]:
    """Generate a guaranteed clean, non-duplicate replacement task from rewritten Phase 3.2 generators."""
    for attempt in range(200):
        seed = seed_cursor + attempt * 37
        cand = generate_task(topic_id, difficulty, seed=seed)
        stmt = str(cand.get("statement_md") or "")
        sol = str(cand.get("solution_md") or "")
        hints = list(cand.get("hints") or [])
        if detect_legacy_cat_d(f"{stmt}\n{sol}\n{' '.join(hints)}"):
            continue
        nh = compute_norm_hash(stmt)
        if nh in existing_norm_hashes:
            continue
        existing_norm_hashes.add(nh)
        return cand, seed + 1
    raise RuntimeError(f"Could not generate clean replacement for {topic_id} d={difficulty}")


def run_content_migration_p33(
    db: Session,
    *,
    dry_run: bool = True,
    actor_id: int | None = None,
) -> dict[str, Any]:
    """Idempotent, non-destructive migration replacing active legacy Category D tasks with new versions."""
    pre = audit_database_tasks(db)
    attempts_before = pre["total_attempts_in_db"]
    tests_before = pre["total_test_submissions_in_db"]

    active_legacy_rows = [
        t for t in db.scalars(
            select(Task).where(Task.is_active.is_(True), Task.publish_status != "withdrawn")
            .order_by(Task.topic_id, Task.difficulty, Task.id)
        )
        if detect_legacy_cat_d(f"{t.statement_md or ''}\n{t.solution_md or ''}\n{' '.join(t.hints or [])}")
    ]

    buckets: dict[tuple[str, int], list[int]] = {}
    for t in active_legacy_rows:
        buckets.setdefault((t.topic_id, int(t.difficulty)), []).append(t.id)

    planned_replacements = [
        {"topic_id": tid, "difficulty": diff, "count": len(ids), "replaces_task_ids": ids}
        for (tid, diff), ids in sorted(buckets.items())
    ]

    if dry_run:
        return {
            "mode": "dry_run",
            "migration_version": MIGRATION_VERSION,
            "pre_audit": pre,
            "planned_withdraw_count": len(active_legacy_rows),
            "planned_create_count": len(active_legacy_rows),
            "planned_replacements": planned_replacements,
            "applied": False,
        }

    now = utcnow()
    withdrawn_ids: list[int] = []
    created_ids: list[int] = []
    created_version_ids: list[int] = []
    existing_norm_hashes: set[str] = {
        (t.norm_hash or compute_norm_hash(t.statement_md))
        for t in db.scalars(select(Task))
    }

    for t in active_legacy_rows:
        prev_pub = t.publish_status
        t.publish_status = "withdrawn"
        t.is_active = False
        t.allowed_channels = []
        if t.content_version_id:
            cv = db.get(ContentVersion, t.content_version_id)
            if cv:
                cv.withdrawn = True
            for rel in db.scalars(
                select(ContentRelease).where(
                    ContentRelease.version_id == t.content_version_id,
                    ContentRelease.status != "withdrawn",
                )
            ):
                rel.status = "withdrawn"
                rel.revoked_at = now
                rel.reason = f"{MIGRATION_VERSION}: legacy Category D снято с новой выдачи"
        log_audit_event(
            db,
            actor_id=actor_id,
            object_type="task_migration_p33",
            object_id=t.id,
            old_status=prev_pub,
            new_status="withdrawn",
            reason=f"{MIGRATION_VERSION}: старый сюжет Category D снят с новой выдачи (история сохранена)",
        )
        withdrawn_ids.append(t.id)

    for (tid, diff), old_ids in sorted(buckets.items()):
        seed_cursor = int(TOPIC_SEED_PREFIXES.get(tid, 500)) * 1000 + 3300 + diff * 100
        for _ in old_ids:
            item, seed_cursor = _generate_clean_replacement(
                tid,
                diff,
                existing_norm_hashes=existing_norm_hashes,
                seed_cursor=seed_cursor,
            )
            item["template_version"] = NEW_TEMPLATE_VERSION
            item["rights_status"] = "unknown"
            item["publish_status"] = "staged"
            item["is_active"] = True
            item["commercial_publish_allowed"] = False
            item["external_ai_allowed"] = False
            new_t = Task(**item)
            db.add(new_t)
            db.flush()
            register_task_governance(db, new_t, actor_id=actor_id)
            log_audit_event(
                db,
                actor_id=actor_id,
                object_type="task_migration_p33",
                object_id=new_t.id,
                old_status=None,
                new_status="staged",
                reason=f"{MIGRATION_VERSION}: независимая замена для legacy Category D",
                meta={
                    "topic_id": tid,
                    "difficulty": diff,
                    "template_version": NEW_TEMPLATE_VERSION,
                    "replaces_task_ids": old_ids,
                },
            )
            created_ids.append(new_t.id)
            if new_t.content_version_id:
                created_version_ids.append(new_t.content_version_id)

    db.commit()
    post = audit_database_tasks(db)
    assert post["total_attempts_in_db"] == attempts_before, "Attempt history count changed!"
    assert post["total_test_submissions_in_db"] == tests_before, "TestSubmission history count changed!"

    return {
        "mode": "apply",
        "migration_version": MIGRATION_VERSION,
        "applied": True,
        "withdrawn_count": len(withdrawn_ids),
        "withdrawn_task_ids": withdrawn_ids,
        "created_count": len(created_ids),
        "created_task_ids": created_ids,
        "created_version_ids": created_version_ids,
        "attempts_before": attempts_before,
        "attempts_after": post["total_attempts_in_db"],
        "test_submissions_before": tests_before,
        "test_submissions_after": post["total_test_submissions_in_db"],
        "pre_audit": {k: v for k, v in pre.items() if k != "flagged_items"},
        "post_audit": {k: v for k, v in post.items() if k != "flagged_items"},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="LEGAL PHASE 3.3 content migration & audit")
    grp = parser.add_mutually_exclusive_group()
    grp.add_argument("--dry-run", action="store_true", help="Read-only audit & plan (default)")
    grp.add_argument("--apply", action="store_true", help="Apply idempotent versioned migration")
    args = parser.parse_args()

    with SessionLocal() as db:
        result = run_content_migration_p33(db, dry_run=(not args.apply))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
