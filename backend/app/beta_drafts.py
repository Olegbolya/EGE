"""Stage the current bank for editorial review in an initialized private beta DB."""
import json
from pathlib import Path
from app.lecture_release import latest_version, sync_segment
from sqlalchemy import select, text
from app import models as m, skill_bank, check_bank
from app.beta import validate_beta_settings
from app.config import settings
from app.content_governance import (
    compute_segment_hash, compute_norm_hash, is_family_withdrawn, register_task_governance,
)
from app.database import SessionLocal
from app.lectures import get_lecture
from app.seed import TOPICS_SEED


UPGRADE = json.loads(Path(__file__).with_name("round4_upgrade.json").read_text())


def stage(db):
    if not settings.BETA_MODE or settings.BETA_LOCAL_TEST or settings.PUBLICATION_MODE != "commercial":
        raise RuntimeError("Only available in the separate strict beta database")
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(84729103)"))
    topics = set(db.scalars(select(m.Topic.id)))
    if not topics.issuperset(t["id"] for t in TOPICS_SEED):
        raise RuntimeError("Initialize the API database before staging")
    hashes = set(db.execute(select(m.Task.template_version, m.Task.norm_hash)))
    refs = set(db.scalars(select(m.ContentItem.ref_key)))
    added = {"tasks": 0, "segments": 0}
    for topic in TOPICS_SEED:
        tid = topic["id"]
        withdrawn = {}
        for bank in (skill_bank, check_bank):
            for row in bank.variants(topic):
                family = row["family_id"]
                if (bank.VERSION, row["norm_hash"]) in hashes:
                    continue
                if family not in withdrawn:
                    withdrawn[family] = is_family_withdrawn(db, tid, family)
                if withdrawn[family]:
                    continue
                row.update(publish_status="blocked", commercial_publish_allowed=False,
                           rights_status="unknown", review_status="draft", external_ai_allowed=False)
                task = m.Task(**row)
                db.add(task)
                db.flush()
                register_task_governance(db, task)
                hashes.add((bank.VERSION, task.norm_hash))
                added["tasks"] += 1
        for segment in get_lecture(tid)["segments"]:
            ref = "lecture_seg:" + segment["id"]
            if ref in refs:
                sid = segment["id"]
                if sid in UPGRADE:
                    previous = latest_version(db, sid)
                    old, new = UPGRADE[sid]
                    if previous and previous.raw_hash == old and not previous.withdrawn:
                        if compute_segment_hash(previous.payload) != old or compute_segment_hash(segment) != new:
                            raise RuntimeError(f"Unexpected lecture source for {sid}")
                        sync_segment(db, sid, None, previous.id, "Обновление лекций, этап 4")
                        added["segments"] += 1
                continue
            item = m.ContentItem(kind="lecture_seg", ref_key=ref, topic_id=tid,
                                 family_id="lecture:" + tid, origin="ai_draft")
            db.add(item)
            db.flush()
            version = m.ContentVersion(item_id=item.id, revision=1, payload=segment,
                                       raw_hash=compute_segment_hash(segment),
                                       norm_hash=compute_norm_hash(segment.get("speech")))
            db.add(version)
            db.flush()
            db.add(m.ContentReview(version_id=version.id))
            refs.add(ref)
            added["segments"] += 1
    db.flush()
    return added


if __name__ == "__main__":
    validate_beta_settings()
    with SessionLocal.begin() as db:
        result = stage(db)
    print(json.dumps(result))
