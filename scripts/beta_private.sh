#!/usr/bin/env bash
# Run only from a new, private release directory on the deploy host.
set -euo pipefail
umask 077
root="$HOME/ege-beta"
cd "$root/releases/$1"
exec 9>"$root/deploy.lock"
flock -n 9
mkdir -p "$root/approved-legal" "$root/backups"
if [[ ! -e "$root/.env.beta" ]]; then
    python3 - "$root" <<'PY'
from pathlib import Path
import secrets, sys
root = Path(sys.argv[1])
password = secrets.token_hex(32)
s = Path('.env.beta.example').read_text()
s = s.replace('POSTGRES_PASSWORD=\n', 'POSTGRES_PASSWORD='+password+'\n')
s = s.replace('REPLACE_WITH_URL_ENCODED_PASSWORD', password)
s = s.replace('JWT_SECRET=\n', 'JWT_SECRET='+secrets.token_hex(48)+'\n')
with (root/'.env.beta').open('x') as out:
    out.write(s)
PY
fi
grep -qx 'BETA_RELEASE_READY=false' "$root/.env.beta"
ln -s "$root/.env.beta" .env.beta
ln -s "$root/approved-legal" approved-legal
export BACKUP_DIR="$root/backups" BETA_DB_USER=ege_beta BETA_DB_NAME=ege_beta
dc=(docker compose --env-file .env.beta -p ege-beta -f docker-compose.beta.yml)
if [[ -L "$root/current" ]]; then
    bash "$root/current/scripts/beta_backup.sh"
fi
"${dc[@]}" up -d --build --wait --wait-timeout 240
"${dc[@]}" exec -T api python -m app.beta_drafts
"${dc[@]}" exec -T api python - < scripts/beta_check_server.py
curl -fsS http://127.0.0.1:8092/api/auth/id/options | python3 -c 'import json,sys; v=json.load(sys.stdin); assert v["beta"] and not any(v[k] for k in ("providers","demo","registration_open","synthetic_only"))'
curl -fsS http://127.0.0.1:8092/app/ >/dev/null
test "$(curl -fsS http://127.0.0.1:8092/version.txt)" = "$(cat backend/version.txt)"
test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8092/api/topics)" = 401
bash scripts/beta_backup.sh
ln -sfn "$PWD" "$root/current.next"
mv -Tf "$root/current.next" "$root/current"
