"""Read-only, fail-closed checks for the exact four-track closed-beta syllabus."""
from collections import Counter
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app import models as m
from app.config import settings
from app.content_governance import is_task_publishable, lecture_version
from app.lectures import get_lecture
from app.topic_seeds import TOPIC_SEED_PREFIXES

TRACKS = ('ege:math', 'ege:inf', 'oge:math', 'oge:inf')
ASSESSMENT_COUNTS = {1: 4, 2: 3, 3: 2}
EXAM_COUNTS = {'quick': {1: 4, 2: 4, 3: 2}, 'full': {1: 6, 2: 7, 3: 5}}


def expected_track(topic_id: str) -> str:
    parts = topic_id.split('-')
    return 'oge:' + parts[1] if parts[0] == 'oge' else 'ege:' + parts[0]


def content_readiness(db: Session) -> dict:
    from app.routers.exams import _assemble_mock_exam_tasks
    topics = list(db.scalars(select(m.Topic).order_by(m.Topic.id)))
    expected, actual = set(TOPIC_SEED_PREFIXES), {t.id for t in topics}
    tracks = dict(Counter(f'{t.exam_type}:{t.subject}' for t in topics))
    blocked, mismatches = [], []
    tasks = list(db.scalars(select(m.Task).where(m.Task.is_active.is_(True), m.Task.publish_status == 'live')))
    task_map = {}
    for task in tasks:
        task_map.setdefault(task.topic_id, []).append(task)
    for topic in topics:
        track = f'{topic.exam_type}:{topic.subject}'
        if topic.id in expected and track != expected_track(topic.id):
            mismatches.append({'topic_id': topic.id, 'actual': track, 'expected': expected_track(topic.id)})
        segments = (get_lecture(topic.id) or {}).get('segments', [])
        bad = sum(lecture_version(db, seg, 'free_practice') is None for seg in segments)
        audio_bad = sum(lecture_version(db, seg, 'audio') is None for seg in segments) if settings.BETA_TTS_ENABLED else 0
        practice, exams = 0, 0
        checks = {1: 0, 2: 0, 3: 0}
        for task in task_map.get(topic.id, []):
            if is_task_publishable(db, task, mode='commercial', channel='free_practice')[0]:
                practice += 1
            if task.difficulty in checks and is_task_publishable(db, task, mode='commercial', channel='assessment')[0]:
                checks[task.difficulty] += 1
            if is_task_publishable(db, task, mode='commercial', channel='exam')[0]:
                exams += 1
        if not segments or bad or audio_bad or practice < 3 or any(checks[k] < n for k, n in ASSESSMENT_COUNTS.items()) or not exams:
            blocked.append({'topic_id': topic.id, 'segments': len(segments), 'unreleased_segments': bad,
                            'unreleased_audio': audio_bad, 'practice': practice, 'assessment': checks, 'exam': exams})
    exam_reports = []
    # Exercise the actual delivery assembler, not a surrogate "one task per topic" check.
    for track in TRACKS:
        exam_type, subject = track.split(':')
        for mode, counts in EXAM_COUNTS.items():
            try:
                rows, _ = _assemble_mock_exam_tasks(db, subject, exam_type, mode, publication_mode='commercial')
                observed = dict(Counter(t.difficulty for t in rows))
                ready = observed == counts and len({t.id for t in rows}) == sum(counts.values())
                exam_reports.append({'track': track, 'mode': mode, 'ready': ready,
                    'required': counts, 'actual': observed, 'task_ids': [t.id for t in rows],
                    'reason': None if ready else 'Wrong count or duplicate tasks.'})
            except HTTPException as exc:
                exam_reports.append({'track': track, 'mode': mode, 'ready': False,
                    'required': counts, 'actual': {}, 'task_ids': [], 'reason': str(exc.detail)})
    missing, unexpected = sorted(expected - actual), sorted(actual - expected)
    ready = not (blocked or missing or unexpected or mismatches) and all(e['ready'] for e in exam_reports)
    return {'ready': ready, 'strict': True, 'expected_topics': len(expected), 'actual_topics': len(actual),
            'missing_topic_ids': missing, 'unexpected_topic_ids': unexpected, 'track_mismatches': mismatches,
            'tracks': tracks, 'blocked_topics': blocked, 'exams': exam_reports}
