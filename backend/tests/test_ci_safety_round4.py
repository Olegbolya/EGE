"""Local static checks only; these tests never establish a remote connection."""
from pathlib import Path
import os
import subprocess
ROOT = Path(__file__).resolve().parents[2]


def test_legacy_workflow_cannot_deploy_public_service():
    text = (ROOT/'.github/workflows/deploy.yml').read_text()
    assert 'workflow_call:' in text and 'pull_request:' in text
    assert 'DEPLOY_SSH_KEY' not in text and '95.105.7.135' not in text
    assert 'ssh-keyscan' not in text and '\n  deploy:' not in text
    assert 'audit_lectures_round4.py' in text and 'pytest -q -W error' in text


def test_private_deploy_is_explicit_and_requires_tests():
    text = (ROOT/'.github/workflows/private-beta.yml').read_text()
    assert '\n  push:' not in text
    assert 'needs: verify' in text and 'environment: closed-beta' in text
    assert 'inputs.confirm_private_beta' in text and "vars.BETA_DEPLOY_ENABLED == 'true'" in text
    assert 'DEPLOY_KNOWN_HOSTS' in text and '95.105.7.135' not in text and 'ssh-keyscan' not in text
    helper = (ROOT/'scripts/ci_beta_remote.sh').read_text()
    assert 'StrictHostKeyChecking=yes' in helper and 'UserKnownHostsFile=' in helper


def test_remote_helper_fails_before_network_when_inputs_missing(tmp_path):
    script = str(ROOT/'scripts/ci_beta_remote.sh')
    env = {'PATH':os.environ['PATH'],'RUNNER_TEMP':str(tmp_path)}
    run = subprocess.run(['bash',script,'deploy'],env=env,capture_output=True,text=True,timeout=5)
    assert run.returncode != 0 and 'Missing SSH key' in run.stderr
    assert not list(tmp_path.iterdir())
    run = subprocess.run(['bash',script,'other'],env=env,capture_output=True,text=True,timeout=5)
    assert run.returncode == 2
