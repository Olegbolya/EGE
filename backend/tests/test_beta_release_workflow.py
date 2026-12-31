"""Synthetic editorial tests: no real content rights are approved by this suite."""
from copy import deepcopy

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models as m
from app.config import settings
from app.database import Base, get_db
from app.lectures import LECTURES, get_lecture
from app.content_governance import lecture_version, released, register_task_governance
from app.routers import content, learning
from app.security import require_admin, get_optional_user
from app.seed import TOPICS_SEED

ROOT = '/api/admin/lectures'
REASON = {'reason': 'SYNTHETIC TEST ONLY: reviewed sample'}


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, 'PUBLICATION_MODE', 'commercial')
    monkeypatch.setattr(settings, 'BETA_MODE', False)
    monkeypatch.setattr(settings, 'BETA_TTS_ENABLED', False)
    monkeypatch.setattr(settings, 'MEDIA_DIR', str(tmp_path / 'media'))
    monkeypatch.setitem(LECTURES, 'oge-math-1', deepcopy(LECTURES['oge-math-1']))
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    topic = next(t for t in TOPICS_SEED if t['id'] == 'oge-math-1')
    db.add(m.Topic(**{k:v for k,v in topic.items() if hasattr(m.Topic,k)}))
    actor = m.User(name='Synthetic reviewer', email='reviewer@example.invalid', role='admin',
                   is_owner=True, password_hash='!test', referral_code='REF-TEST', invite_code='INV-TEST')
    db.add(actor); db.commit()
    app = FastAPI()
    app.include_router(content.router); app.include_router(learning.router)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[require_admin] = lambda: actor
    app.dependency_overrides[get_optional_user] = lambda: actor
    with TestClient(app) as client:
        yield client, db, actor, tmp_path
    db.close(); engine.dispose()


def post(client, path, body=None, status=200):
    response = client.post(ROOT + path, json=body or REASON)
    assert response.status_code == status, (path, response.text)
    return response.json()


def stage(client, sid=None):
    sid = sid or get_lecture('oge-math-1')['segments'][0]['id']
    row = post(client, '/segments/' + sid + '/sync', dict(REASON, expected_version_id=None))
    return sid, row['version_id']


def approve(client, vid, channels=('free_practice',), audio=False):
    post(client, f'/versions/{vid}/submit')
    for domain in ('subject','editorial') + (('audio',) if audio else ()):
        post(client, f'/versions/{vid}/review', dict(REASON, domain=domain, decision='reviewed'))
    post(client, f'/versions/{vid}/rights', dict(REASON, rights_status='approved',
        basis_type='licensed_content', holder='SYNTHETIC TEST HOLDER', agreement_ref='SYNTHETIC-AGREEMENT-NOT-REAL',
        territory='RU', term_type='perpetual', allowed_channels=list(channels), commercial=True,
        external_ai_allowed='external_ai' in channels))


def test_draft_never_publishes_and_review_requires_submission(env):
    client, db, actor, _ = env
    sid, vid = stage(client)
    post(client, f'/versions/{vid}/publish', dict(REASON, channel='free_practice'), 409)
    post(client, f'/versions/{vid}/review', dict(REASON, domain='subject', decision='reviewed'), 409)
    assert not lecture_version(db, get_lecture('oge-math-1')['segments'][0], 'free_practice')
    row = client.get(ROOT + '/segments/' + sid).json()
    assert row['state'] == 'draft' and row['history'][0]['actor_id'] == actor.id


@pytest.mark.parametrize('forbidden', ['audio','external_ai','assessment','exam','parent','paid_practice','public_demo','download'])
def test_text_release_does_not_authorize_another_channel(env, forbidden):
    client, db, _, _ = env
    sid, vid = stage(client); approve(client, vid)
    post(client, f'/versions/{vid}/publish', dict(REASON, channel='free_practice'))
    post(client, f'/versions/{vid}/publish', dict(REASON, channel=forbidden), 409)
    assert lecture_version(db, get_lecture('oge-math-1')['segments'][0], 'free_practice')
    assert not released(db, db.get(m.ContentVersion, vid), forbidden)


def test_audio_needs_audio_review_even_with_explicit_rights(env):
    client, db, _, _ = env
    sid, vid = stage(client); approve(client, vid, ('free_practice','audio'))
    post(client, f'/versions/{vid}/publish', dict(REASON, channel='audio'), 409)
    post(client, f'/versions/{vid}/review', dict(REASON, domain='audio', decision='reviewed'))
    post(client, f'/versions/{vid}/publish', dict(REASON, channel='audio'))
    assert released(db, db.get(m.ContentVersion, vid), 'audio')
    assert not released(db, db.get(m.ContentVersion, vid), 'free_practice')


