"""Query budget is a regression bound, not a production latency claim."""
from collections import Counter
from itertools import product
import pytest
from fastapi import HTTPException
from sqlalchemy import event, select
from app import models as m
from app.config import settings
from app.content_governance import preview_leaf_versions, is_task_publishable
from app.routers.exams import _assemble_mock_exam_tasks
from test_exam_resume import bank


@pytest.mark.parametrize('subject,exam_type,mode',list(product(('math','inf'),('ege','oge'),('quick','full'))))
def test_assembly_has_constant_queries_without_weakening_selection(bank,monkeypatch,subject,exam_type,mode):
    monkeypatch.setattr(settings,'PUBLICATION_MODE','development')
    statements=[]
    with bank() as db:
        engine=db.get_bind()
        def count(conn,cursor,statement,parameters,context,executemany):
            if statement.lstrip().upper().startswith('SELECT'):statements.append(statement)
        event.listen(engine,'before_cursor_execute',count)
        try:items,topics=_assemble_mock_exam_tasks(db,subject,exam_type,mode)
        finally:event.remove(engine,'before_cursor_execute',count)
        assert len(statements)<=3,(len(statements),statements)
        assert len(items)==(18 if mode=='full' else 10)
        assert len(set(t.id for t in items))==len(items)
        assert Counter(t.difficulty for t in items)==({1:6,2:7,3:5} if mode=='full' else {1:4,2:4,3:2})
        assert len({t.topic_id for t in items})==min(len(topics),len(items))
        assert all(is_task_publishable(db,t,channel='exam')[0] for t in items)


def test_roots_do_not_cache_withdrawal_or_missing_dependencies(bank,monkeypatch):
    monkeypatch.setattr(settings,'PUBLICATION_MODE','development')
    with bank() as db:
        tasks,_=_assemble_mock_exam_tasks(db,'math','ege')
        task=tasks[0];version=db.get(m.ContentVersion,task.content_version_id)
        old_deps=version.declared_dependencies
        assert version.id in preview_leaf_versions(db,tasks)
        try:
            version.withdrawn=True;db.flush()
            assert version.id not in preview_leaf_versions(db,tasks)
            assert not is_task_publishable(db,task,channel='exam',_clean_roots=preview_leaf_versions(db,tasks))[0]
            version.withdrawn=False;version.declared_dependencies=['nonexistent:round3'];db.flush()
            assert version.id not in preview_leaf_versions(db,tasks)
            assert not is_task_publishable(db,task,channel='exam',_clean_roots=preview_leaf_versions(db,tasks))[0]
        finally:
            version.withdrawn=False;version.declared_dependencies=old_deps;db.commit()


def test_dependency_root_never_takes_fast_path(bank,monkeypatch):
    monkeypatch.setattr(settings,'PUBLICATION_MODE','development')
    with bank() as db:
        tasks,_=_assemble_mock_exam_tasks(db,'inf','ege')
        root=db.get(m.ContentVersion,tasks[0].content_version_id)
        component=db.get(m.ContentVersion,tasks[1].content_version_id)
        dep=m.ContentDependency(version_id=root.id,component_version_id=component.id)
        db.add(dep);component.withdrawn=True;db.flush()
        try:
            roots=preview_leaf_versions(db,tasks)
            assert root.id not in roots and component.id not in roots
            assert not is_task_publishable(db,tasks[0],channel='exam',_clean_roots=roots)[0]
            items,_=_assemble_mock_exam_tasks(db,'inf','ege')
            assert tasks[0].id not in {t.id for t in items}
        finally:
            db.delete(dep);component.withdrawn=False;db.commit()


def test_explicit_development_argument_cannot_bypass_strict_release(bank,monkeypatch):
    monkeypatch.setattr(settings,'PUBLICATION_MODE','commercial')
    with bank() as db:
        with pytest.raises(HTTPException) as exc:
            _assemble_mock_exam_tasks(db,'math','ege',publication_mode='development')
        assert exc.value.status_code==409
