#!/usr/bin/env python3
"""Real loopback HTTP + process restart. Not TLS, browser navigation or phone QA."""
from pathlib import Path
from datetime import timedelta
from itertools import product
import json, os, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=Path(os.environ.get('BETA_QA_EVIDENCE_DIR',ROOT/'delivery/round3/evidence/http'))
EVIDENCE.mkdir(parents=True,exist_ok=True)


def main():
    with tempfile.TemporaryDirectory(prefix='bezshpor-round3-http-') as name:
        data=Path(name)
        from run_beta_local import local_environment
        os.environ.update(local_environment(data))
        os.environ['PYTHONPATH']=str(ROOT/'backend')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        base=f'http://127.0.0.1:{port}'
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        def request(path,method='GET',body=None,token=None,expect=200):
            raw=json.dumps(body).encode() if body is not None else None
            headers={'Content-Type':'application/json'}
            if token:headers['Authorization']='Bearer '+token
            req=urllib.request.Request(base+path,data=raw,headers=headers,method=method)
            try:
                with opener.open(req,timeout=40) as response:
                    status=response.status;result=json.load(response)
            except urllib.error.HTTPError as error:
                status=error.code;result=json.load(error)
            assert status==expect,(path,status,result)
            return result
        process=None
        logs=(EVIDENCE/'uvicorn-synthetic.log').open('w')
        def start():
            nonlocal process
            process=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1',
                '--port',str(port),'--no-access-log'],cwd=ROOT/'backend',env=os.environ.copy(),stdout=logs,stderr=logs)
            for _ in range(240):
                if process.poll() is not None:raise RuntimeError('Test HTTP server failed; inspect log')
                try:
                    health=request('/api/health')
                    if health['db']=='ok':return
                except (OSError,ValueError):pass
                time.sleep(.25)
            raise TimeoutError('Local test server did not become ready')
        def stop():
            nonlocal process
            if process and process.poll() is None:
                process.terminate()
                try:process.wait(timeout=20)
                except subprocess.TimeoutExpired:process.kill();process.wait(timeout=10)
            process=None
        try:
            start()
            sys.path.insert(0,str(ROOT/'backend'))
            from app.database import SessionLocal,engine
            from app import models as m
            from app.config import settings
            from app.security import hash_password
            with SessionLocal() as db:
                student=m.User(name='HTTP Synthetic',email='http-student@example.invalid',role='student',
                    password_hash=hash_password('Synthetic-Http-Password-123'),referral_code='HTTP-TEST',invite_code='HTTP-TEST',
                    beta_cohort='test',beta_access_until=m.utcnow()+timedelta(days=2),consent_pdn=True,offer_accepted=True,
                    age_category='adult_18_plus',docs_accepted_version=settings.LEGAL_DOCS_VERSION,subjects=['math','inf'])
                db.add(student);db.commit();uid=student.id
            token=request('/api/auth/login','POST',{'email':'http-student@example.invalid','password':'Synthetic-Http-Password-123'})['token']
            request('/api/exams/history',expect=401)
            sessions=[]
            for subject,exam_type,mode in product(('math','inf'),('ege','oge'),('quick','full')):
                exam=request('/api/exams/start','POST',{'subject':subject,'exam_type':exam_type,'mode':mode},token)
                with SessionLocal() as db:answer=db.get(m.Task,exam['tasks'][0]['id']).answer
                request(f"/api/exams/{exam['exam_id']}/draft",'PUT',{
                    'answers':[{'task_id':exam['tasks'][0]['id'],'answer':answer}],'expected_revision':0},token)
                sessions.append((subject,exam_type,mode,exam,answer))
            stop();start()  # No browser cache or TestClient can mask this process restart.
            reports=[]
            for subject,exam_type,mode,issued,answer in sessions:
                eid=issued['exam_id'];tid=str(issued['tasks'][0]['id'])
                restored=request(f'/api/exams/{eid}',token=token)
                assert restored['tasks']==issued['tasks']
                assert restored['answers']=={tid:answer} and restored['draft_revision']==1
                assert restored['deadline_at']==issued['deadline_at'] and restored['elapsed_sec']>=issued['elapsed_sec']
                assert restored['score_kind']=='training_percent'
                # Stale edits remain rejected over real HTTP.
                request(f'/api/exams/{eid}/draft','PUT',{'answers':[],'expected_revision':0},token,expect=409)
                result=request(f'/api/exams/{eid}/submit','POST',{'answers':[],'expected_revision':1,'elapsed_sec':0},token)
                assert result['correct_count']==1
                again=request(f'/api/exams/{eid}/submit','POST',{'answers':[]},token)
                assert again['correct_count']==1 and again['bonus_awarded']==0
                reports.append({'subject':subject,'exam_type':exam_type,'mode':mode,'tasks':len(issued['tasks']),
                    'draft_restored':True,'same_deadline':True,'same_tasks':True,'stale_write_rejected':True,
                    'completion_idempotent':True,'correct_count':1,'score_kind':restored['score_kind']})
            history=request('/api/exams/history',token=token)
            assert {row['exam_id'] for row in history}=={x[3]['exam_id'] for x in sessions}
            assert not request('/api/exams/active',token=token)['items']
            with SessionLocal() as db:
                # The actual saved actor survives server shutdown/restart.
                assert db.get(m.User,uid).email=='http-student@example.invalid'
            # Optional finite local load rehearsal. No real families or providers.
            if os.environ.get('BETA_QA_LOAD') == 'true':
                from concurrent.futures import ThreadPoolExecutor
                import httpx
                users=[]
                with SessionLocal() as db:
                    shared_hash=hash_password('Synthetic-Load-Password-123')
                    for i in range(10):
                        email=f'load-{i}@example.invalid';users.append(email)
                        db.add(m.User(name=f'Synthetic Load {i}',email=email,role='student',
                            password_hash=shared_hash,referral_code=f'LOAD-{i}',invite_code=f'LOAD-{i}',
                            beta_cohort='test',beta_access_until=m.utcnow()+timedelta(days=2),
                            consent_pdn=True,offer_accepted=True,age_category='adult_18_plus',
                            docs_accepted_version=settings.LEGAL_DOCS_VERSION,subjects=['math','inf']))
                    db.commit()
                tokens=[request('/api/auth/login','POST',{'email':email,'password':'Synthetic-Load-Password-123'})['token'] for email in users]
                def load_actor(actor):
                    observations=[]
                    with httpx.Client(base_url=base,headers={'Authorization':'Bearer '+tokens[actor]},trust_env=False,timeout=20) as client:
                        for n in range(30):
                            path=('/api/topics','/api/exams/history','/api/exams/active')[n%3]
                            start_at=time.perf_counter();response=client.get(path)
                            observations.append({'actor':actor,'path':path,'status':response.status_code,'milliseconds':round((time.perf_counter()-start_at)*1000,3)})
                    return observations
                start_at=time.perf_counter()
                with ThreadPoolExecutor(max_workers=10) as pool:
                    observations=[row for batch in pool.map(load_actor,range(10)) for row in batch]
                elapsed=time.perf_counter()-start_at
                timings=sorted(r['milliseconds'] for r in observations)
                failures=[r for r in observations if r['status']!=200]
                load_report={'scope':'Local loopback SQLite, 10 synthetic users, authenticated reads only; not production capacity or real voice/LLM concurrency',
                    'users':10,'requests':len(observations),'failures':len(failures),'duration_seconds':round(elapsed,3),
                    'requests_per_second':round(len(observations)/elapsed,2),'p50_ms':timings[len(timings)//2],
                    'p95_ms':timings[int(len(timings)*.95)-1],'max_ms':max(timings),'observations':observations,
                    'production_load_approved':False,'audio_load':False,'llm_load':False}
                (EVIDENCE/'local-load-10-users.json').write_text(json.dumps(load_report,indent=2))
                assert not failures,failures
                print('PASS 300 authenticated reads, 10 synthetic concurrent users; local only',flush=True)
            report={'scope':'real loopback HTTP to uvicorn, temporary SQLite, actual process restart',
                    'modes':reports,'history_count':len(history),'guest_denied':True,
                    'browser_navigation':False,'tls':False,'real_devices':False,'live_release':False}
            (EVIDENCE/'eight-modes-http-restart.json').write_text(json.dumps(report,indent=2))
            print('PASS 8 modes over actual HTTP: draft persistence across process restart, server deadlines, stale writes, idempotent finish, history.')
            engine.dispose()
        finally:
            stop();logs.close()


if __name__=='__main__':main()
