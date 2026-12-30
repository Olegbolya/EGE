"""Version-bound lecture editorial workflow. No automatic legal approvals.

The repository is the source of lecture text. Synchronizing creates a draft of
exactly the JSON served by get_lecture; decisions never migrate to a new version.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import difflib
import hashlib
import json
import re

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models as m
from app.config import settings
from app.content_governance import (
    VALID_CHANNELS, compute_segment_hash, is_version_publishable,
    log_audit_event, released, withdraw_version_cascade,
)
from app.lectures import get_lecture

REVIEW_FIELDS = ('subject_status', 'editorial_status', 'legal_status', 'audio_status')


def current_segment(db: Session, segment_id: str) -> tuple[m.Topic, dict]:
    # IDs come from the server's canonical bank, never from an arbitrary client payload.
    for topic in db.scalars(select(m.Topic).order_by(m.Topic.id)):
        for segment in (get_lecture(topic.id) or {}).get('segments', []):
            if segment.get('id') == segment_id:
                return topic, segment
    raise HTTPException(404, 'Lecture segment not found.')


def latest_version(db: Session, segment_id: str) -> m.ContentVersion | None:
    return db.scalar(select(m.ContentVersion).join(m.ContentItem).where(
        m.ContentItem.kind == 'lecture_seg',
        m.ContentItem.ref_key == 'lecture_seg:' + segment_id,
    ).order_by(m.ContentVersion.revision.desc(), m.ContentVersion.id.desc()).limit(1))


def checked_version(db: Session, version_id: int, *, allow_stale=False) -> tuple[m.ContentVersion, m.ContentItem]:
    version = db.scalar(select(m.ContentVersion).where(m.ContentVersion.id == version_id).with_for_update())
    item = db.get(m.ContentItem, version.item_id) if version else None
    if not item or item.kind != 'lecture_seg':
        raise HTTPException(404, 'Lecture version not found.')
    if not allow_stale:
        _, segment = current_segment(db, item.ref_key.removeprefix('lecture_seg:'))
        latest = latest_version(db, segment['id'])
        if version.withdrawn:
            raise HTTPException(409, 'Withdrawn versions cannot be approved or republished.')
        if not latest or latest.id != version.id or version.payload != segment:
            raise HTTPException(409, 'The source or revision changed. Synchronize and review the new version.')
    return version, item


def latest_review(db: Session, version_id: int) -> m.ContentReview | None:
    return db.scalar(select(m.ContentReview).where(m.ContentReview.version_id == version_id)
                     .order_by(m.ContentReview.id.desc()).limit(1))


def append_review(db: Session, version_id: int, actor_id: int | None, reason: str, **changes) -> m.ContentReview:
    previous = latest_review(db, version_id)
    values = {key: getattr(previous, key) if previous else ('unknown' if key == 'legal_status' else 'draft')
              for key in REVIEW_FIELDS}
    values.update(changes)
    row = m.ContentReview(version_id=version_id, reviewer_id=actor_id, comment=reason, **values)
    db.add(row)
    db.flush()
    return row


def invalidate_audio_cache() -> dict:
    """Conservative invalidation: shared TTS cache has no version ownership index.

    This is derived data, not attempts or source material. Do not follow symlinks.
    Delivery authorization is rechecked even when deleting a file fails.
    """
    root = Path(settings.MEDIA_DIR) / 'tts'
    count, failed = 0, 0
    if root.is_symlink():
        return {'removed': 0, 'failed': 1}
    if not root.is_dir():
        return {'removed': 0, 'failed': 0}
    try:
        paths = list(root.iterdir())
    except OSError:
        return {'removed': 0, 'failed': 1}
    for path in paths:
        if re.fullmatch(r'[0-9a-f]{64}(?:\.[0-9a-f]+)?\.(?:mp3|json)(?:\.tmp)?', path.name):
            try:
                if path.is_file() or path.is_symlink():
                    path.unlink()
                    count += 1
            except OSError:
                failed += 1
    return {'removed': count, 'failed': failed}


def stop_releases(db: Session, version_id: int, reason: str, *, channel: str | None = None):
    query = select(m.ContentRelease).where(m.ContentRelease.version_id == version_id,
                                         m.ContentRelease.status == 'live')
    if channel:
        query = query.where(m.ContentRelease.channel == channel)
    for row in db.scalars(query):
        row.status = 'withdrawn'
        row.revoked_at = m.utcnow()
        row.reason = reason


def sync_segment(db: Session, segment_id: str, actor_id: int | None, expected_version_id: int | None, reason: str) -> m.ContentVersion:
    topic, segment = current_segment(db, segment_id)
    db.execute(select(m.Topic.id).where(m.Topic.id == topic.id).with_for_update()).first()
    previous = latest_version(db, segment_id)
    if (previous.id if previous else None) != expected_version_id:
        raise HTTPException(409, 'A newer revision exists. Reload the review queue.')
    if previous and previous.payload == segment:
        if previous.withdrawn:
            raise HTTPException(409, 'Unchanged withdrawn source cannot be resurrected. Revise the source first.')
        return previous
    item = db.get(m.ContentItem, previous.item_id) if previous else None
    if item is None:
        item = m.ContentItem(kind='lecture_seg', ref_key='lecture_seg:' + segment_id,
                             topic_id=topic.id, family_id='lecture:' + topic.id,
                             origin='ai_assisted', responsible_id=actor_id)
        db.add(item)
        db.flush()
    if previous:
        # Superseding a source invalidates every release and dependent material.
        withdraw_version_cascade(db, previous.id, actor_id=actor_id, reason='Superseded: ' + reason)
    version = m.ContentVersion(item_id=item.id, revision=(previous.revision + 1 if previous else 1),
                               payload=deepcopy(segment), raw_hash=compute_segment_hash(segment),
                               norm_hash=compute_segment_hash(segment),
                               declared_dependencies=deepcopy(previous.declared_dependencies or []) if previous else [],
                               withdrawn=False)
    db.add(version)
    db.flush()
    # A revision must not silently erase the known source dependency graph.
    # Removing a dependency requires a separate, reviewed source-graph change.
    if previous:
        for dependency in db.scalars(select(m.ContentDependency).where(m.ContentDependency.version_id == previous.id)):
            db.add(m.ContentDependency(version_id=version.id, component_version_id=dependency.component_version_id,
                                       relation=dependency.relation, required=dependency.required))
    append_review(db, version.id, actor_id, reason)
    log_audit_event(db, actor_id=actor_id, object_type='lecture_version', object_id=version.id,
                    old_status=None, new_status='draft', reason=reason,
                    meta={'segment_id': segment_id, 'revision': version.revision,
                          'payload_sha256': compute_segment_hash(segment),
                          'supersedes': previous.id if previous else None})
    return version


def version_detail(db: Session, topic: m.Topic, segment: dict, *, full=True) -> dict:
    version = latest_version(db, segment['id'])
    review = latest_review(db, version.id) if version else None
    matches = bool(version and version.payload == segment)
    channels = {}
    for channel in sorted(VALID_CHANNELS):
        ok, reason = is_version_publishable(db, version, channel=channel, commercial=True,
                                            attribution_rendered=False)
        if not matches:
            ok, reason = False, 'Source differs from the registered version; synchronize first.'
        channels[channel] = {'can_publish': ok, 'released': bool(matches and released(db, version, channel)),
                             'reason': None if ok else reason}
    state = 'missing' if not version else 'withdrawn' if version.withdrawn else 'stale' if not matches else 'draft'
    if version and not version.withdrawn and matches and review:
        statuses = [review.subject_status, review.editorial_status]
        state = ('rejected' if 'rejected' in statuses else 'reviewed' if all(s == 'reviewed' for s in statuses)
                 else 'submitted' if 'pending' in statuses else 'draft')
        if channels['free_practice']['released']:
            state = 'published'
    result = {'topic_id': topic.id, 'topic_title': topic.title, 'segment_id': segment['id'],
              'title': segment.get('title', segment['id']), 'version_id': version.id if version else None,
              'revision': version.revision if version else None, 'source_matches': matches,
              'source_sha256': compute_segment_hash(segment), 'state': state,
              'reviews': {key: getattr(review, key) if review else None for key in REVIEW_FIELDS},
              'channels': channels,
              'actions': ['sync'] if not matches else ([] if version.withdrawn else ['submit', 'review', 'rights', 'publish', 'return', 'withdraw'])}
    if not full:
        return result
    before = json.dumps(version.payload, ensure_ascii=False, sort_keys=True, indent=2) if version else ''
    after = json.dumps(segment, ensure_ascii=False, sort_keys=True, indent=2)
    result.update(payload=deepcopy(segment), registered_payload=version.payload if version else None,
                  diff='\n'.join(difflib.unified_diff(before.splitlines(), after.splitlines(), fromfile='registered', tofile='source')),
                  rights=[], history=[])
    if version:
        for permission in db.scalars(select(m.ContentPermission).where(m.ContentPermission.version_id == version.id)):
            basis = db.get(m.RightsBasis, permission.basis_id)
            result['rights'].append({'channel': permission.channel, 'allowed': permission.allowed,
                'commercial': permission.commercial, 'basis_id': permission.basis_id,
                'basis_type': basis.type if basis else None, 'status': basis.status if basis else None,
                'evidence_ref': basis.evidence_ref if basis else None,
                'agreement_ref': basis.agreement_ref if basis else None,
                'owner_declaration_ref': basis.owner_declaration_ref if basis else None,
                'source_commit': basis.source_commit if basis else None})
        ids = list(db.scalars(select(m.ContentVersion.id).where(m.ContentVersion.item_id == version.item_id)))
        events = db.scalars(select(m.AuditEvent).where(m.AuditEvent.object_type.in_(['lecture_version', 'content_version']),
            m.AuditEvent.object_id.in_([str(v) for v in ids])).order_by(m.AuditEvent.id.desc()).limit(100))
        result['history'] = [{'id': e.id, 'version_id': e.object_id, 'actor_id': e.actor_id,
            'timestamp': e.timestamp.isoformat(), 'action': e.new_status, 'reason': e.reason, 'meta': e.meta} for e in events]
    return result
