"""Encrypted local backup/restore drills. No offsite or production claim."""
from contextlib import closing
import base64
from datetime import timedelta
import importlib.util
import json
from pathlib import Path
import sqlite3
import zipfile
import pytest
from cryptography.exceptions import InvalidTag

spec=importlib.util.spec_from_file_location('beta_snapshot',Path(__file__).resolve().parents[2]/'scripts/beta_snapshot.py')
snap=importlib.util.module_from_spec(spec);spec.loader.exec_module(snap)


@pytest.fixture
def sources(tmp_path):
    db=tmp_path/'source.db'
    with closing(sqlite3.connect(db)) as con, con:
        con.execute('CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT NOT NULL)')
        con.execute('INSERT INTO sample(value) VALUES (?)',('synthetic-private-data',));con.commit()
    media=tmp_path/'media';media.mkdir(mode=0o700);(media/'example.txt').write_text('synthetic-private-media')
    key=tmp_path/'secrets'/'backup.key';snap.generate_key(key)
    return db,media,tmp_path/'copies',key


def test_authenticated_roundtrip_with_verified_local_mirror(sources,tmp_path):
    db,media,copies,key=sources
    report=snap.create_snapshot(*sources,mirror=tmp_path/'mirror',status_file=tmp_path/'monitor'/'status.json')
    archive=copies/report['snapshot']
    assert archive.read_bytes()==(tmp_path/'mirror'/report['snapshot']).read_bytes()
    assert b'synthetic-private' not in archive.read_bytes()
    assert not report['offsite_verified'] and report['local_mirror_verified']
    assert archive.stat().st_mode&0o077==0
    target=tmp_path/'restore'
    receipt=snap.restore_snapshot(archive,target,key,synthetic_without_ledger=True)
    assert receipt['quarantined'] and not receipt['release_ready'] and not receipt['activation_performed']
    assert (target/'media/example.txt').read_text()=='synthetic-private-media'
    with closing(sqlite3.connect(target/'database/backup.sqlite')) as con, con:
        assert con.execute('SELECT value FROM sample').fetchone()==('synthetic-private-data',)
    assert (tmp_path/'monitor/status.json').stat().st_mode&0o077==0


