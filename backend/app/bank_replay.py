"""Read-only inventory. Match content, not ownership. No prompts or personal data in output."""
import hashlib
import json
import random
from functools import lru_cache
from collections import Counter

from sqlalchemy import select

from app.bank_history import BEFORE_AUDIT_27
from app.database import SessionLocal
from app.generators import generate_task, _dispatch_generate
from app.generators_subfamilies import SUBFAMILY_GENERATORS, CONTROL_EXTRA_FAMILIES
from app.topic_seeds import TOPIC_SEED_PREFIXES
from app.models import Task
from app.seed import TOPICS_SEED
from app.skill_bank import VERSION, variants


def _signature(item):
    return (item["statement_md"], str(item["answer"]), item["solution_md"], tuple(item["hints"]))


@lru_cache(maxsize=180)
def _candidates(tid, diff):
    # Earlier versions did not draw the subfamily selector before dispatch.
    prefixes = {TOPIC_SEED_PREFIXES[tid]}
    if tid in ("inf-1", "inf-2"):
        prefixes.add({"inf-1": 103, "inf-2": 104}[tid])
    found = set()
    for prefix in prefixes:
        for i in range(1, 33):
            seed = prefix * 1000 + diff * 100 + i
            found.add(_signature(_dispatch_generate(tid, diff, random.Random(seed))))
            found.add(_signature(generate_task(tid, diff, seed)))
    return found


def _classify(row):
    target = row.statement_md, row.answer, row.solution_md, tuple(row.hints or [])
    if row.seed_value is None:
        candidates = _candidates(row.topic_id, row.difficulty)
    else:
        rng = random.Random(row.seed_value)
        pair = row.topic_id, row.difficulty
        sub = SUBFAMILY_GENERATORS.get(pair)
        raw = sub(rng) if sub and rng.randint(0, 1) else _dispatch_generate(*pair, rng)
        candidates = {_signature(raw)}
        if pair in CONTROL_EXTRA_FAMILIES:
            candidates.add(_signature(CONTROL_EXTRA_FAMILIES[pair](rng)))
    if target in candidates:
        return "full_content"
    fingerprint = hashlib.sha256(json.dumps(target, ensure_ascii=False).encode()).hexdigest()
    historic = BEFORE_AUDIT_27.get(fingerprint)
    if historic and historic[:2] == (row.topic_id, row.difficulty):
        return "historic_full_content"
    if any(t[:2] == target[:2] for t in candidates):
        return "prompt_and_key"
    if any(t[0] == target[0] for t in candidates):
        return "key_conflict"
    return "unmatched"


def replay(db):
    from app.check_bank import VERSION as check_version
    from app.student_bank import matches
    checks = Counter()
    skills = {(t["id"], r["seed_value"]): r for t in TOPICS_SEED for r in variants(t)}
    result, old, counts, origins, rights = Counter(), Counter(), Counter(), Counter(), Counter()
    comparison = Counter()
    unresolved = Counter()
    for row in db.scalars(select(Task)):
        if not row.is_active or row.publish_status in {"withdrawn", "blocked"}:
            result["excluded"] += 1
            continue
        origins[row.origin] += 1
        rights[row.rights_status] += 1
        if row.template_version == check_version:
            checks["match" if matches(row, "assessment") else "mismatch"] += 1
            continue
        current = row.template_version == VERSION
        bucket = result if current else old
        if not current and row.origin == "internal_template":
            try:
                status = _classify(row)
            except (KeyError, ValueError, TypeError, RuntimeError, ArithmeticError):
                status = "not_replayable"
            comparison[("missing_" if row.seed_value is None else "saved_") + status] += 1
            if status not in ("full_content", "historic_full_content", "prompt_and_key"):
                unresolved[row.topic_id] += 1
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
    return dict(checks=dict(checks), comparison=dict(comparison), unresolved=dict(unresolved),
                excluded=result.pop("excluded", 0), active_origins=dict(origins),
                active_rights=dict(rights), legacy=dict(old), skills=dict(result),
                skills_topics=len(counts), skills_min=min((counts[t["id"]] for t in TOPICS_SEED), default=0))


if __name__ == "__main__":
    with SessionLocal() as db:
        print("bank_replay=" + json.dumps(replay(db), sort_keys=True))
