#!/usr/bin/env python3
"""Authenticated beta snapshots and QUARANTINED restore, never overwrite a live DB.

Keys and the independent erasure ledger MUST remain outside all backup/media roots.
A second local directory is not offsite storage; this tool never claims that it is.
"""
from __future__ import annotations
from contextlib import closing
import argparse
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import secrets
import shutil
import sqlite3
import stat
import sys
import tempfile
from typing import Callable
from urllib.parse import quote
import zipfile

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

MAGIC=b'BSBETA2\n'
CHUNK=1024*1024
MAX_BYTES=10*1024**3
MAX_FILES=100000
ROOT=Path(__file__).resolve().parents[1]


def utcnow():
    return datetime.now(timezone.utc)


def sha256(path:Path)->str:
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(CHUNK),b''):digest.update(chunk)
    return digest.hexdigest()


def no_symlinks(path:Path)->Path:
    path=path.absolute()
    if any(p.is_symlink() for p in (path,*path.parents)):
        raise ValueError('Symlink in protected path; refusing operation.')
    return path


def protect_dir(path:Path)->Path:
    path=no_symlinks(path);missing=[];parent=path
    while not parent.exists():missing.append(parent);parent=parent.parent
    for directory in reversed(missing):directory.mkdir(mode=0o700)
    if not path.is_dir() or stat.S_IMODE(path.stat().st_mode)&0o077:
        raise ValueError('Use a dedicated private directory (0700), not a shared/system directory.')
    return path


def atomic_json(path:Path,value:dict):
    path=no_symlinks(path);protect_dir(path.parent)
    tmp=path.with_name('.'+path.name+'.'+secrets.token_hex(8))
    try:
        with tmp.open('x',encoding='utf-8') as out:
            os.chmod(tmp,0o600);json.dump(value,out,ensure_ascii=False,indent=2)
            out.flush();os.fsync(out.fileno())
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)


def generate_key(path:Path):
    path=no_symlinks(path);protect_dir(path.parent)
    with path.open('xb') as out:
        os.chmod(path,0o600);out.write(base64.urlsafe_b64encode(secrets.token_bytes(32)))
        out.flush();os.fsync(out.fileno())


def read_key(path:Path)->bytes:
    path=no_symlinks(path)
    mode=path.stat().st_mode
    if not stat.S_ISREG(mode) or stat.S_IMODE(mode)&0o077:
        raise ValueError('Key must be a regular file readable only by its owner (0600).')
    if path.stat().st_size>100:
        raise ValueError('Invalid key file.')
    try:key=base64.b64decode(path.read_bytes().strip(),altchars=b'-_',validate=True)
    except (ValueError,TypeError) as exc:raise ValueError('Invalid key encoding.') from exc
    if len(key)!=32:raise ValueError('An independent 256-bit backup key is required.')
    return key


def seal(source:Path,target:Path,key:bytes):
    nonce=secrets.token_bytes(12)
    encryptor=Cipher(algorithms.AES(key),modes.GCM(nonce)).encryptor()
    encryptor.authenticate_additional_data(MAGIC)
    with source.open('rb') as inp,target.open('xb') as out:
        os.chmod(target,0o600);out.write(MAGIC+nonce)
        for block in iter(lambda:inp.read(CHUNK),b''):out.write(encryptor.update(block))
        out.write(encryptor.finalize());out.write(encryptor.tag);out.flush();os.fsync(out.fileno())


def unseal(source:Path,target:Path,key:bytes):
    source=no_symlinks(source);size=source.stat().st_size
    if not len(MAGIC)+28<size<=MAX_BYTES:
        raise ValueError('Invalid or over-limit encrypted snapshot size.')
    try:
        with source.open('rb') as inp,target.open('xb') as out:
            os.chmod(target,0o600)
            if inp.read(len(MAGIC))!=MAGIC:raise ValueError('Unknown snapshot format.')
            nonce=inp.read(12);inp.seek(-16,os.SEEK_END);tag=inp.read(16)
            decryptor=Cipher(algorithms.AES(key),modes.GCM(nonce,tag)).decryptor()
            decryptor.authenticate_additional_data(MAGIC)
            remaining=size-len(MAGIC)-12-16;inp.seek(len(MAGIC)+12)
            while remaining:
                block=inp.read(min(CHUNK,remaining))
                if not block:raise ValueError('Truncated encrypted snapshot.')
                out.write(decryptor.update(block));remaining-=len(block)
            out.write(decryptor.finalize());out.flush();os.fsync(out.fileno())
    except Exception:
        target.unlink(missing_ok=True);raise


