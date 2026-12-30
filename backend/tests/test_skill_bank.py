from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.content_governance import is_task_publishable
from app.database import Base
from app.helpers import evaluate_task_answer
from app.models import Task, Topic
from app.seed import TOPICS_SEED
from app.skill_bank import seed_skills, variants
from app.tts_service import normalize_speech_text


def test_practice_cardinality_keys_and_rights():
    rows = [Task(**r) for t in TOPICS_SEED for r in variants(t)]
    assert len({r.norm_hash for r in rows}) == len(rows) == 624
    for r in rows:
        assert r.origin == "ai_draft" and r.rights_status == "unknown"
        assert not r.commercial_publish_allowed and not r.external_ai_allowed
        assert r.hints and r.solution_md and not r.kim_number
        assert evaluate_task_answer(r.answer, r)["ok"]
        assert not evaluate_task_answer(str(int(r.answer)+1), r)["ok"]


def test_seed_idempotence_and_scope(monkeypatch):
    monkeypatch.setattr("app.skill_bank.get_publication_mode", lambda: "development")
    engine = create_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            topics = TOPICS_SEED[:1]
            db.add(Topic(**topics[0]))
            db.flush()
            seed_skills(db, topics)
            row = db.scalar(select(Task))
            assert row.content_version_id
            assert is_task_publishable(db, row, channel="free_practice", mode="development")[0]
            for channel in ("assessment", "exam", "external_ai"):
                assert not is_task_publishable(db, row, channel=channel, mode="development")[0]
            assert not is_task_publishable(db, row, channel="free_practice", mode="commercial")[0]
            row.publish_status = "withdrawn"
            db.flush()
            seed_skills(db, topics)
            assert len(list(db.scalars(select(Task)))) == 12
            assert row.publish_status == "withdrawn"
    finally:
        engine.dispose()


def test_oge_stress():
    for mascot in ("pifagor", "bayt"):
        assert normalize_speech_text("ОГЭ, огэ!", mascot) == "о гэ +э, о гэ +э!"
        assert normalize_speech_text("ЕГЭ и ОГЭ", mascot) == "е гэ +э и о гэ +э"