def test_rights_need_evidence_and_explicit_ai_consent(env):
    client, _, _, _ = env
    _, vid = stage(client)
    base = dict(REASON, rights_status='approved', basis_type='self_created', holder='Test',
                allowed_channels=['free_practice'], territory='RU', term_type='perpetual', commercial=True)
    post(client, f'/versions/{vid}/rights', base, 400)
    base.update(basis_type='licensed_content', agreement_ref='SYNTHETIC-TEST', allowed_channels=['external_ai'])
    post(client, f'/versions/{vid}/rights', base, 400)
    base.update(external_ai_allowed=True, allowed_channels=['unknown'])
    post(client, f'/versions/{vid}/rights', base, 400)
    base.update(allowed_channels=['free_practice'], term_type='fixed', valid_until='2020-01-01T00:00:00Z')
    post(client, f'/versions/{vid}/rights', base, 400)


def test_rights_replacement_does_not_leave_audio_permissions(env):
    client, db, _, _ = env
    _, vid = stage(client); approve(client, vid, ('free_practice','audio'), audio=True)
    post(client, f'/versions/{vid}/publish', dict(REASON, channel='audio'))
    approve(client, vid)
    post(client, f'/versions/{vid}/publish', dict(REASON, channel='audio'), 409)
    assert not released(db, db.get(m.ContentVersion, vid), 'audio')


def test_return_and_rejection_remove_live_release(env):
    client, db, _, _ = env
    sid, vid = stage(client); approve(client, vid)
    post(client, f'/versions/{vid}/publish', dict(REASON, channel='free_practice'))
    post(client, f'/versions/{vid}/return')
    assert not released(db, db.get(m.ContentVersion, vid), 'free_practice')
    approve(client, vid)
    post(client, f'/versions/{vid}/publish', dict(REASON, channel='free_practice'))
    post(client, f'/versions/{vid}/review', dict(REASON, domain='subject', decision='rejected'))
    assert not released(db, db.get(m.ContentVersion, vid), 'free_practice')
    assert client.get(ROOT + '/segments/' + sid).json()['state'] == 'rejected'


def test_complete_seven_segment_lesson_release_edit_and_withdraw(env):
    client, db, actor, tmp_path = env
    segments = get_lecture('oge-math-1')['segments']
    assert len(segments) == 7
    vids = []
    for segment in segments:
        sid, vid = stage(client, segment['id']); vids.append(vid); approve(client, vid)
        post(client, f'/versions/{vid}/publish', dict(REASON, channel='free_practice'))
    response = client.get('/api/topics/oge-math-1')
    assert response.status_code == 200, response.text
    assert len(response.json()['lecture']['segments']) == 7
    segments[0]['title'] += ' [SYNTHETIC EDIT]'
    assert lecture_version(db, segments[0], 'free_practice') is None
    post(client, f'/versions/{vids[0]}/publish', dict(REASON, channel='free_practice'), 409)
    post(client, '/segments/' + segments[0]['id'] + '/sync', dict(REASON, expected_version_id=None), 409)
    new = post(client, '/segments/' + segments[0]['id'] + '/sync', dict(REASON, expected_version_id=vids[0]))
    assert new['revision'] == 2 and new['version_id'] != vids[0]
    assert db.get(m.ContentVersion, vids[0]).withdrawn
    assert not db.scalars(select(m.ContentPermission).where(m.ContentPermission.version_id == new['version_id'])).all()
    post(client, f"/versions/{new['version_id']}/publish", dict(REASON, channel='free_practice'), 409)
    approve(client, new['version_id'])
    post(client, f"/versions/{new['version_id']}/publish", dict(REASON, channel='free_practice'))
    assert len(client.get('/api/topics/oge-math-1').json()['lecture']['segments']) == 7
    post(client, f"/versions/{new['version_id']}/withdraw")
    assert len(client.get('/api/topics/oge-math-1').json()['lecture']['segments']) == 6
    post(client, f"/versions/{new['version_id']}/publish", dict(REASON, channel='free_practice'), 409)
    post(client, '/segments/' + segments[0]['id'] + '/sync', dict(REASON, expected_version_id=new['version_id']), 409)


