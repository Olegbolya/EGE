#!/usr/bin/env python3
"""Disposable code update/rollback + encrypted SQLite recovery under STRICT gates.

Does not touch a deployed instance, the main site, offsite storage or PostgreSQL.
The preceding ZIP is supplied by the operator; no bundled historical executable.
"""
from contextlib import closing
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, shutil, socket, sqlite3, stat, subprocess, sys, tempfile, time, urllib.error, urllib.request, zipfile
ROOT=Path(__file__).resolve().parents[1]
FONT_SUFFIXES={'.ttf','.otf','.woff','.woff2','.eot'}
EXCLUDED={'.git','node_modules','__pycache__','.pytest_cache','.venv','venv','build','delivery','.beta-local'}


def code_file(path):
    p=PurePosixPath(path)
    return (bool(p.parts) and p.parts[0] in ('backend','site','scripts') and not set(p.parts)&EXCLUDED
        and p.suffix.lower() not in FONT_SUFFIXES|{'.db','.sqlite','.sqlite3','.pyc'}
        and not p.name.startswith('.env'))


def copy_archive(archive,dest):
    with zipfile.ZipFile(archive) as z:
        names=set()
        for info in z.infolist():
            parts=PurePosixPath(info.filename).parts
            if info.is_dir():continue
            if not parts or parts[0]!='EGE-main':raise ValueError('Expected EGE-main archive root')
            relative=PurePosixPath(*parts[1:])
            if relative.is_absolute() or '..' in relative.parts or '\\' in str(relative) or ':' in str(relative) or any(ord(c)<32 for c in str(relative)) or stat.S_ISLNK(info.external_attr>>16):
                raise ValueError('Unsafe archive path')
            if not code_file(relative):continue
            if str(relative) in names:raise ValueError('Duplicate code path')
            names.add(str(relative));target=dest/relative;target.parent.mkdir(parents=True,exist_ok=True)
            if info.file_size>50*1024*1024:raise ValueError('Unexpected oversized code file')
            target.write_bytes(z.read(info))
    if not (dest/'backend/app/main.py').is_file():raise ValueError('Missing application entrypoint')