def sqlite_check(path:Path):
    with closing(sqlite3.connect('file:'+quote(str(path.absolute()))+'?mode=ro',uri=True)) as db, db:
        if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:raise ValueError('SQLite integrity check failed.')
        if db.execute('PRAGMA foreign_key_check').fetchone() is not None:raise ValueError('SQLite foreign keys are inconsistent.')


def validate_archive(path:Path)->dict:
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        if len(infos)>MAX_FILES or sum(i.file_size for i in infos)>MAX_BYTES:raise ValueError('Snapshot extraction bounds exceeded.')
        names=[i.filename for i in infos]
        if len(names)!=len(set(names)):raise ValueError('Duplicate archive member.')
        for info in infos:
            name=info.filename;p=PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name or any(ord(c)<32 for c in name):raise ValueError('Unsafe archive member path.')
            if str(p)!=name or info.is_dir():raise ValueError('Non-canonical archive member.')
            mode=info.external_attr>>16
            if stat.S_ISLNK(mode) or stat.S_ISDIR(mode):raise ValueError('Archive links/directories are not accepted.')
        if 'manifest.json' not in names or z.getinfo('manifest.json').file_size>8*1024*1024:raise ValueError('Missing or oversized manifest.')
        manifest=json.loads(z.read('manifest.json'))
        if manifest.get('schema')!=2 or manifest.get('database_format') not in {'sqlite','postgresql'}:raise ValueError('Unsupported manifest schema.')
        files=manifest.get('files',{})
        if not isinstance(files,dict) or set(files)!=(set(names)-{'manifest.json'}):raise ValueError('Manifest membership mismatch.')
        dbname='database/backup.sqlite' if manifest['database_format']=='sqlite' else 'database/backup.dump'
        if dbname not in files:raise ValueError('Missing database snapshot.')
        for name,expected in files.items():
            if name!=dbname and not name.startswith('media/'):raise ValueError('Unexpected archive member.')
            if z.getinfo(name).file_size!=expected.get('bytes'):raise ValueError('Manifest size mismatch.')
            digest=hashlib.sha256()
            with z.open(name) as stream:
                for block in iter(lambda:stream.read(CHUNK),b''):digest.update(block)
            if digest.hexdigest()!=expected.get('sha256'):raise ValueError('Manifest checksum mismatch.')
        for field in ('created_at','expires_at'):
            value=datetime.fromisoformat(manifest[field].replace('Z','+00:00'))
            if value.tzinfo is None:raise ValueError('Manifest timestamp must include timezone.')
        return manifest