def test_cascade_removes_dependent_task_and_cache_preserves_attempts(env):
    from app.skill_bank import variants
    client, db, actor, tmp_path = env
    _, vid = stage(client); approve(client, vid)
    post(client, f'/versions/{vid}/publish', dict(REASON, channel='free_practice'))
    topic = next(t for t in TOPICS_SEED if t['id'] == 'oge-math-1')
    task = m.Task(**next(variants(topic))); db.add(task); db.flush()
    dependent = register_task_governance(db, task)
    db.add(m.ContentDependency(version_id=dependent.id, component_version_id=vid))
    db.add(m.ContentRelease(version_id=dependent.id, channel='free_practice', status='live', activated_at=m.utcnow()))
    db.add(m.Attempt(user_id=actor.id, task_id=task.id, topic_id=task.topic_id, user_answer='old result', correct=False))
    db.commit()
    cache = tmp_path / 'media' / 'tts'; cache.mkdir(parents=True)
    (cache / ('a'*64 + '.mp3')).write_bytes(b'synthetic')
    (cache / 'keep.txt').write_text('Not a cache asset')
    result = post(client, f'/versions/{vid}/withdraw')
    assert result['withdrawn_tasks'] == 1 and result['cache']['removed'] == 1
    assert (cache / 'keep.txt').exists()
    assert db.scalar(select(func.count(m.Attempt.id))) == 1
    db.refresh(task)
    assert not task.is_active and not released(db, dependent, 'free_practice')


def test_queue_pagination_diff_and_access_control(env):
    client, db, actor, _ = env
    res = client.get(ROOT + '?limit=2').json()
    assert res['total'] == 7 and len(res['items']) == 2
    assert client.get(ROOT + '?limit=0').status_code == 422
    assert client.get(ROOT + '?topic_id=unknown').status_code == 404
    client.app.dependency_overrides.pop(require_admin)
    assert client.get(ROOT).status_code == 401


def test_exact_52_topic_gate_and_all_eight_exam_modes(env):
    from app.beta_readiness import content_readiness
    client, db, _, _ = env
    report = content_readiness(db)
    assert not report['ready'] and len(report['missing_topic_ids']) == 51
    assert len(report['exams']) == 8 and not any(e['ready'] for e in report['exams'])
    topic = db.get(m.Topic, 'oge-math-1'); topic.subject = 'inf'; db.commit()
    report = content_readiness(db)
    assert report['track_mismatches'] == [{'topic_id':'oge-math-1','actual':'oge:inf','expected':'oge:math'}]
    db.add(m.Topic(id='spurious',subject='math',exam_type='ege',title='Synthetic extra')); db.commit()
    assert content_readiness(db)['unexpected_topic_ids'] == ['spurious']


def test_readiness_uses_delivery_assembler_and_rejects_bad_counts(env, monkeypatch):
    from app.beta_readiness import content_readiness
    from app.routers import exams
    client, db, _, _ = env
    calls=[]
    def fake(db, subject, exam_type, mode, *, publication_mode=None):
        calls.append((exam_type,subject,mode,publication_mode)); return [], {}
    monkeypatch.setattr(exams, '_assemble_mock_exam_tasks', fake)
    r=content_readiness(db)
    assert len(calls)==8 and all(c[3]=='commercial' for c in calls)
    assert not any(e['ready'] for e in r['exams'])


def test_new_revision_preserves_known_dependency_graph(env):
    client, db, actor, _ = env
    segments = get_lecture('oge-math-1')['segments']
    _, source_id = stage(client, segments[1]['id'])
    sid, vid = stage(client, segments[0]['id'])
    previous = db.get(m.ContentVersion, vid)
    previous.declared_dependencies = ['lecture_seg:' + segments[1]['id']]
    db.add(m.ContentDependency(version_id=vid, component_version_id=source_id, relation='embeds', required=True))
    db.commit()
    segments[0]['title'] += ' [SYNTHETIC REVISION]'
    result = post(client, '/segments/' + sid + '/sync', dict(REASON, expected_version_id=vid))
    current = db.get(m.ContentVersion, result['version_id'])
    assert current.declared_dependencies == previous.declared_dependencies
    dep = db.scalar(select(m.ContentDependency).where(m.ContentDependency.version_id == current.id))
    assert dep.component_version_id == source_id and dep.required and dep.relation == 'embeds'
    assert not db.scalars(select(m.ContentPermission).where(m.ContentPermission.version_id == current.id)).all()


def test_private_owner_preview_is_read_only_and_version_bound(env, monkeypatch):
    client, db, actor, _ = env
    path = ROOT + '/preview/oge-math-1'
    assert client.get(path).status_code == 403
    monkeypatch.setattr(settings, 'BETA_MODE', True)
    assert client.get(path).status_code == 409
    segments = get_lecture('oge-math-1')['segments']
    for segment in segments:
        _, vid = stage(client, segment['id'])
    response = client.get(path)
    assert response.status_code == 200 and 'no-store' in response.headers['cache-control']
    assert response.json()['segments'] == segments
    assert not db.scalar(select(func.count()).select_from(m.ContentRelease))
    actor.is_owner = False
    assert client.get(path).status_code == 403
    actor.is_owner = True
    version = db.get(m.ContentVersion, vid)
    version.withdrawn = True
    db.commit()
    assert client.get(path).status_code == 409
    version.withdrawn = False
    version.payload = dict(version.payload, speech='Другая редакция')
    db.commit()
    assert client.get(path).status_code == 409
