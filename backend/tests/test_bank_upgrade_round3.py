"""Canonical upgrades preserve history, never inherit grants, fill partial seeds."""
from collections import Counter
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app import check_bank, skill_bank
from app.config import settings
from app.database import Base
from app.models import Task, Topic
from app.seed import TOPICS_SEED
from app.content_governance import is_task_publishable, register_task_governance


@pytest.mark.parametrize('bank,expected', [(skill_bank, 12), (check_bank, 18)])
def test_previous_release_does_not_suppress_unchanged_new_rows(monkeypatch, bank, expected):
    monkeypatch.setattr(settings, 'PUBLICATION_MODE', 'development')
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    seed=bank.seed_skills if bank is skill_bank else bank.seed_checks
    topic=TOPICS_SEED[0]
    with Session(engine) as db:
        db.add(Topic(**topic)); db.flush()
        archived=[]
        for item in bank.variants(topic):
            item['template_version']='archived-upgrade-test'
            row=Task(**item);db.add(row);db.flush();register_task_governance(db,row)
            archived.append((row.id,row.statement_md,row.answer,row.norm_hash))
        seed(db,[topic]);db.commit()
        assert Counter(db.scalars(select(Task.template_version)))=={'archived-upgrade-test':expected,bank.VERSION:expected}
        for identifier,statement,answer,norm_hash in archived:
            row=db.get(Task,identifier)
            assert (row.statement_md,row.answer,row.norm_hash)==(statement,answer,norm_hash)
            assert not is_task_publishable(db,row,channel='free_practice' if bank is skill_bank else 'assessment')[0]
        current=list(db.scalars(select(Task).where(Task.template_version==bank.VERSION)))
        assert all(not row.commercial_publish_allowed and not row.external_ai_allowed for row in current)
        seed(db,[topic]);db.commit()
        assert len(list(db.scalars(select(Task))))==2*expected
    engine.dispose()


@pytest.mark.parametrize('bank,expected', [(skill_bank, 12), (check_bank, 18)])
def test_partial_current_release_is_filled_idempotently(monkeypatch,bank,expected):
    monkeypatch.setattr(settings,'PUBLICATION_MODE','development')
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    seed=bank.seed_skills if bank is skill_bank else bank.seed_checks
    topic=TOPICS_SEED[0]
    with Session(engine) as db:
        db.add(Topic(**topic));db.flush()
        first=Task(**next(bank.variants(topic)));db.add(first);db.flush();register_task_governance(db,first)
        original=first.id
        seed(db,[topic]);db.commit();seed(db,[topic]);db.commit()
        assert len(list(db.scalars(select(Task))))==expected
        assert db.get(Task,original).id==original
    engine.dispose()


@pytest.mark.parametrize('bank', [skill_bank, check_bank])
def test_commercial_mode_does_not_invent_release_content(monkeypatch,bank):
    monkeypatch.setattr(settings,'PUBLICATION_MODE','commercial')
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(Topic(**TOPICS_SEED[0]));db.flush()
        (bank.seed_skills if bank is skill_bank else bank.seed_checks)(db,[TOPICS_SEED[0]])
        assert not list(db.scalars(select(Task)))
    engine.dispose()


def test_bisector_question_distinguishes_lines_from_rays():
    question,answer,solution=check_bank.check('oge-math-3',3,3)
    assert '\u043f\u0440\u044f\u043c\u044b\u0435' in question
    assert '\u0432\u043d\u0443\u0442\u0440\u0435\u043d\u043d\u0438\u0435' in question
    assert answer=='48'


def test_private_staging_keeps_history_and_fills_gaps(monkeypatch):
    from app import beta_drafts
    monkeypatch.setattr(settings, 'BETA_MODE', True)
    monkeypatch.setattr(settings, 'BETA_LOCAL_TEST', False)
    monkeypatch.setattr(settings, 'PUBLICATION_MODE', 'commercial')
    topic = TOPICS_SEED[0]
    monkeypatch.setattr(beta_drafts, 'TOPICS_SEED', [topic])
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(Topic(**topic))
        db.flush()
        item = next(iter(check_bank.variants(topic)))
        db.add(Task(**dict(item, template_version='checks-dec28-v1')))
        db.add(Task(**item))
        db.flush()
        assert beta_drafts.stage(db)['tasks'] == 29
        assert beta_drafts.stage(db) == {'tasks': 0, 'segments': 0}
        rows = list(db.scalars(select(Task)))
        assert len(rows) == 31
        assert sum(t.template_version == check_bank.VERSION for t in rows) == 18
        assert all(t.publish_status != 'live' for t in rows)


def test_beta_lecture_upgrade_requires_known_source_and_resets_review(monkeypatch):
    from app import beta_drafts as drafts
    from app.lecture_release import latest_review, latest_version
    from app.content_governance import compute_segment_hash

    monkeypatch.setattr(settings, 'BETA_MODE', True)
    monkeypatch.setattr(settings, 'BETA_LOCAL_TEST', False)
    monkeypatch.setattr(settings, 'PUBLICATION_MODE', 'commercial')
    topic = TOPICS_SEED[0]
    monkeypatch.setattr(drafts, 'TOPICS_SEED', [topic])
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(Topic(**topic))
        db.flush()
        drafts.stage(db)
        sid = 'math-1-s6'
        old = latest_version(db, sid)
        target = old.raw_hash
        old.payload = dict(old.payload, speech='Предыдущая редакция')
        old.raw_hash = compute_segment_hash(old.payload)
        db.flush()
        assert drafts.stage(db)['segments'] == 0
        monkeypatch.setitem(drafts.UPGRADE, sid, [old.raw_hash, target])
        assert drafts.stage(db)['segments'] == 1
        db.refresh(old)
        new = latest_version(db, sid)
        assert old.withdrawn and new.revision == 2 and new.raw_hash == target
        assert latest_review(db, new.id).legal_status == 'unknown'
        assert drafts.stage(db)['segments'] == 0
    engine.dispose()
