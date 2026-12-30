"""Durable, ownership-checked mock exam state. No answer keys leave this module."""
from __future__ import annotations

import hashlib
import json
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.content_governance import is_task_publishable, preview_leaf_versions
from app.helpers import effective_answer_type
from app.models import MockExam, Task, Topic, User, utcnow


def task_snapshot(task: Task) -> dict:
    # Include every field that can change grading, not only the displayed statement.
    payload = {key: getattr(task, key, None) for key in (
        "id", "topic_id", "statement_md", "answer", "answer_type", "answer_spec",
        "solution_md", "content_version_id", "difficulty", "kim_number",
    )}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                      separators=(",", ":")).encode()).hexdigest()
    return {"id": task.id, "digest": digest}


def owned_exam(db: Session, exam_id: int, user: User) -> MockExam:
    exam = db.scalar(select(MockExam).where(MockExam.id == exam_id, MockExam.user_id == user.id))
    if exam is None:
        # Do not reveal whether someone else's exam exists.
        raise HTTPException(404, "Пробный экзамен не найден.")
    return exam


def exam_clock(exam: MockExam) -> dict:
    now = utcnow()
    deadline = exam.started_at + timedelta(seconds=exam.time_limit_sec)
    elapsed = max(0, int((now - exam.started_at).total_seconds()))
    return {"server_now": now.isoformat() + "Z", "deadline_at": deadline.isoformat() + "Z",
            "elapsed_sec": min(elapsed, exam.time_limit_sec),
            "remaining_sec": max(0, exam.time_limit_sec - elapsed),
            "expired": now >= deadline}


def current_tasks(db: Session, exam: MockExam) -> list[Task]:
    snapshots = {x.get("id"): x.get("digest") for x in (exam.issued_snapshots or [])}
    if not snapshots or len(snapshots) != len(exam.task_ids or []):
        raise HTTPException(409, "Старая попытка не содержит версий заданий. Завершите её без оценки и начните новую.")
    rows = list(db.scalars(select(Task).where(Task.id.in_(exam.task_ids))))
    by_id = {task.id: task for task in rows}
    roots = preview_leaf_versions(db, rows)
    tasks = []
    for task_id in exam.task_ids:
        task = by_id.get(task_id)
        if (task is None or not is_task_publishable(db, task, channel="exam", _clean_roots=roots)[0]
                or snapshots.get(task_id) != task_snapshot(task)["digest"]):
            raise HTTPException(409, "Набор обновился или отозван. Завершите попытку без оценки и начните новую.")
        tasks.append(task)
    return tasks


def public_exam(db: Session, exam: MockExam) -> dict:
    if exam.status != "in_progress":
        raise HTTPException(409, "Попытка уже завершена. Результат доступен в истории.")
    tasks = current_tasks(db, exam)
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    return {
        "exam_id": exam.id, "subject": exam.subject, "exam_type": exam.exam_type,
        "mode": exam.mode, "status": exam.status, "score_kind": "training_percent",
        "skill_matrix_version": "2026-v2", "covered_topics_count": len({t.topic_id for t in tasks}),
        "time_limit_sec": exam.time_limit_sec, "started_at": exam.started_at.isoformat() + "Z",
        "draft_revision": exam.draft_revision, "answers": exam.answer_draft or {},
        **exam_clock(exam),
        "tasks": [{"id": t.id, "topic_id": t.topic_id,
                   "topic_title": topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id,
                   "kim_number": t.kim_number, "difficulty": t.difficulty,
                   "answer_type": effective_answer_type(t), "content_version_id": t.content_version_id,
                   "statement_md": t.statement_md} for t in tasks],
    }


def checked_answers(exam: MockExam, answers) -> dict[str, str]:
    result = {}
    allowed = set(exam.task_ids or [])
    for answer in answers:
        if answer.task_id not in allowed or str(answer.task_id) in result:
            raise HTTPException(422, "Ответ относится к чужому заданию или повторяется.")
        if len(answer.answer) > 2000:
            raise HTTPException(422, "Ответ слишком длинный.")
        result[str(answer.task_id)] = answer.answer.strip()
    return result


def save_draft(db: Session, exam: MockExam, answers, expected_revision: int) -> dict:
    if exam.status != "in_progress":
        raise HTTPException(409, "Попытка уже завершена.")
    current_tasks(db, exam)
    values = checked_answers(exam, answers)
    if exam_clock(exam)["expired"]:
        raise HTTPException(409, "Время вышло. Будут проверены только ответы, сохранённые до окончания времени.")
    result = db.execute(update(MockExam).where(
        MockExam.id == exam.id, MockExam.user_id == exam.user_id,
        MockExam.status == "in_progress", MockExam.draft_revision == expected_revision,
    ).values(answer_draft=values, draft_revision=MockExam.draft_revision + 1)
      .execution_options(synchronize_session=False))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Ответы изменены в другой вкладке. Загрузите сохранённую версию.")
    # A writer may have waited for a lock across the deadline.
    if exam_clock(exam)["expired"]:
        db.rollback()
        raise HTTPException(409, "Время вышло. Изменения не приняты.")
    db.commit()
    db.refresh(exam)
    return {"exam_id": exam.id, "draft_revision": exam.draft_revision, "saved": True, **exam_clock(exam)}