def create_snapshot(database:Path,media:Path,output:Path,key_file:Path,*,retention_days:int=14,
                    mirror:Path|None=None,status_file:Path|None=None,now:datetime|None=None,
                    database_format:str='sqlite',verified_postgres_dump:bool=False)->dict:
    if not 1<=retention_days<=30:raise ValueError('Explicit retention must be 1..30 days.')
    now=now or utcnow()
    if now.tzinfo is None:raise ValueError('Use timezone-aware UTC timestamps.')
    database=no_symlinks(database);media=no_symlinks(media)
    if not database.is_file() or not media.is_dir():raise ValueError('Database and media source must exist.')
    output=protect_dir(output);mirror=protect_dir(mirror) if mirror else None
    key_file=no_symlinks(key_file);key=read_key(key_file)
    protected=[media,output]+([mirror] if mirror else [])
    if any(key_file==p or p in key_file.parents for p in protected):raise ValueError('Backup key must be independent of media and copies.')
    if any(p==media or media in p.parents for p in [output]+([mirror] if mirror else [])):raise ValueError('Copies must be outside source media.')
    if mirror and (mirror==output or output in mirror.parents or mirror in output.parents):raise ValueError('Mirror must be a separate root.')
    ledger=os.environ.get('BETA_ERASURE_LEDGER_DIR','')
    if ledger:
        ledger=no_symlinks(Path(ledger))
        if any(ledger==p or p in ledger.parents for p in protected):raise ValueError('Erasure ledger must be independent of all copies.')
    name='beta-'+now.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+secrets.token_hex(8)+'.bsb'
    result=output/name
    with tempfile.TemporaryDirectory(prefix='.snapshot-',dir=output) as temp:
        temp=Path(temp);payload=temp/'payload';protect_dir(payload/'database')
        db_rel='database/backup.sqlite' if database_format=='sqlite' else 'database/backup.dump'
        dbcopy=payload/db_rel
        if database_format=='sqlite':
            with closing(sqlite3.connect('file:'+quote(str(database))+'?mode=ro',uri=True)) as src, src,closing(sqlite3.connect(dbcopy)) as dst, dst:src.backup(dst)
            sqlite_check(dbcopy)
        elif database_format=='postgresql':
            if not verified_postgres_dump or database.open('rb').read(5)!=b'PGDMP':raise ValueError('PostgreSQL custom dump requires a successful disposable restore before encryption.')
            shutil.copyfile(database,dbcopy)
        else:raise ValueError('Unknown database format.')
        os.chmod(dbcopy,0o600)
        files={db_rel:{'sha256':sha256(dbcopy),'bytes':dbcopy.stat().st_size}}
        for source in sorted(media.rglob('*')):
            if source.is_symlink():raise ValueError('Media symlinks are not copied.')
            if source.is_dir():continue
            if not source.is_file():raise ValueError('Media contains a non-regular file.')
            before=source.stat();rel='media/'+source.relative_to(media).as_posix();target=payload/rel
            protect_dir(target.parent);shutil.copyfile(source,target);os.chmod(target,0o600)
            after=source.stat()
            if (before.st_size,before.st_mtime_ns,before.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino) or sha256(source)!=sha256(target):raise ValueError('Media changed during backup; pause writes and retry.')
            files[rel]={'sha256':sha256(target),'bytes':target.stat().st_size}
        if len(files)>=MAX_FILES or sum(f['bytes'] for f in files.values())>MAX_BYTES:raise ValueError('Snapshot exceeds configured size bounds.')
        manifest={'schema':2,'created_at':now.isoformat(),'expires_at':(now+timedelta(days=retention_days)).isoformat(),
            'retention_days':retention_days,'database_format':database_format,'files':files,
            'scope':'local_drill','offsite_verified':False,'release_ready':False,
            'consistency':'transactional_database_plus_stable_media; production wrapper pauses API writes',
            'independent_erasure_ledger_required':True}
        atomic_json(payload/'manifest.json',manifest)
        plain=temp/'payload.zip'
        with zipfile.ZipFile(plain,'w',compression=zipfile.ZIP_DEFLATED,allowZip64=True) as z:
            z.write(payload/'manifest.json','manifest.json')
            for rel in files:z.write(payload/rel,rel)
        sealed=temp/'sealed.bsb';seal(plain,sealed,key)
        checked=temp/'checked.zip';unseal(sealed,checked,key);validate_archive(checked)
        os.replace(sealed,result)
        if mirror:
            mirror_temp=mirror/('.'+name+'.tmp')
            try:
                with result.open('rb') as inp,mirror_temp.open('xb') as out:
                    os.chmod(mirror_temp,0o600);shutil.copyfileobj(inp,out,CHUNK);out.flush();os.fsync(out.fileno())
                if sha256(mirror_temp)!=sha256(result):raise ValueError('Mirror checksum mismatch.')
                verification=temp/'mirror.zip';unseal(mirror_temp,verification,key);validate_archive(verification)
                os.replace(mirror_temp,mirror/name)
            finally:mirror_temp.unlink(missing_ok=True)
    report={'success':True,'verified_at':now.isoformat(),'encrypted':True,'integrity_verified':True,
        'offsite_verified':False,'scope':'local_drill','database_format':database_format,
        'snapshot':name,'sha256':sha256(result),'files':len(files),'local_mirror_verified':bool(mirror),
        'expires_at':manifest['expires_at'],'full_restore_required':True}
    if status_file:atomic_json(status_file,report)
    return report


def replay_application_erasure(database:Path,media:Path)->dict:
    sys.path.insert(0,str(ROOT/'backend'))
    from sqlalchemy.orm import sessionmaker
    from app.database import _make_engine
    from app.privacy import replay_erasure_ledger
    engine=_make_engine('sqlite:///'+str(database.absolute()))
    try:
        with sessionmaker(bind=engine)() as db:return replay_erasure_ledger(db,media)
    finally:engine.dispose()


