#!/usr/bin/env python3
"""Offline Chromium DOM + real FastAPI checks (no HTTP browser navigation).

Useful in managed browsers where every URL is blocked. Modules/CSS are injected
from the built bundle, and fetch is bridged to an isolated TestClient. This does
NOT verify TLS, real devices, browser networking, audio devices or real storage.
"""
from cryptography.fernet import Fernet
from pathlib import Path
from shutil import which
import base64, json, os, re, sys, tempfile
from playwright.sync_api import sync_playwright
from build_beta_site import build
ROOT=Path(__file__).resolve().parents[1]


def data_module(path, cache):
    path=path.resolve()
    if path in cache:return cache[path]
    text=path.read_text(encoding='utf-8')
    def replace(m):
        dep=(path.parent/m.group(2)).resolve()
        if ROOT not in dep.parents and 'site' not in dep.parts:
            raise ValueError('Module path escapes the application')
        return m.group(1)+data_module(dep,cache)+m.group(3)
    text=re.sub(r"(from\s+['\"])(\.[^'\"]+)(['\"])",replace,text)
    url='data:text/javascript;base64,'+base64.b64encode(text.encode()).decode()
    cache[path]=url;return url


with tempfile.TemporaryDirectory(prefix='bezshpor-dom-') as tmp:
    os.environ.update(DATABASE_URL='sqlite:///'+tmp+'/beta.db',JWT_SECRET='synthetic-'+os.urandom(24).hex(),
        BETA_MODE='true',BETA_LOCAL_TEST='true',BETA_RELEASE_READY='false',BETA_TTS_ENABLED='false',
        PUBLICATION_MODE='development',MEDIA_DIR=tmp+'/media',
        BETA_ERASURE_LEDGER_DIR=tmp+'/independent-ledger',BETA_ERASURE_LEDGER_KEY=Fernet.generate_key().decode())
    sys.path.insert(0,str(ROOT/'backend'))
    from app.main import app
    from app.database import SessionLocal,engine
    from app.config import settings
    from app import models as m
    from app.security import hash_password
    from fastapi.testclient import TestClient
    with TestClient(app) as api:
        password='Synthetic-Password-123'
        with SessionLocal() as db:
            db.add(m.User(name='Synthetic owner',email='owner@example.invalid',role='admin',is_owner=True,beta_cohort='test',
                password_hash=hash_password(password),referral_code='DOM-OWNER',invite_code='DOM-OWNER',
                consent_pdn=True,offer_accepted=True,age_category='adult_18_plus',docs_accepted_version=settings.LEGAL_DOCS_VERSION))
            db.commit()
        owner=api.post('/api/auth/login',json={'email':'owner@example.invalid','password':password}).json()['token']
        headers={'Authorization':'Bearer '+owner}
        def invite(email,role):
            r=api.post('/api/beta/invitations',headers=headers,json={'email':email,'role':role,'age_category':'adult_18_plus'})
            r.raise_for_status();return r.json()['code']
        sc=invite('student@example.invalid','student');pc=invite('parent@example.invalid','parent')
        bundle=Path(tmp)/'site';build(bundle)
        html=(bundle/'app/index.html').read_text()
        html=re.sub(r'<script\b[^>]*>.*?</script>','',html,flags=re.S|re.I)
        html=re.sub(r'<link\b[^>]*>','',html,flags=re.I)
        css=(bundle/'app/app.css').read_text()+'\n'+(bundle/'app/vendor/katex/katex.min.css').read_text()
        module=data_module(bundle/'app/app.js',{})
        evidence=Path(os.environ['BETA_QA_EVIDENCE_DIR']) if os.environ.get('BETA_QA_EVIDENCE_DIR') else None
        if evidence:evidence.mkdir(parents=True,exist_ok=True)
        requests=[]
        def fetch(payload):
            path=payload['path']
            if not path.startswith('/api/'):
                p=bundle/path.lstrip('/')
                return {'status':200 if p.is_file() else 404,'body':p.read_text() if p.is_file() else '', 'headers':{'content-type':'text/plain'}}
            r=api.request(payload.get('method','GET'),path,headers=payload.get('headers'),content=payload.get('body'))
            requests.append((payload.get('method','GET'),path,r.status_code))
            return {'status':r.status_code,'body':r.text,'headers':dict(r.headers)}
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox'])
            errors=[]
            def page(width=390,storage=None):
                p=browser.new_page(viewport={'width':width,'height':900});p.set_default_timeout(20000)
                p.on('pageerror',lambda e: errors.append(str(e)))
                p.route('**/*',lambda route:route.abort())
                p.expose_function('qaFetch',fetch)
                p.set_content(html)
                p.add_style_tag(content=css)
                p.evaluate('''saved=>{
                    const store=data=>({getItem:k=>data[k]??null,setItem:(k,v)=>data[k]=String(v),removeItem:k=>delete data[k],clear:()=>Object.keys(data).forEach(k=>delete data[k])});
                    window.qaSession=saved||{};window.qaLocal={};
                    Object.defineProperty(window,'sessionStorage',{value:store(window.qaSession)});
                    Object.defineProperty(window,'localStorage',{value:store(window.qaLocal)});
                    history.replaceState=()=>{};history.pushState=()=>{};
                    window.fetch=async(path,opts={})=>{
                        if(window.qaNetworkDown)throw new TypeError('Synthetic offline bridge');
                        const r=await window.qaFetch({path:String(path),method:opts.method||'GET',headers:opts.headers||{},body:opts.body||null});
                        return new Response(r.body,{status:r.status,headers:r.headers});
                    };
                }''',storage)
                p.add_script_tag(content=(bundle/'app/vendor/katex/katex.min.js').read_text())
                p.add_script_tag(type='module',content='import '+json.dumps(module)+';')
                return p
            def fit(p):
                assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),p.evaluate('[document.documentElement.scrollWidth,innerWidth]')
            def login(p,email,pw=password):
                p.locator('#beta-email').fill(email);p.locator('#beta-password').fill(pw)
                p.locator('#beta-auth-form button[type=submit]').click();p.locator('.sb-item').first.wait_for();fit(p)
            def register(role,email,code,width):
                p=page(width);p.locator('#beta-email').wait_for();fit(p)
                p.locator('[data-auth-mode=register]').click()
                p.locator('#beta-code').fill(code);p.locator('#beta-name').fill('Synthetic '+role)
                p.locator('#beta-role').select_option(role);p.locator('#beta-age').select_option('adult_18_plus')
                p.locator('#beta-email').fill(email);p.locator('#beta-password').fill(password)
                p.locator('[name=offer_accepted]').check();p.locator('[name=consent_pdn]').check()
                p.locator('#beta-auth-form button[type=submit]').click();p.locator('.sb-item').first.wait_for();fit(p)
                assert p.locator('[data-tab=billing]').count()==0
                assert p.evaluate('Boolean(qaSession.bezshpor_token) && !qaLocal.bezshpor_token')
                return p
            def nav(p,tab):
                if p.locator('#onboarding-modal-backdrop').is_visible():p.locator('[data-ob-close]').first.click()
                if p.locator('[data-open-menu]').is_visible():p.locator('[data-open-menu]').click()
                p.locator('.sb-item[data-tab='+tab+']').click()
            s=register('student','student@example.invalid',sc,390)
            p=register('parent','parent@example.invalid',pc,1366)
            parent_token=p.evaluate('qaSession.bezshpor_token');p.close()
            # Re-bootstrap in a fresh document with the session-only saved values.
            storage=s.evaluate('qaSession');s.close();s=page(390,storage);s.locator('.sb-item').first.wait_for();fit(s)
            # Real API persistence, but simulated offline transport and session store.
            nav(s,'exams');s.locator('[data-exam-start="ege:math"]').click()
            s.locator('#exam-answer-input').fill('12')
            s.wait_for_function("document.querySelector('#exam-save-status')?.textContent.includes('на сервере')")
            eid=next(path.split('/')[3] for method,path,status in reversed(requests) if method=='PUT' and path.endswith('/draft'))
            sh={'Authorization':'Bearer '+storage['bezshpor_token']}
            assert '12' in api.get('/api/exams/'+eid,headers=sh).json()['answers'].values()
            s.evaluate('window.qaNetworkDown=true');s.locator('#exam-answer-input').fill('34')
            s.wait_for_function("document.querySelector('#exam-save-status')?.textContent.includes('Нет связи')")
            if evidence:s.screenshot(path=str(evidence/'exam-unsaved-mobile.png'),full_page=True)
            s.evaluate("window.qaNetworkDown=false;window.dispatchEvent(new Event('online'))")
            s.wait_for_function("document.querySelector('#exam-save-status')?.textContent.includes('на сервере')")
            # Discard ALL local draft state: a fresh document restores the server draft.
            s.close();s=page(390,storage);s.locator('.sb-item').first.wait_for();nav(s,'exams')
            s.locator('[data-exam-resume="'+eid+'"]').click()
            s.locator('#exam-answer-input').wait_for()
            assert s.locator('#exam-answer-input').input_value()=='34';fit(s)
            if evidence:s.screenshot(path=str(evidence/'exam-resumed-mobile.png'),full_page=True)
            s.once('dialog',lambda dialog:dialog.accept())
            s.locator('[data-exam-submit]').click();s.locator('[data-exam-back-list]').wait_for();fit(s)
            assert api.get('/api/exams/history',headers=sh).status_code==200
            if evidence:s.screenshot(path=str(evidence/'exam-result-mobile.png'),full_page=True)
            s.close()
            print('PASS exam DOM: autosave, simulated outage warning/retry, fresh-document server restoration, completion',flush=True)
            o=page(1366);login(o,'owner@example.invalid');o.locator('#beta-release-gate').wait_for()
            o.locator('#beta-operations').wait_for();o.locator('[data-beta-action=operations]').click()
            o.locator('#beta-operations').wait_for();fit(o)
            if evidence:o.screenshot(path=str(evidence/'owner-monitor-desktop.png'),full_page=True)
            nav(o,'admin');o.locator('#beta-track-analytics').wait_for();fit(o)
            if evidence:o.screenshot(path=str(evidence/'track-analytics-desktop.png'),full_page=True)
            nav(o,'beta-admin');o.locator('#beta-release-gate').wait_for()
            assert o.locator('#beta-invite-form button[type=submit]').is_enabled()
            f=o.locator('#beta-controls-form');f.locator('[name=invitations_paused]').check();f.locator('[name=external_calls_paused]').check()
            f.locator('[name=reason]').fill('Synthetic emergency DOM drill');f.locator('button').click()
            o.wait_for_function("document.querySelector('#beta-invite-form fieldset')?.disabled")
            assert o.locator('#beta-invite-form button[type=submit]').is_disabled();fit(o)
            if evidence:o.screenshot(path=str(evidence/'owner-emergency-desktop.png'),full_page=True)
            o.locator('[data-tab=content-review]').first.click();o.locator('#content-filter-form').wait_for()
            o.locator('#content-filter-form select').select_option('oge-math-1');o.locator('#content-filter-form button').click()
            o.locator('[data-content-action=inspect]').first.click();o.locator('#content-review-detail').wait_for()
            assert o.locator('#lecture-visual-board').count()==1;fit(o)
            sync=o.locator('#content-decision-form button[value=sync]')
            if sync.is_enabled():
                o.locator('#content-decision-form [name=reason]').fill('Synthetic draft registration');sync.click()
                o.wait_for_function("document.querySelector('#content-decision-form button[value=submit]') && !document.querySelector('#content-decision-form button[value=submit]').disabled")
            o.locator('#content-decision-form [name=reason]').fill('Synthetic submission');o.locator('#content-decision-form button[value=submit]').click()
            o.wait_for_function("document.querySelector('#content-decision-form button[value=review]') && !document.querySelector('#content-decision-form button[value=review]').disabled")
            assert o.locator('#content-decision-form button[value=publish]').is_disabled()
            if evidence:o.screenshot(path=str(evidence/'editorial-desktop.png'),full_page=True)
            o.set_viewport_size({'width':390,'height':844});fit(o)
            if evidence:o.screenshot(path=str(evidence/'editorial-mobile.png'),full_page=True)
            owner_storage=o.evaluate('qaSession');o.close()
            account=next(x for x in api.get('/api/beta/accounts',headers=headers).json()['items'] if x['email']=='student@example.invalid')
            r=api.post(f'/api/beta/accounts/{account["id"]}/password-reset',headers=headers,json={'identity_verified':True,'reason':'Synthetic DOM recovery'})
            r.raise_for_status();code=r.json()['code']
            rpage=page();rpage.locator('#beta-email').wait_for()
            rpage.locator('details').filter(has=rpage.locator('#beta-recovery-form')).locator('summary').click()
            rf=rpage.locator('#beta-recovery-form');rf.locator('[name=email]').fill('student@example.invalid');rf.locator('[name=code]').fill(code)
            rf.locator('[name=password]').fill('Recovered-Synthetic-Password-123');rf.locator('button').click()
            rpage.wait_for_function("document.querySelector('#beta-recovery-form [name=code]').value==='' ")
            login(rpage,'student@example.invalid','Recovered-Synthetic-Password-123')
            assert api.get('/api/auth/me',headers={'Authorization':'Bearer '+storage['bezshpor_token']}).status_code==401
            nav(rpage,'profile');rpage.locator('#privacy-erasure-form').wait_for();fit(rpage)
            pf=rpage.locator('#privacy-erasure-form');pf.locator('[name=password]').fill('Recovered-Synthetic-Password-123')
            pf.locator('[name=confirm_erasure]').check();rpage.once('dialog',lambda dialog:dialog.accept());pf.locator('button[type=submit]').click()
            rpage.wait_for_function("document.querySelector('#privacy-erasure-status')?.textContent.includes('Номер:')")
            if evidence:rpage.screenshot(path=str(evidence/'privacy-request-mobile.png'),full_page=True)
            recovered=rpage.evaluate('qaSession.bezshpor_token')
            rid=api.get('/api/privacy/erasure',headers={'Authorization':'Bearer '+recovered}).json()['request_id']
            rpage.close();o=page(390,owner_storage);o.locator('.sb-item').first.wait_for()
            nav(o,'beta-admin');o.locator('[data-beta-action=erasure][data-id="'+rid+'"]').wait_for();fit(o)
            o.once('dialog',lambda dialog:dialog.accept('DELETE'))
            o.locator('[data-beta-action=erasure][data-id="'+rid+'"]').click()
            o.locator('[data-beta-action=erasure][data-id="'+rid+'"]').wait_for(state='detached')
            assert api.get('/api/auth/me',headers={'Authorization':'Bearer '+recovered}).status_code==401
            assert api.get('/api/auth/me',headers={'Authorization':'Bearer '+parent_token}).status_code==200
            if evidence:o.screenshot(path=str(evidence/'erasure-receipt-mobile.png'),full_page=True)
            print('PASS privacy DOM: member request, owner confirmation, account erased and token invalid; other account preserved',flush=True)
            assert not errors,errors
            assert not [r for r in requests if r[2]>=500],requests
            print('PASS offline Chromium DOM: 390/1366 px, actual API registration, fresh bootstrap, role UI, no payments, emergency stop, lecture board/queue/submit, password recovery/session revocation')
            print('NOT TESTED: browser HTTP/TLS navigation (blocked by environment), physical devices, real audio, real browser storage persistence; outage injected in fetch bridge')
            if evidence:(evidence/'dom-requests.json').write_text(json.dumps(requests,indent=2))
            browser.close()
    engine.dispose()
