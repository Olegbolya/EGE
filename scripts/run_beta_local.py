#!/usr/bin/env python3
"""Start a persistent synthetic beta on loopback, or create/rotate its owner."""
import argparse
import os
import secrets
import stat
import sys
from pathlib import Path
from cryptography.fernet import Fernet
ROOT=Path(__file__).resolve().parents[1]


def private_secret(path:Path,factory)->str:
    if path.is_symlink():raise ValueError('Secret symlinks are not allowed.')
    if not path.exists():
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as stream:
            stream.write(factory());stream.flush();os.fsync(stream.fileno())
    if not path.is_file() or path.stat().st_size>512 or stat.S_IMODE(path.stat().st_mode)&0o077:
        raise ValueError('Secret must be a regular private file (0600).')
    return path.read_text().strip()


def local_environment(data:Path)->dict[str,str]:
    raw=data.absolute()
    if any(p.is_symlink() for p in (raw,*raw.parents)):raise ValueError('Synthetic data directory must not use symlinks.')
    data=raw.resolve();data.mkdir(mode=0o700,parents=True,exist_ok=True)
    if stat.S_IMODE(data.stat().st_mode)&0o077:raise ValueError('Synthetic data directory must be private (0700).')
    jwt=private_secret(data/'jwt.secret',lambda:secrets.token_urlsafe(48))
    if len(jwt.encode())<32:raise ValueError('Synthetic JWT secret is invalid.')
    key=private_secret(data/'erasure.key',lambda:Fernet.generate_key().decode())
    Fernet(key.encode())
    return dict(BETA_MODE='true',BETA_LOCAL_TEST='true',BETA_RELEASE_READY='false',BETA_TTS_ENABLED='false',
        BETA_LLM_ENABLED='false',ENABLE_DEMO_LOGIN='false',PUBLICATION_MODE='development',
        DATABASE_URL='sqlite:///'+str(data/'beta.db'),JWT_SECRET=jwt,MEDIA_DIR=str(data/'media'),
        BETA_ERASURE_LEDGER_DIR=str(data/'erasure-ledger'),BETA_ERASURE_LEDGER_KEY=key,
        BETA_ERASURE_POLICY_REF='',BETA_BACKUP_RETENTION_DAYS='14',BETA_LOG_RETENTION_DAYS='7',
        BETA_BACKUP_STATUS_FILE=str(data/'monitor/backup-status.json'),BETA_MONITOR_TOKEN='',
        LLM_BASE_URL='',LLM_API_KEY='',LLM_FALLBACK_BASE_URL='',LLM_FALLBACK_API_KEY='',YANDEX_TTS_API_KEY='')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['serve','create-owner','rotate-owner-password'])
    parser.add_argument('email',nargs='?')
    parser.add_argument('--data',type=Path,default=ROOT/'.beta-local')
    parser.add_argument('--port',type=int,default=8088)
    args=parser.parse_args()
    if args.command!='serve' and not args.email:parser.error('Owner email required (use a fictitious address)')
    if not 1024<=args.port<=65535:parser.error('Use a port from 1024 to 65535')
    os.environ.update(local_environment(args.data))
    sys.path.insert(0,str(ROOT/'backend'))
    if args.command!='serve':
        from app.beta_cli import main as owner_main
        sys.argv=[sys.argv[0],args.command,args.email];owner_main();return
    from build_beta_site import build
    from app.main import app
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import RedirectResponse
    import uvicorn
    bundle=ROOT/'build/beta-site'
    if not bundle.exists():build(bundle)
    @app.get('/')
    def home():return RedirectResponse('/app/')
    app.mount('/app',StaticFiles(directory=bundle/'app',html=True))
    app.mount('/vendor/fonts',StaticFiles(directory=bundle/'vendor/fonts'))
    print(f'Synthetic data only: http://127.0.0.1:{args.port}/app/',flush=True)
    uvicorn.run(app,host='127.0.0.1',port=args.port)

if __name__=='__main__':main()