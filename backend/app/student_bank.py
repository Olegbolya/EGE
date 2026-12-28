"""Student server policy. Technical checks never substitute for a licence."""
from functools import lru_cache
import os

from app.config import settings


def enabled():
    return (os.getenv("STUDENT_BANK_ONLY") == "1"
            and settings.PUBLICATION_MODE.strip().lower() == "development")


def restrict(stmt, channel):
    from app.models import Task
    from app.check_bank import VERSION as checks
    from app.skill_bank import VERSION as practice
    return stmt.where(Task.template_version == (practice if channel == "free_practice" else checks))


FIELDS = ("topic_id", "subject", "exam_type", "family_id", "difficulty", "statement_md",
          "answer", "answer_type", "solution_md", "kim_number", "origin", "norm_hash")


@lru_cache(maxsize=1)
def reference():
    from app.seed import TOPICS_SEED
    from app import skill_bank, check_bank
    return {(r["template_version"], r["topic_id"], r["difficulty"], r["seed_value"]):
            (tuple(r[k] for k in FIELDS), tuple(r["hints"]), tuple(r["allowed_channels"]))
            for topic in TOPICS_SEED for bank in (skill_bank, check_bank) for r in bank.variants(topic)}


def matches(row, channel):
    expected = reference().get((row.template_version, row.topic_id, row.difficulty, row.seed_value))
    return bool(expected and row.content_version_id and not row.answer_spec
                and channel in expected[2] and channel in (row.allowed_channels or [])
                and tuple(getattr(row, k) for k in FIELDS) == expected[0]
                and tuple(row.hints or []) == expected[1])
