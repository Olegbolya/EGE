import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
spec=importlib.util.spec_from_file_location('watchdog',Path(__file__).resolve().parents[2]/'scripts/beta_watchdog.py')
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)

class Response:
    status=200
    def __init__(self,data):self.data=json.dumps(data).encode()
    def read(self,n):return self.data[:n]
    def __enter__(self):return self
    def __exit__(self,*args):pass

class Opener:
    def __init__(self):self.requests=[];self.health=True;self.bad=None
    def open(self,request,timeout):
        self.requests.append(request)
        if request.full_url.endswith('/api/health'):
            if not self.health:raise OSError('synthetic outage; secret-must-not-leak')
            return Response({'status':'ok','db':'ok'})
        return Response({'checks':[{'key':k,'status':'critical' if k==self.bad else 'pass'} for k in
            ('database','api_errors','disk','backup','budget','erasure','critical_issues')]})

@pytest.fixture
def config(tmp_path):
    p=tmp_path/'monitor.token';p.write_text('synthetic-'+('a'*40));p.chmod(0o600)
    state=tmp_path/'state';state.mkdir(mode=0o700)
    return {'base_url':'https://beta.example.invalid','token_file':str(p),'state_file':str(state/'state.json'),
            'notify_argv':['/usr/local/bin/synthetic-notifier']}

@pytest.mark.parametrize('url',['http://example.invalid','https://user:pass@example.invalid','https://example.invalid?token=x',
                               'https://example.invalid/path','file:///etc/passwd','https://example.invalid/#x'])
def test_invalid_origin_rejected(url):
    with pytest.raises(ValueError):w.validate_base(url)

def test_outage_no_credentials_sent_and_recovery_delivery(config):
    opener=Opener();sent=[]
    def run(argv,**kwargs):sent.append(json.loads(kwargs['input']));return SimpleNamespace(returncode=0)
    first=w.run_once(config,opener=opener,runner=run)
    assert first['ok'] and len(sent)==1
    assert w.run_once(config,opener=opener,runner=run)['ok'] and len(sent)==1
    opener.health=False
    report=w.run_once(config,opener=opener,runner=run)
    assert not report['ok'] and len(sent)==2
    assert opener.requests[-1].get_header('Authorization') is None
    assert 'secret-must-not-leak' not in json.dumps(report)
    w.run_once(config,opener=opener,runner=run);assert len(sent)==2
    opener.health=True
    assert w.run_once(config,opener=opener,runner=run)['ok'] and len(sent)==3
    assert 'synthetic-' not in Path(config['state_file']).read_text()

def test_failed_delivery_retried_and_not_reported_as_success(config):
    opener=Opener()
    fail=lambda *args,**kwargs: SimpleNamespace(returncode=1)
    first=w.run_once(config,opener=opener,runner=fail)
    second=w.run_once(config,opener=opener,runner=fail)
    assert first['changed'] and second['changed']
    assert not second['delivery_confirmed_by_command']

def test_secret_permissions_and_redirect_protection(config):
    p=Path(config['token_file']);p.chmod(0o644)
    with pytest.raises(ValueError):w.check(config,opener=Opener())
    p.chmod(0o600)
    assert w.NoRedirect().redirect_request(None,None,302,'',{},'https://evil.invalid') is None

def test_missing_or_unexpected_checks_fail_closed(config):
    class Bad(Opener):
        def open(self,request,timeout):
            return Response({'status':'ok','db':'ok'})
    report=w.check(config,opener=Bad())
    assert not report['ok'] and report['checks'][-1]['status']=='critical'

def test_remote_monitor_uses_only_scoped_token_and_fixed_paths(config):
    opener=Opener();opener.bad='backup'
    report=w.check(config,opener=opener)
    assert not report['ok']
    assert [r.selector for r in opener.requests]==['/api/health','/api/beta/operations/monitor-check']
    assert opener.requests[0].get_header('Authorization') is None
    assert opener.requests[1].get_header('Authorization').startswith('Bearer synthetic-')
