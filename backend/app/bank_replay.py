"""Read-only inventory. Match content, not ownership. No prompts or personal data in output."""
import json
from collections import Counter

from sqlalchemy import select

from app.database import SessionLocal
from app.generators import generate_task
from app.models import Task
from app.seed import TOPICS_SEED
from app.skill_bank import VERSION, variants


def replay(db):
    skills = {(t["id"], r["seed_value"]): r for t in TOPICS_SEED for r in variants(t)}
    result, old, counts, origins, rights = Counter(), Counter(), Counter(), Counter(), Counter()
    for row in db.scalars(select(Task)):
        if not row.is_active or row.publish_status in {"withdrawn", "blocked"}:
            result["excluded"] += 1
            continue
        origins[row.origin] += 1
        rights[row.rights_status] += 1
        current = row.template_version == VERSION
        bucket = result if current else old
        if row.seed_value is None:
            bucket["no_seed"] += 1
            continue
        try:
            if current:
                item = skills[row.topic_id, row.seed_value]
            elif row.origin == "internal_template":
                item = generate_task(row.topic_id, row.difficulty, seed=row.seed_value)
            else:
                bucket["other_origin"] += 1
                continue
        except (ValueError, KeyError, TypeError, RuntimeError):
            bucket["not_replayable"] += 1
            continue
        if row.statement_md != item["statement_md"] or row.answer != str(item["answer"]):
            bucket["different_prompt_or_key"] += 1
        elif row.solution_md != item["solution_md"] or row.hints != item["hints"]:
            bucket["different_explanation"] += 1
        else:
            bucket["match"] += 1
            if current:
                counts[row.topic_id] += 1
    return dict(excluded=result.pop("excluded", 0), active_origins=dict(origins),
                active_rights=dict(rights), legacy=dict(old), skills=dict(result),
                skills_topics=len(counts), skills_min=min((counts[t["id"]] for t in TOPICS_SEED), default=0))


if __name__ == "__main__":
    with SessionLocal() as db:
        print("bank_replay=" + json.dumps(replay(db), sort_keys=True))
