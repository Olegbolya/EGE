#!/usr/bin/env python3
"""Offline Chromium DOM + real FastAPI checks (no HTTP browser navigation).

Useful in managed browsers where every URL is blocked. Modules/CSS are injected
from the built bundle, and fetch is bridged to an isolated TestClient. This does
NOT verify TLS, real devices, browser networking, audio devices or real storage.
"""
from cryptography.fernet import Fernet
from pathlib import Path
from shutil import which
import base64, io, json, os, re, sys, tempfile, wave
from playwright.sync_api import sync_playwright
from build_beta_site import build
from qa_font_css import original_font_css
ROOT=Path(__file__).resolve().parents[1]


def data_module(path, cache):
    path=path.resolve()
    if path in cache:return cache[path]
    text=path.read_text(encoding='utf-8')
    if path.name=='app.js':text+='\nwindow.__qaState=state;window.__qaRenderBoard=renderLectureVisualBoard;'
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
    print('START API',flush=True)
    with TestClient(app) as api:
        print('API READY',flush=True)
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
        css+='\n'+original_font_css()
        module=data_module(bundle/'app/app.js',{})
        evidence=Path(os.environ['BETA_QA_EVIDENCE_DIR']) if os.environ.get('BETA_QA_EVIDENCE_DIR') else None
        if evidence:evidence.mkdir(parents=True,exist_ok=True)
        requests=[]
        audio=io.BytesIO()
        with wave.open(audio,'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b'\x00\x00'*8000*30)
        audio_base64=base64.b64encode(audio.getvalue()).decode()
        audio_requests=[]
        def fetch(payload):
            path=payload['path']
            if path=='/api/tts':
                audio_requests.append(json.loads(payload.get('body') or '{}'))
                return {'status':200,'body_base64':audio_base64,'headers':{'content-type':'audio/wav','cache-control':'no-store'}}
            if not path.startswith('/api/'):
                p=bundle/path.lstrip('/')
                return {'status':200 if p.is_file() else 404,'body':p.read_text() if p.is_file() else '', 'headers':{'content-type':'text/plain'}}
            r=api.request(payload.get('method','GET'),path,headers=payload.get('headers'),content=payload.get('body'))
            requests.append((payload.get('method','GET'),path,r.status_code))
            print('API',path,r.status_code,flush=True)
            return {'status':r.status_code,'body':r.text,'headers':dict(r.headers)}
        print('BUNDLE READY',flush=True)
        with sync_playwright() as pw:
            print('PLAYWRIGHT READY',flush=True)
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
                    window.qaAudios=[];window.qaPeakVoices=0;
                    const NativeAudio=window.Audio;
                    window.Audio=function(...args){const a=new NativeAudio(...args);qaAudios.push(a);return a;};
                    setInterval(()=>{qaPeakVoices=Math.max(qaPeakVoices,qaAudios.filter(a=>!a.paused&&!a.ended).length);},10);
                    window.fetch=async(path,opts={})=>{
                        if(window.qaNetworkDown)throw new TypeError('Synthetic offline bridge');
                        const r=await window.qaFetch({path:String(path),method:opts.method||'GET',headers:opts.headers||{},body:opts.body||null});
                        return new Response(r.body_base64?Uint8Array.from(atob(r.body_base64),c=>c.charCodeAt(0)):r.body,{status:r.status,headers:r.headers});
                    };
                }''',storage)
                p.evaluate('document.fonts.ready')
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
            print('START REGISTER',flush=True)
            s=register('student','student@example.invalid',sc,390)
            storage=s.evaluate('qaSession');s.close()
            api.patch('/api/route/preferences',headers={'Authorization':'Bearer '+storage['bezshpor_token']},json={'onboarding_done':True}).raise_for_status()
            results=[]
            for width in (390,1366):
                s=page(width,storage);s.locator('.sb-item').first.wait_for()
                print('START LECTURE',width,flush=True)
                nav(s,'lectures')
                s.locator('[data-open-topic="math-1"]').first.click()
                s.locator('#btn-lec-play').wait_for()
                s.wait_for_function("qaAudios.some(a=>!a.paused && a.currentTime>0.3)")
                s.evaluate("qaAudios.find(a=>!a.paused).currentTime=8")
                s.wait_for_function("__qaState.lecturePausedAt>7")
                s.locator('[data-open-qa]').first.click()
                s.locator('#qa-free-form').wait_for();fit(s)
                s.evaluate('document.fonts.ready')
                if os.environ.get('BETA_QA_ORIGINAL_SOURCE_ZIP'):
                    assert s.evaluate("[...document.fonts].some(f=>f.family==='KaTeX_Main' && f.status==='loaded')")
                frozen=s.evaluate("({t:qaAudios[0].currentTime,step:__qaState.lectureBoardStep,segment:__qaState.activeSegmentIdx})")
                assert s.evaluate('qaAudios.every(a=>a.paused)'),s.evaluate('qaAudios.map(a=>[a.currentTime,a.paused])')
                s.locator('#qa-question-input').fill('Explain the current step in simple words')
                s.locator('#qa-free-form button[type=submit]').click()
                s.locator('[data-beta-feedback=tutor]').wait_for()
                s.wait_for_function("qaAudios.length>1 && qaAudios.some(a=>!a.paused)")
                assert abs(s.evaluate('qaAudios[0].currentTime')-frozen['t'])<0.15
                assert s.evaluate('__qaState.activeSegmentIdx')==frozen['segment']
                assert s.evaluate('__qaState.lectureBoardStep')==frozen['step']
                msgid=s.locator('[data-beta-feedback=tutor]').get_attribute('data-message')
                s.locator('[data-beta-feedback=tutor]').click();s.locator('#context-feedback-form').wait_for()
                s.locator('#context-feedback-form [name=message]').fill('Synthetic selected reply review')
                s.locator('#context-feedback-form button[type=submit]').click()
                s.locator('#context-feedback').wait_for(state='detached')
                with SessionLocal() as db:
                    f=db.query(m.Lead).order_by(m.Lead.id.desc()).first()
                    assert f is not None and f.meta.get('tutor_message_id')==int(msgid),f
                s.locator('#lecture-question').evaluate('(el)=>{el.scrollTop=0;}')
                s.wait_for_timeout(3600)
                if evidence:s.screenshot(path=str(evidence/f'lecture-question-{width}.png'),full_page=True)
                s.locator('[data-close-qa]').click()
                s.wait_for_function("!qaAudios[0].paused && qaAudios[0].currentTime>__qaState.lecturePausedAt-0.1")
                assert s.evaluate('qaAudios[0].currentTime')>=frozen['t']
                assert s.evaluate('qaAudios.slice(1).every(a=>a.paused)')
                assert s.evaluate('qaPeakVoices')<=1
                assert s.evaluate('__qaState.activeSegmentIdx')==frozen['segment']
                assert s.evaluate('document.querySelectorAll(".vb-line.is-focus").length')==1
                fit(s)
                if evidence:s.screenshot(path=str(evidence/f'lecture-resumed-{width}.png'),full_page=True)
                results.append({'width':width,'native_audio_pause_resume':True,'same_segment':True,
                    'saved_position_seconds':frozen['t'],'board_step_during_question':frozen['step'],
                    'max_simultaneous_audio':s.evaluate('qaPeakVoices'),'selected_reply_report':True,
                    'lecture_context_api_validated':True})
                s.close()
            # Render the actual application board for both newly complete long examples.
            from app.lectures import LECTURES
            all_segments={seg['id']:seg for lecture in LECTURES.values() for seg in lecture['segments']}
            full_boards=[]
            for width in (390,1366):
                p=page(width,storage);p.locator('.sb-item').first.wait_for()
                for sid in ('inf-7-s8','inf-14-s4'):
                    seg=all_segments[sid]
                    p.evaluate("seg=>{document.body.innerHTML='<main style=\"max-width:1100px;margin:auto;padding:12px\">'+window.__qaRenderBoard(seg,{subject:'inf'},0)+'</main>';}",seg)
                    line_count=len([line for line in seg['formula_or_code'].splitlines() if line.strip()])
                    assert p.locator('[data-vb-line]').count()==line_count
                    assert 'print' in p.locator('[data-vb-line]').last.inner_text()
                    fit(p)
                    if evidence:p.screenshot(path=str(evidence/f'full-board-{sid}-{width}.png'),full_page=True)
                    p.locator('.vb-lines').evaluate('(el)=>{el.scrollTop=el.scrollHeight;}')
                    reached=p.locator('[data-vb-line]').last.evaluate('(el)=>{const a=el.getBoundingClientRect(),b=el.parentElement.getBoundingClientRect();return a.bottom<=b.bottom+1 && a.top>=b.top-1;}')
                    assert reached,'Last code line must be reachable inside the scrollable board'
                    if evidence:p.screenshot(path=str(evidence/f'full-board-end-{sid}-{width}.png'),full_page=True)
                    full_boards.append({'id':sid,'width':width,'rendered_lines':line_count,'all_lines_rendered':True,'last_line_reachable_after_scroll':reached})
                p.close()
            if evidence:(evidence/'full-board-dom.json').write_text(json.dumps({'scope':'Actual Chromium application renderer, fallback fonts, no real device or TTS','results':full_boards},indent=2))
            assert not errors,errors
            assert not [r for r in requests if r[2]>=400],requests
            if evidence:
                (evidence/'lecture-dom.json').write_text(json.dumps({'scope':'Chromium native audio/DOM with actual local API bridge; synthetic silent WAV injected at TTS transport',
                    'original_fonts_loaded':bool(os.environ.get('BETA_QA_ORIGINAL_SOURCE_ZIP')),'real_tts_tested':False,'browser_network_tested':False,'real_devices_tested':False,
                    'results':results,'tts_requests':len(audio_requests),'requests':requests,'javascript_errors':errors},indent=2))
            print('PASS 390/1366 px: native audio pause/same-position resume, one voice, current fragment, highlight, selected reply report; synthetic audio only')
            browser.close()
    engine.dispose()
