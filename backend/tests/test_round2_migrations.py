"""Upgrade the actual prior delivery schema, not today's Base.create_all baseline."""
from contextlib import closing
from pathlib import Path
import sqlite3
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine,inspect


def test_previous_schema_upgrade_preserves_rows_and_is_idempotent(tmp_path):
    path=tmp_path/'old.db'
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript((Path(__file__).parent/'fixtures/schema_0006.sql').read_text())
        db.execute("INSERT INTO mock_exams(id,user_id,subject,exam_type,status,task_ids,time_limit_sec,correct_count,total,primary_score,scaled_score,weak_topic_ids,details,started_at) VALUES (1,77,'math','ege','in_progress','[12,13]',1800,0,2,0,0,'[]','[]','2026-12-01 10:00:00')")
        db.execute("INSERT INTO beta_daily_spend(day,user_id,cohort,reserved_kopeks,calls) VALUES ('2026-12-01',77,'test',120,2)")
        db.commit()
    root=Path(__file__).resolve().parents[1]
    cfg=Config(str(root/'alembic.ini'));cfg.set_main_option('script_location',str(root/'alembic'))
    cfg.set_main_option('sqlalchemy.url','sqlite:///'+str(path))
    command.stamp(cfg,'0006_beta_password_reset')
    command.upgrade(cfg,'head');command.upgrade(cfg,'head')
    engine=create_engine('sqlite:///'+str(path))
    with engine.connect() as conn:
        assert {'answer_draft','draft_revision','issued_snapshots','mode'} <= {c['name'] for c in inspect(conn).get_columns('mock_exams')}
        assert {'llm_reserved_kopeks','tts_reserved_kopeks','llm_calls','tts_calls'} <= {c['name'] for c in inspect(conn).get_columns('beta_daily_spend')}
        assert {'data_erasure_requests','operational_counters'} <= set(inspect(conn).get_table_names())
    with closing(sqlite3.connect(path)) as db, db:
        assert db.execute('SELECT task_ids,answer_draft,draft_revision,issued_snapshots FROM mock_exams WHERE id=1').fetchone()==('[12,13]','{}',0,'[]')
        assert db.execute('SELECT reserved_kopeks,llm_reserved_kopeks,tts_reserved_kopeks FROM beta_daily_spend WHERE user_id=77').fetchone()==(120,0,0)
        assert db.execute('SELECT version_num FROM alembic_version').fetchone()==('0010_cost_categories',)
    with pytest.raises(RuntimeError,match='Restore'):
        command.downgrade(cfg,'0006_beta_password_reset')
    engine.dispose()