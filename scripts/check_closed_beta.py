#!/usr/bin/env python3
"""Isolated closed-beta integration check. Synthetic data only, no network providers."""
import os
import sys
import tempfile
import sqlite3
from pathlib import Path
from datetime import timedelta

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
with tempfile.TemporaryDirectory(prefix='ege-beta-') as tmp:
    os.environ.update(DATABASE_URL='sqlite:///' + tmp + '/beta.db', JWT_SECRET='synthetic-test-secret-' + os.urandom(24).hex(),
        BETA_MODE='true', BETA_LOCAL_TEST='true', BETA_RELEASE_READY='false', BETA_TTS_ENABLED='false',
        ENABLE_DEMO_LOGIN='true', PUBLICATION_MODE='development', MEDIA_DIR=tmp+'/media',
        LLM_BASE_URL='', LLM_API_KEY='', YANDEX_TTS_API_KEY='')
    from fastapi.testclient import TestClient
    from sqlalchemy import select, func
    from app.main import app
    from app.database import SessionLocal, engine
    from app.config import settings
    from app import models as m
    from app.security import hash_password, create_access_token
    from app.beta import reserve_tts, content_readiness
    from fastapi import HTTPException
    password='Synthetic-Password-123'
    def auth(token): return {'Authorization': 'Bearer '+token}
    def check(response, status=200):
        assert response.status_code == status, (response.request.method, response.request.url, response.status_code, response.text[:1000])
        return response.json()
    with TestClient(app) as c:
        def get(path, token=None, status=200): return check(c.get(path,headers=auth(token) if token else {}),status)
        def post(path, data, token=None, status=200): return check(c.post(path,json=data,headers=auth(token) if token else {}),status)
        with SessionLocal() as db:
            owner=m.User(name='Owner Test',email='owner@example.invalid',role='admin',is_owner=True,beta_cohort='test',
                password_hash=hash_password(password),consent_pdn=True,offer_accepted=True,age_category='adult_18_plus',
                docs_accepted_version=settings.LEGAL_DOCS_VERSION,referral_code='TEST-OWNER',invite_code='TEST-OWNER',parent_stats_enabled=False)
            db.add(owner);db.commit();owner_id=owner.id
            assert db.scalar(select(func.count(m.User.id))) == 1
        login=lambda email,status=200: post('/api/auth/login',{'email':email,'password':password},status=status)
        ot=login('owner@example.invalid')['token']
        options=get('/api/auth/id/options');assert options['beta'] and options['synthetic_only'] and not options['demo']
        for role in ['student','parent','admin']: post('/api/auth/demo-login',{'role':role},status=403)
        for path in ['/api/topics','/api/topics/math-1','/api/tasks','/api/practice/catalog','/api/meta/version']: get(path,status=401)
        for path in ['/api/tariffs','/api/landing/demos','/api/orders','/api/admin/finance/overview']: get(path,ot,403)
        assert 'Синтетический' in get('/api/beta/legal/privacy')['text']
        def issue(email,role='student',age='adult_18_plus',**kw):
            return post('/api/beta/invitations',dict(email=email,role=role,age_category=age,**kw),ot)
        def form(email,code='',role='student',age='adult_18_plus',**kw):
            return dict(name=email.split('@')[0],email=email,password=password,role=role,age_category=age,
                consent_pdn=True,offer_accepted=True,offer_version=settings.LEGAL_DOCS_VERSION,beta_invitation=code,**kw)
        def register(email,role='student',age='adult_18_plus',**kw):
            invite=issue(email,role,age,**kw)
            data=form(email,invite['code'],role,age)
            result=post('/api/auth/register',data)
            post('/api/auth/register',data,status=403)
            return result['token'],result['user']
        post('/api/auth/register',form('no@example.invalid'),status=403)
        post('/api/beta/invitations',dict(email='minor@example.invalid',role='student',age_category='age_14_17'),ot,400)
        inv=issue('revoked@example.invalid');check(c.delete('/api/beta/invitations/'+str(inv['id']),headers=auth(ot)))
        post('/api/auth/register',form('revoked@example.invalid',inv['code']),status=403)
        inv=issue('expired@example.invalid')
        with SessionLocal() as db:
            db.get(m.BetaInvitation,inv['id']).expires_at=m.utcnow()-timedelta(days=1);db.commit()
        post('/api/auth/register',form('expired@example.invalid',inv['code']),status=403)
        inv=issue('wrong@example.invalid')
        post('/api/auth/register',form('other@example.invalid',inv['code']),status=403)
        post('/api/auth/register',form('wrong@example.invalid',inv['code'],'parent'),status=403)
        post('/api/auth/register',form('wrong@example.invalid',inv['code'],age='age_14_17'),status=403)
        bad=form('wrong@example.invalid',inv['code']);bad['consent_pdn']=False
        post('/api/auth/register',bad,status=400)
        at,admin=register('staff@example.invalid','admin')
        get('/api/beta/accounts',at,403);get('/api/dashboard',at,403)
        p1,parent1=register('parent1@example.invalid','parent');p2,parent2=register('parent2@example.invalid','parent')
        s1,u1=register('student1@example.invalid',age='age_14_17',guardian_email='parent1@example.invalid',consent_ref='SYNTHETIC-001')
        s2,u2=register('student2@example.invalid',age='age_14_17',guardian_email='parent2@example.invalid',consent_ref='SYNTHETIC-002')
        assert not u1['parent_stats_enabled'] and not u2['parent_stats_enabled']
        assert get('/api/auth/me',s1)['user']['id']==u1['id']
        get('/api/beta/accounts',s1,403);get('/api/topics',p1,403)
        post('/api/parent/link',{'invite_code':u2['invite_code']},s1,403)
        post('/api/parent/link',{'invite_code':u2['invite_code']},p1,404)
        r1=post('/api/parent/link',{'invite_code':u1['invite_code']},p1)['request_id']
        r2=post('/api/parent/link',{'invite_code':u2['invite_code']},p2)['request_id']
        assert get('/api/parent/children',p1)['children']==[]
        post(f'/api/beta/family/{r1}/decision',{'approve':True},s1,400)
        post(f'/api/beta/family/{r1}/decision',{'approve':True,'share_statistics':True},s2,404)
        post(f'/api/beta/family/{r1}/decision',{'approve':True,'share_statistics':True},s1)
        post(f'/api/beta/family/{r2}/decision',{'approve':False},s2)
        assert not get('/api/parent/children',p2)['children']
        code=post('/api/beta/family/rotate-code',{},s2)['code']
        post('/api/parent/link',{'invite_code':u2['invite_code']},p2,404)
        r2=post('/api/parent/link',{'invite_code':code},p2)['request_id']
        post(f'/api/beta/family/{r2}/decision',{'approve':True,'share_statistics':True},s2)
        for path in ['/api/orders','/api/orders/1/confirm-demo','/api/billing/checkout']:
            post(path,{},s1,403);post(path,{},p1,403)
        print('PASS invitations, isolated roles, two-family consent, no billing/guest',flush=True)
        topics=get('/api/topics',s1);assert len(topics)==52 and all(t['accessible_by_tariff'] and t['attempts_total']==0 for t in topics)
        tracks={(t['exam_type'],t['subject']) for t in topics};assert len(tracks)==4
        segments=0
        for topic in topics:
            detail=get('/api/topics/'+topic['topic_id'],s1)
            assert len(detail['practice_tasks'])==3 and all(not seg.get('withdrawn') for seg in detail['lecture']['segments'])
            segments+=len(detail['lecture']['segments'])
        assert segments==484,segments
        first=get('/api/topics/math-1',s1);task=first['practice_tasks'][0];tid=task['id']
        with SessionLocal() as db:
            t=db.get(m.Task,tid);correct=t.correct_answer if hasattr(t,'correct_answer') else t.answer
        post(f'/api/tasks/{tid}/attempt',{'answer':str(correct)},s1)
        post(f'/api/tasks/{tid}/attempt',{'answer':'__wrong__'},s2)
        a=get('/api/topics',s1);b=get('/api/topics',s2)
        assert next(x for x in a if x['topic_id']=='math-1')['attempts_total']==1
        assert next(x for x in b if x['topic_id']=='math-1')['attempts_total']==1
        assert get('/api/parent/children',p1)['children'][0]['id']==u1['id']
        assert get('/api/parent/children',p2)['children'][0]['id']==u2['id']
        post('/api/topics/math-1/lecture-complete',{},s1)
        test=get('/api/topics/math-1/test',s1)
        assert test['tasks']
        def answers(tasks):
            with SessionLocal() as db: return [{'task_id':t['id'],'answer':db.get(m.Task,t['id']).answer} for t in tasks]
        diag=get('/api/diagnostic/start',s1);assert diag['tasks']
        post('/api/diagnostic/submit',{'exam_type':'ege','answers':answers(diag['tasks'])},s1)
        assert get('/api/route',s1)
        result=post('/api/topics/math-1/test/submit',{'assessment_id':test['assessment_id'],'answers':answers(test['tasks'])},s1)
        assert result['score_pct']==100,result
        with SessionLocal() as db:
            review=db.scalar(select(m.SpacedReview).where(m.SpacedReview.user_id==u1['id'],m.SpacedReview.topic_id=='math-1'))
            assert review is not None
            review.next_review_at=m.utcnow()-timedelta(days=1);db.commit()
        assert any(p['kind']=='review' for p in get('/api/dashboard',s1)['today_plan'])
        for exam_type,subject in sorted(tracks):
            exam=post('/api/exams/start',{'exam_type':exam_type,'subject':subject,'mode':'quick'},s1)
            assert exam['score_kind']=='training_percent' and exam['tasks']
            result=post(f'/api/exams/{exam["exam_id"]}/submit',{'answers':answers(exam['tasks'])},s1)
            assert result['score_kind']=='training_percent'
        assert get('/api/admin/overview',ot)['cohort']=='test'
        assert get('/api/admin/funnel',ot)['students_total']==2
        print('PASS diagnostic, route, control, spaced review, 4 training mock tracks, cohort analytics',flush=True)
        print(f'PASS {len(topics)} topics, {segments} segments, four tracks, independent progress',flush=True)
        # Notification privacy: inject a stale report to exercise filtering after revocation.
        with SessionLocal() as db:
            db.add(m.Notification(user_id=parent1['id'],child_id=u1['id'],kind='system',title='TEST-REPORT',body='synthetic',action_tab='parent'));db.commit()
        assert any(n['title']=='TEST-REPORT' for n in get('/api/notifications',p1)['items'])
        check(c.patch('/api/profile',json={'parent_stats_enabled':False},headers=auth(s1)))
        assert not any(n['title']=='TEST-REPORT' for n in get('/api/notifications',p1)['items'])
        check(c.delete(f'/api/parent/children/{parent1["id"]}',headers=auth(s1)))
        assert not get('/api/parent/children',p1)['children']
        assert get('/api/parent/children',p2)['children']
        feedback=post('/api/feedback',dict(area='lectures',rating=3,message='Test contact test@example.invalid',topic_id='math-1',segment_id=first['lecture']['segments'][0]['id'],second=2.5),s1)
        with SessionLocal() as db:
            lead=db.get(m.Lead,feedback['id']);assert 'test@example.invalid' not in lead.message and lead.meta['second']==2.5 and lead.meta['cohort']=='test'
            assert not lead.name and not lead.email and lead.meta['app_version']
        post('/api/feedback',dict(area='tasks',rating=3,message='Test mismatch',topic_id='bad',task_id=tid),s1,400)
        post('/api/tts',dict(mascot='pifagor',text='synthetic'),s1,503)
        get('/api/beta/spend',ot)
        print('PASS contextual feedback, withdrawal, TTS unavailable fallback',flush=True)
        # Check atomic reservations without contacting any provider.
        settings.BETA_LOCAL_TEST=False;settings.BETA_TTS_ENABLED=True;settings.BETA_TTS_MAX_KOPEKS=5
        settings.BETA_USER_DAILY_LIMIT_KOPEKS=10;settings.BETA_DAILY_LIMIT_KOPEKS=15
        with SessionLocal() as db:
            reserve_tts(db,db.get(m.User,u1['id']),2)
            try: reserve_tts(db,db.get(m.User,u1['id']),1)
            except HTTPException as e: assert e.status_code==429
            else: raise AssertionError('per-user limit not enforced')
            reserve_tts(db,db.get(m.User,u2['id']),1)
            try: reserve_tts(db,db.get(m.User,u2['id']),1)
            except HTTPException as e: assert e.status_code==429
            else: raise AssertionError('global limit not enforced')
            assert db.scalar(select(m.BetaDailySpend.reserved_kopeks).where(m.BetaDailySpend.user_id==0))==15
        settings.BETA_LOCAL_TEST=True;settings.BETA_TTS_ENABLED=False
        # Real release still fails content readiness on unapproved drafts.
        with SessionLocal() as db:
            ready=content_readiness(db);assert not ready['ready'] and ready['blocked_topics']
        check(c.patch(f'/api/beta/accounts/{u1["id"]}',json={'active':False},headers=auth(ot)))
        get('/api/auth/me',s1,401);login('student1@example.invalid',401)
        post(f'/api/beta/accounts/{u1["id"]}/reset-progress',{'confirm':True},ot)
        check(c.patch(f'/api/beta/accounts/{u1["id"]}',json={'active':True},headers=auth(ot)))
        get('/api/auth/me',s1,401)
        new=login('student1@example.invalid')['token'];get('/api/auth/me',new)
        assert next(x for x in get('/api/topics',new) if x['topic_id']=='math-1')['attempts_total']==0
        assert next(x for x in get('/api/topics',s2) if x['topic_id']=='math-1')['attempts_total']==1
        post(f'/api/beta/accounts/{u1["id"]}/revoke-sessions',{},ot);get('/api/auth/me',new,401)
        print('PASS budget, strict content readiness, disable/reset/re-enable/revoke isolation',flush=True)
    engine.dispose()
    with sqlite3.connect(tmp+'/beta.db') as source, sqlite3.connect(tmp+'/restore.db') as restored:
        source.backup(restored)
        assert restored.execute('PRAGMA integrity_check').fetchone()==('ok',)
        for table in ('users','beta_invitations','beta_family_requests','attempts','topics'):
            assert restored.execute('SELECT count(*) FROM '+table).fetchone()==source.execute('SELECT count(*) FROM '+table).fetchone()
    print('PASS SQLite backup and restoration; ALL CLOSED BETA CHECKS PASSED',flush=True)
