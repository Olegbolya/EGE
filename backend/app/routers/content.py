"""Authenticated editorial API for immutable lecture snapshots."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app import models as m
from app.content_governance import (VALID_CHANNELS, compute_segment_hash, is_version_publishable,
    log_audit_event, validate_rights_basis_fields, withdraw_version_cascade)
from app.database import get_db
from app.lectures import get_lecture
from app.lecture_release import (append_review, checked_version, current_segment, invalidate_audio_cache,
    latest_review, stop_releases, sync_segment, version_detail)
from app.schemas import AdminTaskRightsIn
from app.security import require_admin

router = APIRouter(prefix='/api/admin/lectures', tags=['lecture-release'])


class Decision(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    reason: str = Field(min_length=3, max_length=1000)


class Sync(Decision):
    expected_version_id: int | None = Field(default=None, ge=1)


class Review(Decision):
    domain: Literal['subject', 'editorial', 'audio']
    decision: Literal['reviewed', 'rejected']


class Publication(Decision):
    channel: str = Field(min_length=1, max_length=32)


class Rights(AdminTaskRightsIn):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    reason: str = Field(min_length=3, max_length=1000)
    allowed_channels: list[str] = Field(min_length=1, max_length=9)


@router.get('')
def queue(topic_id: str | None = None, offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
          actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    topics = list(db.scalars(select(m.Topic).order_by(m.Topic.order_index, m.Topic.id)))
    if topic_id and topic_id not in {t.id for t in topics}:
        raise HTTPException(404, 'Topic not found.')
    segments = [(t, s) for t in topics if not topic_id or t.id == topic_id
                for s in (get_lecture(t.id) or {}).get('segments', [])]
    return {'total': len(segments), 'offset': offset, 'limit': limit,
            'topics': [{'id': t.id, 'title': t.title} for t in topics],
            'items': [version_detail(db, t, s, full=False) for t, s in segments[offset:offset+limit]]}


@router.get('/segments/{segment_id}')
def detail(segment_id: str, actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    topic, segment = current_segment(db, segment_id)
    return version_detail(db, topic, segment)


@router.post('/segments/{segment_id}/sync')
def synchronize(segment_id: str, form: Sync, actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    version = sync_segment(db, segment_id, actor.id, form.expected_version_id, form.reason)
    db.commit()
    cache = invalidate_audio_cache()
    return {'version_id': version.id, 'revision': version.revision, 'cache': cache}


def audit(db, actor, version, action, reason, **meta):
    log_audit_event(db, actor_id=actor.id, object_type='lecture_version', object_id=version.id,
        new_status=action, reason=reason,
        meta={'revision': version.revision, 'payload_sha256': compute_segment_hash(version.payload), **meta})


@router.post('/versions/{version_id}/submit')
def submit(version_id: int, form: Decision, actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    version, _ = checked_version(db, version_id)
    stop_releases(db, version.id, form.reason)
    append_review(db, version.id, actor.id, form.reason, subject_status='pending', editorial_status='pending', audio_status='pending')
    audit(db, actor, version, 'submitted', form.reason)
    db.commit()
    return {'ok': True, 'cache': invalidate_audio_cache()}


@router.post('/versions/{version_id}/return')
def return_to_draft(version_id: int, form: Decision, actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    version, _ = checked_version(db, version_id)
    stop_releases(db, version.id, form.reason)
    append_review(db, version.id, actor.id, form.reason, subject_status='draft', editorial_status='draft', audio_status='draft')
    audit(db, actor, version, 'returned', form.reason)
    db.commit()
    return {'ok': True, 'cache': invalidate_audio_cache()}


@router.post('/versions/{version_id}/review')
def review(version_id: int, form: Review, actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    version, _ = checked_version(db, version_id)
    previous = latest_review(db, version.id)
    if not previous or getattr(previous, form.domain + '_status') not in ('pending', 'reviewed', 'rejected'):
        raise HTTPException(409, 'Submit this version for review first.')
    append_review(db, version.id, actor.id, form.reason, **{form.domain + '_status': form.decision})
    if form.decision == 'rejected':
        stop_releases(db, version.id, form.reason, channel='audio' if form.domain == 'audio' else None)
    audit(db, actor, version, form.domain + ':' + form.decision, form.reason)
    db.commit()
    return {'ok': True, 'cache': invalidate_audio_cache() if form.decision == 'rejected' else None}


@router.post('/versions/{version_id}/rights')
def rights(version_id: int, form: Rights, actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    version, item = checked_version(db, version_id)
    if set(form.allowed_channels) - VALID_CHANNELS or len(form.allowed_channels) != len(set(form.allowed_channels)):
        raise HTTPException(400, 'Unknown or duplicate channel.')
    if 'external_ai' in form.allowed_channels and not form.external_ai_allowed:
        raise HTTPException(400, 'External AI requires an explicit external_ai_allowed decision.')
    ok, reason, basis_type = validate_rights_basis_fields(**{k: getattr(form, k) for k in (
        'basis_type', 'agreement_ref', 'owner_declaration_ref', 'creation_date', 'source_commit',
        'evidence_ref', 'human_contribution', 'review_date', 'reviewer_id')})
    approved = form.rights_status in ('approved', 'limited')
    until = None
    if form.valid_until:
        try:
            until = datetime.fromisoformat(form.valid_until.replace('Z', '+00:00'))
            if until.tzinfo:
                until = until.astimezone(timezone.utc).replace(tzinfo=None)
        except ValueError:
            raise HTTPException(400, 'valid_until must be an ISO-8601 timestamp.')
    if approved and (not ok or form.holder.lower() in ('unknown', 'todo', '') or form.territory.upper() not in ('RU', 'WORLD')
                     or form.term_type == 'unknown'
                     or (form.term_type == 'fixed' and (not until or until <= m.utcnow()))):
        raise HTTPException(400, reason if not ok else 'Identify the holder, territory and a valid rights term.')
    # Replacing a rights decision removes previous grants; never keep residual audio/AI permissions.
    db.execute(update(m.ContentPermission).where(m.ContentPermission.version_id == version.id).values(allowed=False))
    stop_releases(db, version.id, form.reason)
    commercial = form.commercial_publish_allowed if form.commercial_publish_allowed is not None else form.commercial
    basis = m.RightsBasis(type=basis_type, holder=form.holder, agreement_ref=form.agreement_ref,
        owner_declaration_ref=form.owner_declaration_ref, creation_date=form.creation_date,
        source_commit=form.source_commit, evidence_ref=form.evidence_ref, human_contribution=form.human_contribution,
        third_party_components=form.third_party_components, review_date=form.review_date, reviewer_id=form.reviewer_id,
        territory=form.territory, term_type=form.term_type, valid_until=until,
        attribution=form.attribution_text, status=form.rights_status, approved_version_ids=[version.id],
        scope_meta={'item_id': item.id, 'payload_sha256': compute_segment_hash(version.payload)},
        evidence_hash=compute_segment_hash(form.model_dump()), reviewed_by=actor.id, reviewed_at=m.utcnow(), reason=form.reason)
    db.add(basis)
    db.flush()
    for channel in form.allowed_channels:
        db.add(m.ContentPermission(basis_id=basis.id, version_id=version.id, channel=channel,
                                   commercial=bool(approved and commercial), allowed=approved))
    append_review(db, version.id, actor.id, form.reason, legal_status=form.rights_status)
    audit(db, actor, version, 'rights:' + form.rights_status, form.reason,
          basis_id=basis.id, channels=form.allowed_channels)
    db.commit()
    return {'basis_id': basis.id, 'cache': invalidate_audio_cache()}


@router.post('/versions/{version_id}/publish')
def publish(version_id: int, form: Publication, actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    version, _ = checked_version(db, version_id)
    if form.channel not in VALID_CHANNELS:
        raise HTTPException(400, 'Unknown publication channel.')
    ok, reason = is_version_publishable(db, version, channel=form.channel, commercial=True, attribution_rendered=False)
    if not ok:
        raise HTTPException(409, reason)
    row = m.ContentRelease(version_id=version.id, channel=form.channel, status='live',
                           activated_at=m.utcnow(), reason=form.reason)
    db.add(row)
    audit(db, actor, version, 'published', form.reason, channel=form.channel)
    db.commit()
    return {'release_id': row.id, 'version_id': version.id, 'channel': form.channel}


@router.post('/versions/{version_id}/withdraw')
def withdraw(version_id: int, form: Decision, actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    version, _ = checked_version(db, version_id, allow_stale=True)
    result = withdraw_version_cascade(db, version.id, actor_id=actor.id, reason=form.reason)
    audit(db, actor, version, 'withdrawn', form.reason)
    db.commit()
    result['cache'] = invalidate_audio_cache()
    return result


@router.get('/preview/{topic_id}')
def preview_topic(topic_id: str, actor: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    """Read-only owner preview. Never create releases or call a speech provider."""
    from fastapi.responses import JSONResponse
    from app.config import settings
    from app.lecture_release import latest_version

    if not settings.BETA_MODE or not actor.is_owner or actor.role != 'admin':
        raise HTTPException(403, 'Предпросмотр доступен только владельцу закрытой беты.')
    topic = db.get(m.Topic, topic_id)
    segments = (get_lecture(topic_id) or {}).get('segments', []) if topic else []
    if not segments:
        raise HTTPException(404, 'Тема не найдена.')
    for segment in segments:
        version = latest_version(db, segment['id'])
        if (not version or version.withdrawn or version.payload != segment
                or version.raw_hash != compute_segment_hash(segment)
                or db.get(m.ContentItem, version.item_id).topic_id != topic_id):
            raise HTTPException(409, 'Проверьте редакцию блока ' + segment['id'] + ' в разделе «Выпуск лекций».')
    return JSONResponse({'id': topic.id, 'title': topic.title, 'subject': topic.subject,
                         'segments': segments}, headers={'Cache-Control': 'private, no-store'})