def hashes(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file() and code_file(p.relative_to(root).as_posix())}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous-archive',type=Path,required=True)
    parser.add_argument('--evidence',type=Path,default=ROOT/'delivery/round3/evidence/recovery')
    args=parser.parse_args();args.evidence.mkdir(parents=True,exist_ok=True)
    public=['site/index.html','site/landing.js','site/landing.css','docker-compose.yml']
    main_before={x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest() for x in public if (ROOT/x).is_file()}
    from run_beta_local import local_environment
    import beta_snapshot as snap
    with tempfile.TemporaryDirectory(prefix='bezshpor-release-drill-') as name:
        tmp=Path(name);old=tmp/'release-old';new=tmp/'release-new'
        copy_archive(args.previous_archive,old)
        for p in ROOT.rglob('*'):
            if p.is_file() and code_file(p.relative_to(ROOT).as_posix()):
                out=new/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
        old_hash=hashes(old);new_hash=hashes(new)
        assert old_hash!=new_hash,'The two releases must differ'
        data=tmp/'data';env=local_environment(data)
        env.update(BETA_LOCAL_TEST='false',PUBLICATION_MODE='commercial',PUBLIC_BASE_URL='https://beta.example.invalid',
                   CORS_ORIGINS='https://beta.example.invalid',BETA_ERASURE_POLICY_REF='SYNTHETIC-DRILL-NOT-LEGAL-APPROVAL',BETA_RELEASE_READY='false',PYTHONDONTWRITEBYTECODE='1')
        os.environ.update(env);(data/'media').mkdir(mode=0o700,exist_ok=True)
        (data/'media/synthetic.txt').write_text('Synthetic original media')
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));base=f'http://127.0.0.1:{port}'
        logs=(args.evidence/'uvicorn-releases.log').open('w');process=None
        def request(path,method='GET',body=None,token=None,expect=200):
            headers={'Content-Type':'application/json'}
            if token:headers['Authorization']='Bearer '+token
            req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
            try:
                with opener.open(req,timeout=60) as r:status=r.status;value=json.load(r)
            except urllib.error.HTTPError as error:status=error.code;value=json.load(error)
            assert status==expect,(path,status,value)
            return value
        def stop():
            nonlocal process
            if process and process.poll() is None:
                process.terminate()
                try:process.wait(timeout=20)
                except subprocess.TimeoutExpired:process.kill();process.wait(timeout=10)
            process=None
        def start(release,database=None,media=None):
            nonlocal process
            assert process is None,'Stop the previous API before changing code/data'
            run_env=os.environ.copy();run_env.update(PYTHONPATH=str(release/'backend'))
            if database:run_env['DATABASE_URL']='sqlite:///'+str(database)
            if media:run_env['MEDIA_DIR']=str(media)
            process=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port),'--no-access-log'],
                cwd=release/'backend',env=run_env,stdout=logs,stderr=logs)
            for _ in range(240):
                if process.poll() is not None:raise RuntimeError('Release failed to start; inspect uvicorn-releases.log')
                try:
                    if request('/api/health')['db']=='ok':return
                except (OSError,ValueError):pass
                time.sleep(.25)
            raise TimeoutError('Release startup timeout')
        def gate_check(token):
            request('/api/topics',expect=401);request('/api/orders',expect=403);request('/docs',expect=404)
            ready=request('/api/beta/readiness',token=token)
            assert ready['synthetic_only'] is False and ready['release_acknowledged'] is False
            assert ready['content']['ready'] is False
            request('/api/beta/invitations','POST',{'email':'not-issued@example.invalid','role':'student','age_category':'adult_18_plus'},token,403)
            return {'strict_commercial':True,'beta_gate_enabled':True,'release_ready':False,'guests_denied':True,'invitations_denied':True,'payments_denied':True}
        try:
            start(old)
            sys.path.insert(0,str(ROOT/'backend'))
            from app.database import SessionLocal,engine
            from app import models as m
            from app.security import hash_password
            from app.privacy import ledger_config
            ledger_config()
            with SessionLocal() as db:
                for i,role in ((1,'admin'),(2,'student')):
                    db.add(m.User(name=f'Synthetic before {i}',email=f'drill{i}@example.invalid',role=role,is_owner=i==1,beta_cohort='beta',
                        password_hash=hash_password('Synthetic-Release-Password-123'),referral_code=f'DRILL-{i}',invite_code=f'DRILL-{i}'))
                db.commit()
            token=request('/api/auth/login','POST',{'email':'drill1@example.invalid','password':'Synthetic-Release-Password-123'})['token']
            stages=[{'stage':'old-release',**gate_check(token)}];stop();engine.dispose()
            key=tmp/'independent-key/backup.key';snap.generate_key(key)
            snapshot=snap.create_snapshot(data/'beta.db',data/'media',tmp/'copies',key)
            # Both backend and beta-only frontend are updated in a new directory.
            subprocess.run([sys.executable,str(new/'scripts/build_beta_site.py'),'--output',str(tmp/'beta-only-bundle')],check=True,stdout=subprocess.DEVNULL)
            start(new);stages.append({'stage':'new-release',**gate_check(token)});stop()
            with closing(sqlite3.connect(data/'beta.db')) as db, db:
                db.execute("UPDATE users SET name='Synthetic after update' WHERE email='drill2@example.invalid'");db.commit()
            (data/'media/synthetic.txt').write_text('Synthetic post-update media')
            receipt=snap.restore_snapshot(tmp/'copies'/snapshot['snapshot'],tmp/'restored',key)
            restored=tmp/'restored/database/backup.sqlite'
            with closing(sqlite3.connect(restored)) as db, db:
                assert db.execute("SELECT name FROM users WHERE email='drill2@example.invalid'").fetchone()==('Synthetic before 2',)
                assert db.execute('SELECT count(*) FROM users').fetchone()==(2,)
                assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
            assert (tmp/'restored/media/synthetic.txt').read_text()=='Synthetic original media'
            assert receipt['quarantined'] and not receipt['release_ready'] and not receipt['activation_performed']
            start(old,restored,tmp/'restored/media');stages.append({'stage':'rollback-old-code-restored-data',**gate_check(token)});stop()
            assert hashes(old)==old_hash and hashes(new)==new_hash,'Code mutated during drill'
            assert main_before=={x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest() for x in main_before}
            report={'scope':'disposable strict-gate rehearsal with two real source releases over loopback HTTP; NOT live deployment',
                'previous_archive_sha256':snap.sha256(args.previous_archive),'old_release_files':len(old_hash),'new_release_files':len(new_hash),
                'code_updated_and_rolled_back':True,'restored_users':2,'media_restored':True,'database_integrity':True,
                'backup_authenticated_encryption':True,'erasure_ledger_replay':receipt['erasure'],'quarantined':True,
                'main_site_hashes_unchanged':main_before,'stages':stages,'live_server':False,'postgresql':False,'offsite_backup':False,'tls':False}
            (args.evidence/'release-recovery.json').write_text(json.dumps(report,indent=2))
            (args.evidence/'old-code-sha256.json').write_text(json.dumps(old_hash,indent=2))
            (args.evidence/'new-code-sha256.json').write_text(json.dumps(new_hash,indent=2))
            print('PASS old -> new -> old+restored data, real HTTP, STRICT commercial gates, invitations/payment/guest denied, public site unchanged',flush=True)
        finally:stop();logs.close()

if __name__=='__main__':main()
