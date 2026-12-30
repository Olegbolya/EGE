#!/usr/bin/env python3
"""ONE real OCR call on a controlled blurred image, then actual API protocol checks.
Not a claim about handwriting, physical cameras, cloud OCR or mathematical truth.
"""
from pathlib import Path
from io import BytesIO
import base64, importlib.util, json, os, sys, tempfile
from PIL import Image, ImageFilter, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=Path(os.environ.get('BETA_QA_EVIDENCE_DIR',ROOT/'delivery/round3/evidence/ocr'))
EVIDENCE.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='bezshpor-blur-') as name:
    os.environ.update(BETA_MODE='true',BETA_LOCAL_TEST='true',BETA_RELEASE_READY='false',
        JWT_SECRET='synthetic-'+os.urandom(24).hex(),DATABASE_URL='sqlite:///'+name+'/test.db',LLM_BASE_URL='',LLM_API_KEY='')
    sys.path.insert(0,str(ROOT/'backend'))
    from app import code_sandbox, models as m
    sys.modules['code_sandbox']=code_sandbox
    spec=importlib.util.spec_from_file_location('blur_worker',ROOT/'backend/beta_tools.py')
    worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker)
    fonts=[Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),Path('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf')]
    font=ImageFont.truetype(str(next(f for f in fonts if f.exists())),54)
    image=Image.new('RGB',(1000,240),'white');ImageDraw.Draw(image).text((40,40),'12 + 7 = 19\nANSWER: 19',font=font,fill='black')
    image=image.resize((100,24)).resize((1000,240)).filter(ImageFilter.GaussianBlur(7))
    path=EVIDENCE/'blurred-printed-input.png';image.save(path)
    raw=path.read_bytes();recognized=worker.recognize(raw)
    (EVIDENCE/'recognition-raw.json').write_text(json.dumps({'text':recognized,'real_calls':1,'input':'blurred-printed-input.png'},indent=2))
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.database import Base,engine,SessionLocal,get_db
    from app.security import get_current_user
    from app.routers import tutor
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        user=m.User(name='Synthetic',email='blur@example.invalid',role='student',beta_cohort='test',
            password_hash='!test',referral_code='BLUR',invite_code='BLUR')
        db.add(user);db.commit()
        app=FastAPI();app.include_router(tutor.router)
        app.dependency_overrides[get_db]=lambda:db;app.dependency_overrides[get_current_user]=lambda:user
        tutor.check_rate_limit=lambda *a:None
        tutor.extract_text_from_image_b64=lambda value:(recognized or None,'local-tesseract-real-blurred-fixture')
        original=tutor.check_part2_solution
        def forbidden(**kwargs):raise AssertionError('The unconfirmed photo reached grading')
        tutor.check_part2_solution=forbidden
        with TestClient(app) as c:
            r=c.post('/api/tutor/check-part2',json={'subject':'math','image_base64':base64.b64encode(raw).decode(),'solution':'Existing draft must not be silently graded'})
            r.raise_for_status();preview=r.json();assert preview['score'] is None
            assert preview['verification_status'] in ('needs_confirmation','unavailable')
            manual={'subject':'math','solution':'I added twelve and seven and obtained nineteen: 12 + 7 = 19','from_ocr':True}
            assert c.post('/api/tutor/check-part2',json=manual).status_code==422
            tutor.check_part2_solution=original
            r=c.post('/api/tutor/check-part2',json=manual|{'ocr_confirmed':True});r.raise_for_status()
            corrected=r.json();assert corrected['score'] is None and corrected['verification_status']=='unavailable'
            assert db.query(m.AnalyticsEvent).count()==0
        (EVIDENCE/'blurred-ocr.json').write_text(json.dumps({'scope':'one real local Tesseract call on degraded synthetic printed Latin text, followed by actual API checks',
            'recognized_text':recognized,'preview_status':preview['verification_status'],'preview_ungraded':preview['score'] is None,
            'unconfirmed_rejected':True,'manual_edit_accepted':True,'unavailable_provider_assigns_no_score':True,
            'handwriting_tested':False,'real_camera_tested':False},indent=2))
        print('PASS one real blurred OCR call; ungraded preview or failure, manual correction requires confirmation, offline fallback assigns no score')
    engine.dispose()
