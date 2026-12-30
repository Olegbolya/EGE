#!/usr/bin/env python3
"""One-shot external beta watchdog. Scoped monitor token; no learner or owner session data."""
from __future__ import annotations
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import ssl
import stat
import subprocess
import time
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPSHandler, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Never forward a bearer token to a redirected host.


def private_file(path: Path) -> bytes:
    path = path.absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Symlinks are not allowed for watchdog configuration or secrets.')
    st = path.stat()
    if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o077 or st.st_size > 65536:
        raise ValueError('Expected a private regular file (0600 or stricter, <=64 KiB).')
    return path.read_bytes()


def validate_base(url: str) -> str:
    parsed = urlsplit(url)
    if (not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment
            or parsed.path not in ('', '/') or parsed.scheme not in ('http', 'https')):
        raise ValueError('Use one HTTP(S) origin without credentials, path, query or fragment.')
    if parsed.scheme == 'http' and parsed.hostname not in ('127.0.0.1', '::1', 'localhost'):
        raise ValueError('Remote monitoring requires verified HTTPS.')
    _ = parsed.port  # Validate malformed ports before any network call.
    return url.rstrip('/')


def request_json(opener, request: Request, timeout: float) -> dict:
    with opener.open(request, timeout=timeout) as response:
        if response.status != 200:
            raise ValueError('Unexpected HTTP status.')
        body = response.read(65537)
        if len(body) > 65536:
            raise ValueError('Monitoring response exceeds size limit.')
        result = json.loads(body)
        if not isinstance(result, dict):
            raise ValueError('Expected a JSON object.')
        return result


def check(config: dict, *, opener=None) -> dict:
    base = validate_base(config['base_url'])
    token = private_file(Path(config['token_file'])).decode('ascii').strip()
    if len(token) < 32 or '\n' in token or '\r' in token:
        raise ValueError('A dedicated monitor token (at least 32 characters) is required.')
    timeout = float(config.get('timeout_seconds', 5))
    if not 0.1 <= timeout <= 20:
        raise ValueError('Timeout must be between 0.1 and 20 seconds.')
    opener = opener or build_opener(NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    checks = []
    try:
        health = request_json(opener, Request(base + '/api/health'), timeout)
        if health.get('status') != 'ok' or health.get('db') != 'ok':
            raise ValueError('Health or database check failed.')
        checks.append({'key': 'api_reachable', 'status': 'pass'})
    except Exception:
        checks.append({'key': 'api_reachable', 'status': 'critical'})
        # Do not echo arbitrary server text, URL, credentials or exception strings.
        return {'ok': False, 'checks': checks, 'scope': 'external_watchdog'}
    try:
        report = request_json(opener, Request(base + '/api/beta/operations/monitor-check',
            data=b'{}', headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'},
            method='POST'), timeout)
        allowed = {'database', 'api_errors', 'disk', 'backup', 'budget', 'erasure', 'critical_issues'}
        items = report.get('checks')
        if not isinstance(items, list):
            raise ValueError('Invalid monitoring response.')
        clean = []
        for item in items:
            if item.get('key') not in allowed or item.get('status') not in {'pass','disabled','warning','critical'}:
                raise ValueError('Invalid monitoring item.')
            clean.append({'key': item['key'], 'status': item['status']})
        if {c['key'] for c in clean} != allowed or len(clean) != len(allowed):
            raise ValueError('Missing or duplicated monitoring checks.')
        checks.extend(clean)
    except Exception:
        checks.append({'key': 'monitor_authorization_or_response', 'status': 'critical'})
    return {'ok': all(c['status'] in {'pass','disabled'} for c in checks),
            'checks': checks, 'scope': 'external_watchdog'}


def run_once(config: dict, *, opener=None, runner=subprocess.run) -> dict:
    """Lock, check, deliver on a changed state, then persist an identity-free receipt."""
    state_file = Path(config['state_file']).absolute()
    parent = state_file.parent
    if any(p.is_symlink() for p in (state_file, *state_file.parents)):
        raise ValueError('Unsafe state directory.')
    if not parent.exists():
        parent.mkdir(parents=True, mode=0o700)
    if parent.stat().st_mode & 0o077:
        raise ValueError('Watchdog state directory must be private (0700).')
    notify = config.get('notify_argv')
    if not isinstance(notify, list) or not notify or not all(isinstance(v,str) and v for v in notify) or not Path(notify[0]).is_absolute():
        raise ValueError('Configure an absolute notification command, as a JSON argv list. Shells are not used.')
    lock_path = parent / '.watchdog.lock'
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | getattr(os,'O_NOFOLLOW',0), 0o600)
    with os.fdopen(fd, 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = json.loads(private_file(state_file)) if state_file.exists() else {}
        report = check(config, opener=opener)
        fingerprint = hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
        report['changed'] = previous.get('last_delivered_fingerprint') != fingerprint
        delivered = not report['changed']
        if report['changed']:
            try:
                response = runner(notify, input=json.dumps(report, sort_keys=True), text=True,
                    capture_output=True, timeout=10, check=False,
                    env={'PATH':'/usr/bin:/bin', 'LANG':'C.UTF-8'})
                delivered = response.returncode == 0
            except (OSError, subprocess.SubprocessError):
                delivered = False
        state = {'checked_at_unix': int(time.time()), 'checks': report['checks'],
                 'last_delivered_fingerprint': fingerprint if delivered else previous.get('last_delivered_fingerprint'),
                 'delivery_confirmed_by_command': delivered}
        tmp = parent / ('.watchdog-' + secrets.token_hex(8))
        try:
            with tmp.open('x') as out:
                os.chmod(tmp,0o600);json.dump(state,out);out.flush();os.fsync(out.fileno())
            os.replace(tmp,state_file)
        finally:
            tmp.unlink(missing_ok=True)
        report['delivery_confirmed_by_command'] = delivered
        report['delivery_proof_scope'] = 'configured_command_exit_status; operator must verify the real recipient'
        return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    args=parser.parse_args()
    try:
        report=run_once(json.loads(private_file(args.config)))
        print(json.dumps(report,sort_keys=True))
        return 0 if report['ok'] and report['delivery_confirmed_by_command'] else 1
    except (ValueError,TypeError,KeyError,OSError):
        print(json.dumps({'ok':False,'error':'Invalid private watchdog configuration; no secrets logged.'}))
        return 2


if __name__=='__main__':
    raise SystemExit(main())