def restore_snapshot(archive:Path,target:Path,key_file:Path,*,now:datetime|None=None,
                     replay:Callable[[Path,Path],dict]|None=None,synthetic_without_ledger:bool=False)->dict:
    now=now or utcnow();target=no_symlinks(target)
    if target.exists():raise ValueError('Restore target must NOT exist; never overwrite a live directory.')
    protect_dir(target.parent);key=read_key(key_file)
    with tempfile.TemporaryDirectory(prefix='.restore-',dir=target.parent) as temp:
        temp=Path(temp);plain=temp/'payload.zip';unseal(archive,plain,key);manifest=validate_archive(plain)
        expires=datetime.fromisoformat(manifest['expires_at'].replace('Z','+00:00'))
        created=datetime.fromisoformat(manifest['created_at'].replace('Z','+00:00'))
        if now>=expires or now<created:raise ValueError('Expired or future-dated backup cannot be restored.')
        dest=protect_dir(temp/'quarantined')
        with zipfile.ZipFile(plain) as z:
            for name in manifest['files']:
                outpath=dest/name;protect_dir(outpath.parent)
                with z.open(name) as inp,outpath.open('xb') as out:
                    os.chmod(outpath,0o600);shutil.copyfileobj(inp,out,CHUNK)
        protect_dir(dest/'media')
        if manifest['database_format']=='sqlite':
            database=dest/'database/backup.sqlite';sqlite_check(database)
            if synthetic_without_ledger:
                if manifest['scope']!='local_drill':raise ValueError('Skipping the ledger is restricted to synthetic snapshots.')
                erasure={'skipped_synthetic_only':True}
            else:erasure=(replay or replay_application_erasure)(database,dest/'media')
            sqlite_check(database)
        else:
            # PostgreSQL restore and ledger replay occur in the separate isolated
            # database operator workflow, not on this host and never on the live DB.
            erasure={'pending_postgresql_restore_and_ledger_replay':True}
        receipt={'restored_at':now.isoformat(),'source_sha256':sha256(archive),'manifest':manifest,
            'release_ready':False,'quarantined':True,'erasure':erasure,
            'activation_performed':False,'synthetic_without_ledger':synthetic_without_ledger}
        atomic_json(dest/'RESTORE_QUARANTINED.json',receipt)
        os.replace(dest,target)
    return receipt


def prune_expired(directory:Path,key_file:Path,*,now:datetime|None=None)->dict:
    directory=no_symlinks(directory);key=read_key(key_file);now=now or utcnow();deleted=[];errors=[]
    if not directory.is_dir():raise ValueError('Backup root does not exist.')
    with tempfile.TemporaryDirectory(prefix='.prune-',dir=directory) as temp:
        for archive in sorted(directory.glob('beta-*.bsb')):
            plain=Path(temp)/'check.zip'
            try:
                unseal(archive,plain,key);manifest=validate_archive(plain)
                expires=datetime.fromisoformat(manifest['expires_at'].replace('Z','+00:00'))
                if now>=expires:archive.unlink();deleted.append(archive.name)
            except Exception:errors.append(archive.name)
            finally:plain.unlink(missing_ok=True)
    return {'deleted_expired':deleted,'not_deleted_unreadable':errors,'erasure_ledger_pruned':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);commands=p.add_subparsers(dest='command',required=True)
    key=commands.add_parser('init-key');key.add_argument('--key-file',type=Path,required=True)
    create=commands.add_parser('create')
    for flag in ('database','media','output','key-file'):create.add_argument('--'+flag,type=Path,required=True)
    create.add_argument('--mirror',type=Path);create.add_argument('--status-file',type=Path)
    create.add_argument('--retention-days',type=int,default=14)
    create.add_argument('--database-format',choices=['sqlite','postgresql'],default='sqlite')
    create.add_argument('--verified-postgres-dump',action='store_true')
    restore=commands.add_parser('restore')
    for flag in ('archive','target','key-file'):restore.add_argument('--'+flag,type=Path,required=True)
    restore.add_argument('--synthetic-without-ledger',action='store_true',help='Only for synthetic drills; never activate this restore.')
    prune=commands.add_parser('prune')
    for flag in ('directory','key-file'):prune.add_argument('--'+flag,type=Path,required=True)
    args=p.parse_args()
    try:
        if args.command=='init-key':generate_key(args.key_file);result={'created':True,'key_printed':False}
        elif args.command=='create':result=create_snapshot(args.database,args.media,args.output,args.key_file,retention_days=args.retention_days,mirror=args.mirror,status_file=args.status_file,database_format=args.database_format,verified_postgres_dump=args.verified_postgres_dump)
        elif args.command=='restore':result=restore_snapshot(args.archive,args.target,args.key_file,synthetic_without_ledger=args.synthetic_without_ledger)
        else:result=prune_expired(args.directory,args.key_file)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 2 if result.get('not_deleted_unreadable') else 0
    except Exception as exc:
        print(json.dumps({'success':False,'error':type(exc).__name__,'message':str(exc)},ensure_ascii=False),file=sys.stderr)
        return 1

if __name__=='__main__':raise SystemExit(main())