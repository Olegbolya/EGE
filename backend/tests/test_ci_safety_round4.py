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


def test_scheduled_backup_checks_environment_after_job_start():
    workflow = (ROOT / '.github/workflows/private-beta.yml').read_text()
    release, backup = workflow.split('\n  backup:\n')
    assert release.count("inputs.operation == 'deploy' && inputs.confirm_private_beta") == 2
    assert 'default: check' in release
    assert "github.event_name == 'schedule'" in backup
    assert backup.index('environment: closed-beta') < backup.index('vars.BETA_BACKUP_ENABLED')
    assert "github.event_name == 'schedule' && 'backup' || inputs.operation" in backup
    assert 'check|backup)' in backup and 'ci_beta_remote.sh deploy' not in backup
    policy = backup.split('name: Check backup policy', 1)[1].split('run: |', 1)[1].split('      - name:', 1)[0]
    for flag in ('', 'false', 'true'):
        result = subprocess.run(['bash', '-c', policy], env={'ENABLED': flag}, capture_output=True)
        assert (result.returncode == 0) == (flag == 'true')


def test_backup_preflight_no_network_and_pinned_port(tmp_path):
    key = tmp_path / 'fixture'
    subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key)], check=True)
    public = key.with_suffix('.pub').read_text().strip()
    ssh = tmp_path / 'ssh'
    ssh.write_text('#!/bin/sh\necho "$@" >> "$RUNNER_TEMP/calls"\n')
    ssh.chmod(0o700)
    env = dict(PATH=str(tmp_path) + ':' + os.environ['PATH'], RUNNER_TEMP=str(tmp_path),
               KEY=key.read_text(), KNOWN_HOSTS='beta.invalid ' + public,
               HOST='beta.invalid', PORT='2222', LOGIN='tester')
    script = str(ROOT / 'scripts/ci_beta_remote.sh')

    def run(mode):
        result = subprocess.run(['bash', script, mode], env=env, capture_output=True, text=True)
        assert key.read_text().strip() not in result.stdout + result.stderr
        assert not list(tmp_path.glob('bezshpor-ssh.*'))
        return result.returncode

    assert run('backup') != 0
    env['KNOWN_HOSTS'] = '[beta.invalid]:2222 ' + public
    assert run('check') == 0
    calls = tmp_path / 'calls'
    assert not calls.exists()
    assert run('backup') == 0
    command = calls.read_text()
    assert 'beta_backup.sh' in command and 'beta_private.sh' not in command
    assert 'StrictHostKeyChecking=yes' in command
