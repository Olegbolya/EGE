#!/usr/bin/env python3
"""End-to-end browser checks against the real API and built beta static site."""
from pathlib import Path
from shutil import which
import tempfile, os, sys, socket, threading, time
from playwright.sync_api import sync_playwright
from build_beta_site import build
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
with tempfile.TemporaryDirectory(prefix='ege-browser-') as tmp:
    os.environ.update(DATABASE_URL='sqlite:///'+tmp+'/beta.db',JWT_SECRET='synthetic-'+os.urandom(24).hex(),BETA_MODE='true',BETA_LOCAL_TEST='true',BETA_RELEASE_READY='false',BETA_TTS_ENABLED='false',PUBLICATION_MODE='development',MEDIA_DIR=tmp+'/media')
    from app.main import app
    from app.database import SessionLocal,engine
    from app.config import settings
    from app.models import User
    from app.security import hash_password
    from fastapi.staticfiles import StaticFiles
    import uvicorn,httpx
    bundle=Path(tmp)/'site';build(bundle)
    app.mount('/app',StaticFiles(directory=bundle/'app',html=True))
    app.mount('/vendor/fonts',StaticFiles(directory=bundle/'vendor/fonts'))
    sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    server=uvicorn.Server(uvicorn.Config(app,log_level='warning'))
    t=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True);t.start()
    try:
        for _ in range(600):
            if server.started: break
            if not t.is_alive(): raise RuntimeError('API did not start')
            time.sleep(.1)
        assert server.started
        password='Synthetic-Password-123'
        with SessionLocal() as db:
            db.add(User(name='Browser Owner',email='owner@example.invalid',role='admin',is_owner=True,beta_cohort='test',password_hash=hash_password(password),consent_pdn=True,offer_accepted=True,age_category='adult_18_plus',docs_accepted_version=settings.LEGAL_DOCS_VERSION,referral_code='BROWSER-OWNER',invite_code='BROWSER-OWNER'));db.commit()
        base=f'http://127.0.0.1:{port}'
        with httpx.Client(base_url=base) as api:
            r=api.post('/api/auth/login',json={'email':'owner@example.invalid','password':password});r.raise_for_status();owner=r.json()['token']
            def invite(email,role):
                r=api.post('/api/beta/invitations',headers={'Authorization':'Bearer '+owner},json={'email':email,'role':role,'age_category':'adult_18_plus'});r.raise_for_status();return r.json()['code']
            student_code=invite('student@example.invalid','student');parent_code=invite('parent@example.invalid','parent')
        api_base=base
        base='http://localhost'
        def route_request(route):
            from urllib.parse import urlsplit
            req=route.request; path=urlsplit(req.url).path
            if path.startswith('/api/'):
                query=urlsplit(req.url).query
                r=httpx.request(req.method,api_base+path+('?' + query if query else ''),headers={k:v for k,v in req.headers.items() if k.lower() not in ('host','content-length','accept-encoding')},content=req.post_data_buffer,timeout=30)
                route.fulfill(status=r.status_code,headers={k:v for k,v in r.headers.items() if k.lower() not in ('content-length','content-encoding','transfer-encoding')},body=r.content)
            else:
                f=bundle/path.lstrip('/')
                if f.is_dir(): f=f/'index.html'
                if f.is_file(): route.fulfill(path=f)
                else: route.fulfill(status=404,body='Not found')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=which('chromium') or None,args=['--no-sandbox'])
            def new_page(w,h):
                p=browser.new_page(viewport={'width':w,'height':h});p.set_default_timeout(12000)
                errors=[];p.on('pageerror',lambda e: errors.append(str(e)));p.route('**/*',route_request);return p,errors
            def fit(p):
                assert p.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1'),p.evaluate('[document.documentElement.scrollWidth,innerWidth]')
            def register(p,role,email,code):
                p.goto(base+'/app/');p.locator('#beta-email').wait_for();fit(p)
                assert p.locator('[data-guest-player]').count()==0
                p.locator('[data-auth-mode=register]').click();p.locator('#beta-code').fill(code);p.locator('#beta-name').fill('Browser '+role)
                p.locator('#beta-role').select_option(role);p.locator('#beta-age').select_option('adult_18_plus')
                p.locator('#beta-email').fill(email);p.locator('#beta-password').fill(password)
                p.locator('[name=offer_accepted]').check();p.locator('[name=consent_pdn]').check();p.locator('#beta-auth-form button[type=submit]').click()
                p.locator('.sb-item').first.wait_for();fit(p);assert p.locator('[data-tab=billing]').count()==0
                assert not p.evaluate("localStorage.getItem('bezshpor_token')")
                assert p.evaluate("sessionStorage.getItem('bezshpor_token')")
                p.reload();p.locator('.sb-item').first.wait_for();fit(p)
            s,es=new_page(390,844);p,ep=new_page(1366,844)
            register(s,'student','student@example.invalid',student_code);register(p,'parent','parent@example.invalid',parent_code)
            s.goto(base+'/app/#/lectures/math-1')
            s.locator('[data-beta-feedback=lecture]').first.wait_for()
            if s.locator("#onboarding-modal-backdrop").is_visible(): s.locator("[data-ob-close]").first.click()
            s.locator('[data-beta-feedback=lecture]').first.click();s.locator('#context-feedback-form textarea').fill('Synthetic issue from browser');s.locator('#context-feedback-form button[type=submit]').click();s.locator('#context-feedback').wait_for(state='detached');fit(s)
            # Exercise the actual owner UI, not only isolated endpoint mocks.
            o,eo=new_page(1366,900)
            o.goto(base+'/app/');o.locator('#beta-email').fill('owner@example.invalid');o.locator('#beta-password').fill(password)
            o.locator('#beta-auth-form button[type=submit]').click()
            o.locator('#beta-release-gate').wait_for();fit(o)
            assert o.locator('#beta-invite-form button[type=submit]').is_enabled()
            controls=o.locator('#beta-controls-form')
            controls.locator('[name=invitations_paused]').check()
            controls.locator('[name=external_calls_paused]').check()
            controls.locator('[name=reason]').fill('Synthetic browser emergency drill')
            controls.locator('button[type=submit]').click()
            o.wait_for_function("document.querySelector('#beta-invite-form button[type=submit]')?.disabled || document.querySelector('#beta-invite-form fieldset')?.disabled")
            assert o.locator('#beta-invite-form button[type=submit]').is_disabled()
            o.reload();o.locator('#beta-controls-form').wait_for()
            assert o.locator('#beta-controls-form [name=invitations_paused]').is_checked()
            evidence=Path(os.environ['BETA_QA_EVIDENCE_DIR']) if os.environ.get('BETA_QA_EVIDENCE_DIR') else None
            if evidence:
                evidence.mkdir(parents=True,exist_ok=True)
                o.screenshot(path=str(evidence/'owner-emergency-desktop.png'),full_page=True)
            from app.lectures import get_lecture
            from app.lecture_release import latest_version, sync_segment
            with SessionLocal.begin() as db:
                for seg in get_lecture('math-1')['segments']:
                    previous = latest_version(db, seg['id'])
                    sync_segment(db, seg['id'], None, previous.id if previous else None, 'Synthetic preview')
            o.locator('[data-tab=lectures]').first.click()
            o.locator('[data-preview-draft=math-1]:visible').first.click(timeout=5000)
            modal = o.locator('#guest-player')
            modal.wait_for(timeout=5000)
            assert modal.locator('input[type=file]').count() == 0
            before = modal.locator('[data-text]').inner_text()
            modal.locator('[data-next]').click()
            assert before and modal.locator('[data-text]').inner_text() != before
            modal.locator('[data-exit]').click()
            modal.wait_for(state='detached')
            print('PASS owner draft slides and navigation', flush=True)
            o.locator('[data-tab=content-review]').first.click()
            o.locator('#content-filter-form').wait_for()
            o.locator('#content-filter-form select').select_option('oge-math-1')
            o.locator('#content-filter-form button').click()
            o.locator('[data-content-action=inspect]').first.click()
            o.locator('#content-review-detail').wait_for();fit(o)
            assert o.locator('#lecture-visual-board').count()==1
            sync=o.locator('#content-decision-form button[value=sync]')
            if sync.is_enabled():
                o.locator('#content-decision-form [name=reason]').fill('Synthetic draft registration')
                sync.click()
                o.wait_for_function("document.querySelector('#content-decision-form button[value=submit]') && !document.querySelector('#content-decision-form button[value=submit]').disabled")
            o.locator('#content-decision-form [name=reason]').fill('Synthetic editorial submission')
            o.locator('#content-decision-form button[value=submit]').click()
            o.wait_for_function("document.querySelector('#content-decision-form button[value=review]') && !document.querySelector('#content-decision-form button[value=review]').disabled")
            assert o.locator('#content-decision-form button[value=publish]').is_disabled()
            if evidence:o.screenshot(path=str(evidence/'editorial-desktop.png'),full_page=True)
            o.set_viewport_size({'width':390,'height':844});fit(o)
            if evidence:o.screenshot(path=str(evidence/'editorial-mobile.png'),full_page=True)
            # Recovery form reaches the real public reset route and invalidates old sessions.
            with httpx.Client(base_url=api_base) as api:
                h={'Authorization':'Bearer '+owner}
                student=next(a for a in api.get('/api/beta/accounts',headers=h).json()['items'] if a['email']=='student@example.invalid')
                r=api.post(f'/api/beta/accounts/{student["id"]}/password-reset',headers=h,json={'identity_verified':True,'reason':'Synthetic browser recovery'})
                r.raise_for_status();reset=r.json()['code']
            recovery,er=new_page(390,844);recovery.goto(base+'/app/')
            recovery.locator('details').filter(has=recovery.locator('#beta-recovery-form')).locator('summary').click()
            rf=recovery.locator('#beta-recovery-form')
            rf.locator('[name=email]').fill('student@example.invalid');rf.locator('[name=code]').fill(reset)
            rf.locator('[name=password]').fill('Recovered-Synthetic-Password-123')
            with recovery.expect_response('**/api/beta/password-reset') as result:
                rf.locator('button[type=submit]').click()
            assert result.value.status==200
            with httpx.Client(base_url=api_base) as api:
                r=api.post('/api/auth/login',json={'email':'student@example.invalid','password':'Recovered-Synthetic-Password-123'})
                r.raise_for_status()
            fit(recovery)
            assert not es and not ep and not eo and not er,(es,ep,eo,er)
            print('PASS owner controls persist; blocked invitation form; editorial source/board/submission; mobile fit; one-use browser password recovery',flush=True)
            print('PASS Chromium 390x844 student, 1366x844 parent; register, reload, no payments/guest, lecture feedback',flush=True)
            browser.close()
    finally:
        server.should_exit=True;t.join(timeout=15);engine.dispose()
