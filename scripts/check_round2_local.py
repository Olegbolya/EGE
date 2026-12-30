#!/usr/bin/env python3
"""Synthetic local concurrency, real printed OCR and quarantined restoration.

Does not measure production PostgreSQL/container/TLS/real-device capacity.
All accounts, media, keys and snapshots are disposable. No real data is accessed.
"""
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, Lock
from time import perf_counter
from collections import defaultdict
from datetime import timedelta
import hashlib, importlib.util, json, os, sqlite3, sys, tempfile
from cryptography.fernet import Fernet
ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=Path(os.environ.get('BETA_QA_EVIDENCE_DIR',ROOT/'delivery/round2/evidence'))
EVIDENCE.mkdir(parents=True,exist_ok=True)


def main():
    with tempfile.TemporaryDirectory(prefix='bezshpor-round2-local-') as name:
        temp=Path(name);media=temp/'media';media.mkdir(mode=0o700)
        os.environ.update(DATABASE_URL='sqlite:///'+str(temp/'beta.db'),JWT_SECRET='synthetic-'+os.urandom(24).hex(),
            BETA_MODE='true',BETA_LOCAL_TEST='true',BETA_RELEASE_READY='false',BETA_TTS_ENABLED='false',
            PUBLICATION_MODE='development',MEDIA_DIR=str(media),LLM_BASE_URL='',LLM_API_KEY='',YANDEX_TTS_API_KEY='',
            BETA_ERASURE_LEDGER_DIR=str(temp/'independent-ledger'),BETA_ERASURE_LEDGER_KEY=Fernet.generate_key().decode())
        sys.path.insert(0,str(ROOT/'backend'))
        from fastapi.testclient import TestClient
        from sqlalchemy import select,func
        from app.main import app
        from app.database import SessionLocal,engine
        from app import models as m
        from app.config import settings
        from app.security import hash_password,create_access_token
        from app.privacy import ledger_config
        ledger_config()
        samples=defaultdict(list);lock=Lock();participants=[];group_size=12;rounds=3
        public_paths=['docker-compose.yml','site/index.html','site/landing.js','site/landing.css']
        before={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in public_paths if (ROOT/p).is_file()}
        with TestClient(app) as client:
            password_hash=hash_password('Synthetic-Load-Password-123')
            tracks=[('ege','math','math-1'),('ege','inf','inf-1'),('oge','math','oge-math-1'),('oge','inf','oge-inf-1')]
            with SessionLocal() as db:
                for i in range(group_size):
                    exam,subject,topic=tracks[i%4]
                    user=m.User(name=f'Synthetic Load {i}',email=f'load{i}@example.invalid',role='student',
                        password_hash=password_hash,beta_cohort='test',beta_access_until=m.utcnow()+timedelta(days=7),exam_type=exam,subjects=[subject],
                        consent_pdn=True,offer_accepted=True,age_category='adult_18_plus',
                        docs_accepted_version=settings.LEGAL_DOCS_VERSION,referral_code=f'LOAD-{i}',invite_code=f'LOAD-{i}')
                    db.add(user);db.flush();participants.append((user.id,exam,subject,topic,create_access_token(user.id,'student')))
                db.commit()
            start=Barrier(group_size)
            def run_person(item):
                uid,exam,subject,topic,token=item;headers={'Authorization':'Bearer '+token}
                def request(label,method,path,body=None):
                    t=perf_counter();r=client.request(method,path,headers=headers,json=body)
                    duration=round((perf_counter()-t)*1000,3)
                    with lock:samples[label].append(duration)
                    assert r.status_code==200,(label,r.status_code,r.text[:500])
                    return r.json()
                start.wait(timeout=20)
                lesson=request('lesson','GET','/api/topics/'+topic)
                task_id=lesson['practice_tasks'][0]['id']
                with SessionLocal() as db:answer=db.get(m.Task,task_id).answer
                draft=request('exam_start','POST','/api/exams/start',{'subject':subject,'exam_type':exam,'mode':'quick'})
                eid=draft['exam_id'] if 'exam_id' in draft else draft['id']
                task=str(draft['tasks'][0]['id'])
                for round_no in range(rounds):
                    request('save_answer','POST',f'/api/tasks/{task_id}/attempt',{'answer':str(answer)})
                    request('save_draft','PUT',f'/api/exams/{eid}/draft',{'answers':[{'task_id':int(task),'answer':str(round_no)}],'expected_revision':round_no})
                code=request('python','POST','/api/code/run',{'code':'n=int(input())\nprint(sum(range(n+1)))','stdin':str(uid)})
                assert code.get('stdout','').strip()==str(uid*(uid+1)//2),code
                saved=request('restore_draft','GET',f'/api/exams/{eid}')
                assert saved['answers'][task]==str(rounds-1)
                return {'user_id':uid,'exam_id':eid,'topic_id':topic}
            t=perf_counter()
            with ThreadPoolExecutor(max_workers=group_size) as pool:results=list(pool.map(run_person,participants))
            elapsed=round(perf_counter()-t,3)
            with SessionLocal() as db:
                counts={uid:db.scalar(select(func.count(m.Attempt.id)).where(m.Attempt.user_id==uid)) for uid,*_ in participants}
                assert set(counts.values())=={rounds},counts
                for result in results:
                    assert db.get(m.MockExam,result['exam_id']).user_id==result['user_id']
            def percentile(items,p):
                values=sorted(items);return values[max(0,min(len(values)-1,int((len(values)-1)*p)))]
            report={'scope':'synthetic in-process FastAPI + temporary SQLite; NOT agreed pilot capacity',
                'group_size':group_size,'group_size_approved_by_owner':False,'tracks':4,'rounds_per_person':rounds,
                'attempts_expected':group_size*rounds,'attempts_saved':sum(counts.values()),'drafts_restored':len(results),
                'python_runs':len(samples['python']),'request_count':sum(len(v) for v in samples.values()),'elapsed_seconds':elapsed,
                'latency_ms':{k:{'n':len(v),'p50':percentile(v,.5),'p95':percentile(v,.95),'max':max(v)} for k,v in samples.items()},
                'lost_results':0,'http_5xx':0,'production_network_tested':False,'production_postgresql_tested':False}
            (EVIDENCE/'synthetic-load.json').write_text(json.dumps(report,indent=2))
            print('PASS 12 concurrent synthetic learners, 4 tracks, 36 attempts, 36 draft writes, 12 Python runs; no lost results',flush=True)
        # A real, single OCR invocation on controlled PRINTED text, not handwriting.
        from PIL import Image,ImageDraw,ImageFont
        import app.code_sandbox as sandbox
        sys.modules['code_sandbox']=sandbox
        spec=importlib.util.spec_from_file_location('round2_beta_tools',ROOT/'backend/beta_tools.py')
        tools=importlib.util.module_from_spec(spec);spec.loader.exec_module(tools)
        font_paths=[Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),Path('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf')]
        font_path=next((p for p in font_paths if p.is_file()),None)
        if font_path is None:raise RuntimeError('A local Latin font is required for the printed OCR test; never package it.')
        image=Image.new('RGB',(1000,240),'white');draw=ImageDraw.Draw(image)
        draw.text((40,40),'12 + 7 = 19\nANSWER: 19',font=ImageFont.truetype(str(font_path),54),fill='black',spacing=20)
        image_path=EVIDENCE/'printed-ocr-input.png';image.save(image_path)
        text=tools.recognize(image_path.read_bytes())
        assert '19' in text and '12' in text and 'ANSWER' in text,text
        (EVIDENCE/'printed-ocr.json').write_text(json.dumps({'scope':'one real local Tesseract call; controlled printed Latin text',
            'recognized_text':text,'formula_not_graded':True,'handwriting_not_tested':True,'real_phone_photos_not_tested':True},indent=2))
        print('PASS real printed OCR: text recognized; no automatic grading',flush=True)
        # Recovery is always to a fresh directory, with independent erasure replay.
        import beta_snapshot as snap
        (media/'synthetic-lesson.txt').write_text('Synthetic media for recovery drill; no participant content.')
        key=temp/'independent-key/backup.key';snap.generate_key(key)
        backup=snap.create_snapshot(temp/'beta.db',media,temp/'copies',key,status_file=temp/'monitor/status.json')
        with closing(sqlite3.connect(temp/'beta.db')) as db, db:
            old_name=db.execute('SELECT name FROM users ORDER BY id LIMIT 1').fetchone()[0]
            count=db.execute('SELECT count(*) FROM attempts').fetchone()[0]
            db.execute("UPDATE users SET name='Synthetic post-snapshot change' WHERE id=(SELECT min(id) FROM users)");db.commit()
        receipt=snap.restore_snapshot(temp/'copies'/backup['snapshot'],temp/'restored',key)
        restored=temp/'restored/database/backup.sqlite'
        with closing(sqlite3.connect(restored)) as db, db:
            assert db.execute('SELECT name FROM users ORDER BY id LIMIT 1').fetchone()[0]==old_name
            assert db.execute('SELECT count(*) FROM attempts').fetchone()[0]==count
            assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        assert (temp/'restored/media/synthetic-lesson.txt').read_bytes()==(media/'synthetic-lesson.txt').read_bytes()
        assert receipt['quarantined'] and not receipt['release_ready'] and not receipt['activation_performed']
        after={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in before};assert before==after
        (EVIDENCE/'local-recovery.json').write_text(json.dumps({'scope':'local SQLite/media recovery only; not live code rollback',
            'encrypted':True,'integrity_verified':True,'accounts_preserved':group_size,'attempts_preserved':count,
            'media_restored':True,'erasure_ledger_replayed':True,'erasure_result':receipt['erasure'],
            'quarantined':True,'release_ready':False,'public_site_hashes_unchanged':before==after,
            'offsite_verified':False,'code_rollback_not_tested':True},indent=2))
        print('PASS encrypted local recovery + mandatory ledger replay; public site sources unchanged; NOT offsite or code rollback',flush=True)
        engine.dispose()

if __name__=='__main__':main()