#!/usr/bin/env python3
"""Start a persistent synthetic beta on loopback, or create/rotate its owner."""
import argparse
import os
import secrets
import sys
from pathlib import Path
from build_beta_site import build
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('command', choices=['serve','create-owner','rotate-owner-password'])
p.add_argument('email', nargs='?')
p.add_argument('--data',type=Path,default=ROOT/'.beta-local')
p.add_argument('--port',type=int,default=8088)
a=p.parse_args()
if a.command!='serve' and not a.email: p.error('Owner email required (use a fictitious address)')
a.data=a.data.resolve();a.data.mkdir(mode=0o700,parents=True,exist_ok=True)
secret=a.data/'jwt.secret'
if not secret.exists():
    fd=os.open(secret,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:f.write(secrets.token_urlsafe(48))
os.environ.update(BETA_MODE='true',BETA_LOCAL_TEST='true',BETA_RELEASE_READY='false',BETA_TTS_ENABLED='false',ENABLE_DEMO_LOGIN='false',PUBLICATION_MODE='development',DATABASE_URL='sqlite:///'+str(a.data/'beta.db'),JWT_SECRET=secret.read_text().strip(),MEDIA_DIR=str(a.data/'media'),LLM_BASE_URL='',LLM_API_KEY='',LLM_FALLBACK_API_KEY='',YANDEX_TTS_API_KEY='')
sys.path.insert(0,str(ROOT/'backend'))
if a.command!='serve':
    from app.beta_cli import main
    sys.argv=[sys.argv[0],a.command,a.email];main()
else:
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
    print(f'Synthetic data only: http://127.0.0.1:{a.port}/app/',flush=True)
    uvicorn.run(app,host='127.0.0.1',port=a.port)