@pytest.mark.parametrize('change',['wrong-key','tamper','truncated'])
def test_authentication_fails_before_restore_is_visible(sources,tmp_path,change):
    report=snap.create_snapshot(*sources);archive=sources[2]/report['snapshot'];key=sources[3]
    if change=='wrong-key':key=tmp_path/'other-secret/key';snap.generate_key(key)
    elif change=='tamper':
        data=bytearray(archive.read_bytes());data[len(data)//2]^=1;archive.write_bytes(data)
    else:archive.write_bytes(archive.read_bytes()[:-20])
    with pytest.raises((InvalidTag,ValueError)):
        snap.restore_snapshot(archive,tmp_path/'restore',key,synthetic_without_ledger=True)
    assert not (tmp_path/'restore').exists()
    assert not list(tmp_path.glob('.restore-*'))


def test_key_not_included_and_no_public_key_permissions(sources,tmp_path):
    db,media,copies,key=sources
    key.chmod(0o644)
    with pytest.raises(ValueError):snap.create_snapshot(*sources)
    key.chmod(0o600)
    bad=media/'bad.key';bad.write_bytes(key.read_bytes());bad.chmod(0o600)
    with pytest.raises(ValueError):snap.create_snapshot(db,media,copies,bad)
    assert not list(copies.glob('*.bsb'))


def test_symlink_and_existing_restore_target_are_rejected(sources,tmp_path):
    db,media,copies,key=sources
    report=snap.create_snapshot(*sources)
    target=tmp_path/'restore';target.mkdir();(target/'do-not-touch').write_text('keep')
    with pytest.raises(ValueError):snap.restore_snapshot(copies/report['snapshot'],target,key,synthetic_without_ledger=True)
    assert (target/'do-not-touch').read_text()=='keep'
    (media/'unsafe').symlink_to(key)
    with pytest.raises(ValueError):snap.create_snapshot(*sources)


def test_expired_copy_cannot_resurrect_old_data_and_prune_is_selective(sources,tmp_path):
    now=snap.utcnow();old=snap.create_snapshot(*sources,retention_days=1,now=now-timedelta(days=2))
    new=snap.create_snapshot(*sources,retention_days=1,now=now)
    unrelated=sources[2]/'do-not-touch.txt';unrelated.write_text('keep')
    with pytest.raises(ValueError):snap.restore_snapshot(sources[2]/old['snapshot'],tmp_path/'restore',sources[3],synthetic_without_ledger=True)
    report=snap.prune_expired(sources[2],sources[3],now=now)
    assert report['deleted_expired']==[old['snapshot']] and not report['erasure_ledger_pruned']
    assert (sources[2]/new['snapshot']).exists() and unrelated.read_text()=='keep'


def test_ledger_replay_is_mandatory_and_failure_keeps_quarantine_hidden(sources,tmp_path):
    report=snap.create_snapshot(*sources);calls=[]
    def failure(db,media):calls.append((db,media));raise RuntimeError('independent ledger unavailable')
    with pytest.raises(RuntimeError):snap.restore_snapshot(sources[2]/report['snapshot'],tmp_path/'restore',sources[3],replay=failure)
    assert len(calls)==1 and not (tmp_path/'restore').exists()
    def apply(db,media):
        with closing(sqlite3.connect(db)) as con, con:con.execute('DELETE FROM sample');con.commit()
        (media/'example.txt').unlink();return {'erased':1}
    result=snap.restore_snapshot(sources[2]/report['snapshot'],tmp_path/'restore',sources[3],replay=apply)
    assert result['erasure']=={'erased':1}
    assert not (tmp_path/'restore/media/example.txt').exists()
    with closing(sqlite3.connect(tmp_path/'restore/database/backup.sqlite')) as con, con:assert con.execute('SELECT count(*) FROM sample').fetchone()==(0,)


@pytest.mark.parametrize('bad_name',['../escape.txt','/escape.txt','media/../../escape.txt','media\\escape.txt'])
def test_authenticated_archive_still_rejects_path_traversal(sources,tmp_path,bad_name):
    plain=tmp_path/'bad.zip'
    with zipfile.ZipFile(plain,'w') as z:z.writestr(bad_name,b'do-not-write')
    archive=tmp_path/'bad.bsb';snap.seal(plain,archive,snap.read_key(sources[3]))
    with pytest.raises(ValueError):snap.restore_snapshot(archive,tmp_path/'restore',sources[3],synthetic_without_ledger=True)
    assert not (tmp_path/'escape.txt').exists() and not (tmp_path/'restore').exists()


def test_active_wal_database_has_consistent_snapshot(sources,tmp_path):
    db,media,copies,key=sources
    with closing(sqlite3.connect(db)) as con, con:
        con.execute('PRAGMA journal_mode=WAL')
        con.execute('INSERT INTO sample(value) VALUES (?)',('committed-wal',));con.commit()
        report=snap.create_snapshot(*sources)
        con.execute('INSERT INTO sample(value) VALUES (?)',('after-snapshot',));con.commit()
    snap.restore_snapshot(copies/report['snapshot'],tmp_path/'restore',key,synthetic_without_ledger=True)
    with closing(sqlite3.connect(tmp_path/'restore/database/backup.sqlite')) as con, con:
        assert con.execute('SELECT count(*) FROM sample').fetchone()==(2,)

@pytest.mark.parametrize('bad_sqlite', [False, True])
def test_integrity_probe_closes_its_connection_on_success_or_failure(sources,monkeypatch,bad_sqlite):
    from contextlib import closing
    original = sqlite3.connect
    opened = []
    class TrackingConnection(sqlite3.Connection):
        closed = False
        def close(self):
            self.closed = True
            return super().close()
    def tracked(*args, **kwargs):
        conn = original(*args, **kwargs, factory=TrackingConnection)
        opened.append(conn)
        return conn
    if bad_sqlite:
        sources[0].write_bytes(b'Not a SQLite database')
    monkeypatch.setattr(snap.sqlite3, 'connect', tracked)
    if bad_sqlite:
        with pytest.raises(sqlite3.DatabaseError):
            snap.sqlite_check(sources[0])
    else:
        snap.sqlite_check(sources[0])
    assert opened and all(conn.closed for conn in opened)


def test_snapshot_and_restore_close_all_sqlite_handles(sources,tmp_path,monkeypatch):
    original=sqlite3.connect
    opened=[]
    class TrackingConnection(sqlite3.Connection):
        closed=False
        def close(self):
            self.closed=True
            return super().close()
    def tracked(*args, **kwargs):
        conn=original(*args, **kwargs, factory=TrackingConnection)
        opened.append(conn)
        return conn
    monkeypatch.setattr(snap.sqlite3, 'connect', tracked)
    report=snap.create_snapshot(*sources)
    snap.restore_snapshot(sources[2]/report['snapshot'],tmp_path/'restore',sources[3],synthetic_without_ledger=True)
    assert len(opened)>=4
    assert all(conn.closed for conn in opened)
