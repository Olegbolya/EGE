#!/usr/bin/env python3
"""Export content-only release evidence from an existing DB; no seeding or approval.

Run from the root with DATABASE_URL provided via the environment. This utility
never imports app.main, never creates tables and never selects participant data.
The output may contain unpublished educational content; keep it private.
"""
from pathlib import Path
import argparse
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))


def build_report(db):
    from collections import Counter
    from sqlalchemy import select
    from app import models as m
    from app.beta_readiness import content_readiness
    from app.content_governance import VALID_CHANNELS, is_task_publishable, compute_segment_hash
    from app.lecture_release import latest_version, version_detail
    from app.lectures import get_lecture
    topics = list(db.scalars(select(m.Topic).order_by(m.Topic.id)))
    tasks = list(db.scalars(select(m.Task).order_by(m.Task.id)))
    segments = []
    for topic in topics:
        for segment in (get_lecture(topic.id) or {}).get('segments', []):
            segments.append(version_detail(db, topic, segment, full=False))
    task_rows = []
    for task in tasks:
        permissions = {}
        for channel in sorted(VALID_CHANNELS):
            ok, reason = is_task_publishable(db, task, mode='commercial', channel=channel)
            permissions[channel] = {'allowed': ok, 'reason': None if ok else reason}
        task_rows.append({'task_id': task.id, 'topic_id': task.topic_id, 'content_version_id': task.content_version_id,
                         'template_version': task.template_version, 'family_id': task.family_id,
                         'difficulty': task.difficulty, 'raw_hash': task.raw_hash,
                         'status': task.publish_status, 'channels': permissions})
    return {'schema_version': 1, 'generated_at_utc': m.utcnow().isoformat() + 'Z',
            'scope': 'database supplied by operator; no learner tables queried',
            'source_lecture_sha256': compute_segment_hash({t.id: get_lecture(t.id) for t in topics}),
            'counts': {'topics': len(topics), 'segments': len(segments), 'tasks': len(tasks),
                       'tasks_by_template': dict(Counter(t.template_version for t in tasks))},
            'readiness': content_readiness(db), 'segments': segments, 'tasks': task_rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--require-ready', action='store_true', help='Exit 2 when the content gate is closed.')
    args = parser.parse_args()
    if not os.environ.get('DATABASE_URL'):
        parser.error('DATABASE_URL must explicitly point to the intended beta database.')
    if args.output.exists():
        parser.error('Output already exists; choose a fresh evidence filename.')
    from app.database import SessionLocal
    with SessionLocal() as db:
        # Enforce read-only transactions where supported, in addition to the allowlisted queries above.
        from sqlalchemy import text
        if db.get_bind().dialect.name == 'postgresql':
            db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY'))
        elif db.get_bind().dialect.name == 'sqlite':
            db.execute(text('PRAGMA query_only=ON'))
        report = build_report(db)
        db.rollback()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
    print(json.dumps({'output': str(args.output), 'counts': report['counts'], 'ready': report['readiness']['ready']}))
    return 2 if args.require_ready and not report['readiness']['ready'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
