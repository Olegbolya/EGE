"""Observed cohort metrics. No names, answers, prompts, IPs or invented drop-off causality."""
from collections import Counter
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import models as m
from app.beta import cohort


def record_event(db: Session, user: m.User, event: str, *, topic=None, exam_type=None, subject=None):
    if user.role != 'student' or user.beta_cohort != cohort():
        return
    meta = {'cohort': cohort()}
    if topic:
        meta.update(topic_id=topic.id, exam_type=topic.exam_type, subject=topic.subject)
    elif exam_type in ('ege', 'oge') and subject in ('math', 'inf'):
        meta.update(exam_type=exam_type, subject=subject)
    db.add(m.AnalyticsEvent(user_id=user.id, event=event, meta=meta))


def funnel(db: Session) -> dict:
    ids = set(db.scalars(select(m.User.id).where(m.User.role == 'student', m.User.beta_cohort == cohort())))
    topics = {t.id: t for t in db.scalars(select(m.Topic))}
    events = list(db.scalars(select(m.AnalyticsEvent).where(m.AnalyticsEvent.user_id.in_(ids))))
    lectures = list(db.scalars(select(m.LectureCompletion).where(m.LectureCompletion.user_id.in_(ids))))
    tests = list(db.scalars(select(m.TestSubmission).where(m.TestSubmission.user_id.in_(ids))))
    attempts = list(db.scalars(select(m.Attempt).where(m.Attempt.user_id.in_(ids))))
    sessions = list(db.scalars(select(m.AssessmentSession).where(m.AssessmentSession.user_id.in_(ids))))
    exams = list(db.scalars(select(m.MockExam).where(m.MockExam.user_id.in_(ids))))
    feedback = [row for row in db.scalars(select(m.Lead).where(m.Lead.kind == 'beta_feedback'))
                if (row.meta or {}).get('user_id') in ids and (row.meta or {}).get('cohort') == cohort()]
    def belongs(row, exam, subj):
        topic = topics.get(row.topic_id)
        return topic and topic.exam_type == exam and topic.subject == subj
    def event_track(row, exam, subj):
        meta = row.meta or {}
        subjects = meta.get('subjects') if isinstance(meta.get('subjects'), list) else []
        return meta.get('exam_type') == exam and (meta.get('subject') == subj or subj in subjects)
    def costs(rows):
        reservations = [row for row in rows if row.event == 'cost_reserved'
                        and (row.meta or {}).get('source') == 'server_budget_v1'
                        and type((row.meta or {}).get('reserved_kopeks')) is int
                        and (row.meta or {})['reserved_kopeks'] >= 0]
        return {kind + '_reserved_kopeks': sum(int((r.meta or {}).get('reserved_kopeks', 0))
                    for r in reservations if (r.meta or {}).get('kind') == kind)
                for kind in ('llm', 'tts', 'unspecified')}
    tracks = []
    for exam, subj in [('ege','math'), ('ege','inf'), ('oge','math'), ('oge','inf')]:
        ev = [row for row in events if event_track(row, exam, subj)]
        lc = [row for row in lectures if belongs(row, exam, subj)]
        ts = [row for row in tests if belongs(row, exam, subj)]
        ats = [row for row in attempts if belongs(row, exam, subj)]
        ass = [row for row in sessions if belongs(row, exam, subj)]
        mocks = [row for row in exams if row.exam_type == exam and row.subject == subj]
        feed = [row for row in feedback if (row.meta or {}).get('topic_id') in topics
                and topics[row.meta['topic_id']].exam_type == exam and topics[row.meta['topic_id']].subject == subj]
        latest = {}
        def stage(uid, at, name):
            if uid not in latest or latest[uid][0] <= at:
                latest[uid] = (at, name)
        for row in ev:
            if row.event in {'diagnostic_open','diagnostic_complete','lecture_open'}:
                stage(row.user_id, row.created_at, row.event)
        for row in lc: stage(row.user_id, row.completed_at, 'lecture_complete')
        for row in ats: stage(row.user_id, row.created_at, 'practice')
        for row in ass: stage(row.user_id, row.finished_at or row.created_at,
                              row.scope + ('_complete' if row.state == 'finished' else '_open'))
        for row in mocks: stage(row.user_id, row.finished_at or row.started_at, 'mock_' + row.status)
        opened = {(r.user_id, (r.meta or {}).get('topic_id')) for r in ev if r.event == 'lecture_open'}
        completed = {(r.user_id, r.topic_id) for r in lc}
        tracks.append({'track': exam+'-'+subj, 'exam_type': exam, 'subject': subj,
            'active_students': len(latest),
            'diagnostics_opened': sum(r.event == 'diagnostic_open' for r in ev),
            'diagnostics_completed': sum(r.event == 'diagnostic_complete' for r in ev),
            'lectures_opened_unique': len(opened), 'lectures_completed': len(lc),
            'lectures_open_without_completion': len(opened-completed),
            'practice_attempts': len(ats), 'incorrect_attempts': sum(not r.correct for r in ats),
            'controls_started': sum(r.scope == 'control_test' for r in ass),
            'controls_completed': sum(r.scope == 'control_test' and r.state == 'finished' for r in ass),
            'reviews_completed': sum(r.scope == 'spaced_review' and r.state == 'finished' for r in ass),
            'tests_passed': sum(r.graded and r.passed for r in ts),
            'mocks_started': len(mocks), 'mocks_finished': sum(r.status == 'finished' for r in mocks),
            'mocks_open': sum(r.status == 'in_progress' for r in mocks),
            'feedback_total': len(feed), 'lecture_unclear': sum(r.event == 'lecture_unclear' for r in ev),
            'last_observed_stage': dict(Counter(stage_name for _, stage_name in latest.values())),
            **costs(ev)})
    unassigned = [row for row in events if not any(event_track(row, ex, sub) for ex in ('ege','oge') for sub in ('math','inf'))]
    return {'cohort': cohort(), 'landing_views': 0, 'orders_paid': 0, 'students_total': len(ids),
        'diagnostic_complete': sum(r.event == 'diagnostic_complete' for r in events),
        'lectures_completed': len(lectures), 'tests_passed': sum(r.graded and r.passed for r in tests),
        'mock_exams_finished': sum(r.status == 'finished' for r in exams), 'feedback_total': len(feedback),
        'tracks': tracks, 'unassigned_events': len(unassigned), 'unassigned_costs': costs(unassigned),
        'costs': costs(events), 'period': 'all_retained_history', 'staff_excluded': True,
        'cost_kind': 'upper_bound_reservation_not_invoice',
        'dropoff_kind': 'last_observed_stage_not_confirmed_abandonment'}
