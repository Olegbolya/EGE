"""OCR protocol and decoding checks; provider calls are synthetic, not a handwriting acceptance."""
import base64
import importlib.util
import sys
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
import pytest
from sqlalchemy import select, func
from PIL import Image, PngImagePlugin
from app import models as m
from app.config import settings
from app.routers import tutor
from app import llm_gateway as gateway
from test_beta_emergency import env

@pytest.fixture
def tools():
    from app import code_sandbox
    sys.modules['code_sandbox'] = code_sandbox
    spec=importlib.util.spec_from_file_location('tested_beta_tools',Path(__file__).parents[1]/'beta_tools.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    yield module
    sys.modules.pop('code_sandbox',None)


def png(size=(200,60),metadata=True):
    buffer=BytesIO();info=PngImagePlugin.PngInfo()
    if metadata:info.add_text('Comment','synthetic-private-metadata')
    Image.new('RGB',size,'white').save(buffer,format='PNG',pnginfo=info)
    return buffer.getvalue()


def test_normalization_strips_metadata_and_has_bounded_dimensions(tools):
    raw=png();assert b'synthetic-private-metadata' in raw
    clean=tools.normalize_image(raw)
    assert b'synthetic-private-metadata' not in clean
    assert Image.open(BytesIO(clean)).size==(200,60)
    for raw in [b'\x89PNG\r\n\x1a\ninvalid',png((6001,1)),png((3000,3000)),b'x'*(5*1024*1024+1)]:
        with pytest.raises(ValueError):tools.normalize_image(raw)


def test_worker_timeout_output_limit_and_clean_input(tools,monkeypatch):
    import subprocess
    def run(*args,**kwargs):
        assert kwargs['timeout']==8 and kwargs['env']=={'OMP_THREAD_LIMIT':'1'}
        assert b'synthetic-private-metadata' not in kwargs['input']
        return SimpleNamespace(stdout=b'12 + 7 = 19')
    monkeypatch.setattr(tools.subprocess,'run',run)
    assert tools.recognize(png())=='12 + 7 = 19'
    monkeypatch.setattr(tools.subprocess,'run',lambda *a,**k:SimpleNamespace(stdout=b'a'*6001))
    with pytest.raises(ValueError):tools.recognize(png())
    def timeout(*a,**k):raise subprocess.TimeoutExpired('tesseract',8)
    monkeypatch.setattr(tools.subprocess,'run',timeout)
    with pytest.raises(subprocess.TimeoutExpired):tools.recognize(png())


def test_gateway_rejects_bad_formats_without_network(monkeypatch):
    monkeypatch.setattr(settings,'BETA_MODE',True);monkeypatch.setattr(settings,'BETA_LOCAL_TEST',False)
    sent=[];monkeypatch.setattr(gateway.httpx.Client,'post',lambda *a,**k:sent.append(a))
    for image in ['%%%%',base64.b64encode(b'fake').decode(),'data:image/jpeg;base64,'+base64.b64encode(png()).decode()]:
        assert gateway.extract_text_from_image_b64(image)[0] is None
    assert not sent


def test_gateway_invalid_worker_result_is_unavailable(monkeypatch):
    monkeypatch.setattr(settings,'BETA_MODE',True);monkeypatch.setattr(settings,'BETA_LOCAL_TEST',False)
    for body in [{'text':123},{'text':'x'*6001},[]]:
        monkeypatch.setattr(gateway.httpx.Client,'post',lambda *a,**k:gateway.httpx.Response(200,request=gateway.httpx.Request('POST','http://tools:8001/ocr'),json=body))
        assert gateway.extract_text_from_image_b64(base64.b64encode(png()).decode())[0] is None


@pytest.fixture
def ocr(env,monkeypatch):
    client,db,user,_=env
    client.app.include_router(tutor.router)
    monkeypatch.setattr(tutor,'check_rate_limit',lambda *a:None)
    monkeypatch.setattr(tutor,'_get_active_subscription',lambda *a:None)
    monkeypatch.setattr(tutor,'_get_quota',lambda *a:{'demo_checks_used':0})
    return client,db,user


def test_photo_returns_ungraded_preview_without_spending(ocr,monkeypatch):
    c,db,user=ocr;sent=[]
    monkeypatch.setattr(tutor,'extract_text_from_image_b64',lambda _:('12 + 7 = 19','synthetic-internal'))
    monkeypatch.setattr(tutor,'check_part2_solution',lambda **k:sent.append(k))
    r=c.post('/api/tutor/check-part2',json={'subject':'math','image_base64':'synthetic','solution':'old draft'})
    assert r.status_code==200,r.text
    x=r.json();assert x['score'] is None and x['verification_status']=='needs_confirmation' and x['recognized_text']=='12 + 7 = 19'
    assert not sent and db.scalar(select(func.count(m.AnalyticsEvent.id)))==0
    assert db.scalar(select(func.count(m.BetaDailySpend.user_id)))==0


@pytest.mark.parametrize('recognized',[None,'','x'*4001,123])
def test_failed_photo_does_not_grade_existing_draft_or_assign_zero(ocr,monkeypatch,recognized):
    c,db,_=ocr
    monkeypatch.setattr(tutor,'extract_text_from_image_b64',lambda _:(recognized,'synthetic-failure'))
    def forbidden(**k):pytest.fail('Unconfirmed photo was graded')
    monkeypatch.setattr(tutor,'check_part2_solution',forbidden)
    x=c.post('/api/tutor/check-part2',json={'subject':'math','image_base64':'synthetic','solution':'existing draft'}).json()
    assert x['score'] is None and not x['requires_confirmation'] and x['verification_status']=='unavailable'
    assert db.scalar(select(func.count(m.AnalyticsEvent.id)))==0


def test_corrected_text_must_be_confirmed_and_keeps_photo_privacy_flag(ocr,monkeypatch):
    c,db,_=ocr;sent=[]
    def check(**kwargs):
        sent.append(kwargs)
        return {'score':None,'max_points':2,'verdict':'Not checked','criteria_md':'Synthetic offline fallback',
                'blocked_cheatsheet':False,'verification_status':'unavailable','provider':'synthetic'}
    monkeypatch.setattr(tutor,'check_part2_solution',check)
    body={'subject':'math','from_ocr':True,'solution':'Corrected by pupil: 12 + 7 = 19'}
    assert c.post('/api/tutor/check-part2',json=body).status_code==422
    assert not sent
    r=c.post('/api/tutor/check-part2',json=body|{'ocr_confirmed':True})
    assert r.status_code==200,r.text
    assert sent[0]['has_image_or_document'] and sent[0]['student_solution']==body['solution']
    assert r.json()['score'] is None and db.scalar(select(func.count(m.AnalyticsEvent.id)))==0