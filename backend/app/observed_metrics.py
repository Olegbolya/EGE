"""Observed educational metrics, never reconstructed forecasts or official grades."""
from datetime import datetime, timedelta, timezone
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Attempt, Topic, TestSubmission, User


def naive_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value


def training_accuracy(db: Session, user: User) -> dict[str, int | None]:
    rows = list(db.execute(select(Topic.subject, Attempt.correct).join(
        Attempt, Attempt.topic_id == Topic.id).where(
            Attempt.user_id == user.id, Topic.exam_type == (user.exam_type or 'ege'))))
    return {subject: round(100 * sum(bool(correct) for subj, correct in rows if subj == subject)
                          / sum(subj == subject for subj, _ in rows))
            if any(subj == subject for subj, _ in rows) else None
            for subject in ('math', 'inf')}


def weekly_observations(db: Session, user: User, now: datetime) -> list[dict[str, Any]]:
    """Four disjoint UTC windows, newest includes today. Missing data stays null."""
    now = naive_utc(now)
    end = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    start = end - timedelta(days=28)
    topics = {t.id: t for t in db.scalars(select(Topic).where(Topic.exam_type == (user.exam_type or 'ege')))}
    attempts = [a for a in db.scalars(select(Attempt).where(
        Attempt.user_id == user.id, Attempt.created_at >= start, Attempt.created_at <= now))
        if a.topic_id in topics]
    tests = [t for t in db.scalars(select(TestSubmission).where(
        TestSubmission.user_id == user.id, TestSubmission.created_at >= start,
        TestSubmission.created_at <= now, TestSubmission.graded.is_(True)))
        if t.topic_id in topics]
    result = []
    for i in range(4):
        lo, hi = start + timedelta(days=i * 7), start + timedelta(days=(i + 1) * 7)
        subset = [a for a in attempts if lo <= naive_utc(a.created_at) < hi]
        ok = sum(bool(a.correct) for a in subset)
        item = {'label': f'{lo:%d.%m}–{hi - timedelta(days=1):%d.%m}',
                'start_at': lo.isoformat() + 'Z', 'end_at': hi.isoformat() + 'Z',
                'attempts': len(subset), 'correct': ok,
                'accuracy_pct': round(ok / len(subset) * 100) if subset else None,
                'tests_passed': sum(t.passed for t in tests if lo <= naive_utc(t.created_at) < hi),
                'score_kind': 'training_percent', 'source': 'observed_attempts'}
        for subject in ('math', 'inf'):
            subj = [a for a in subset if topics[a.topic_id].subject == subject]
            item['score_' + subject] = round(100 * sum(a.correct for a in subj) / len(subj)) if subj else None
            item['attempts_' + subject] = len(subj)
        result.append(item)
    return result
