#!/usr/bin/env bash
# Private beta only. Pauses writes, verifies a disposable PG restore, snapshots media,
# encrypts everything, then restarts only the API that was already running.
set -euo pipefail
umask 077
export BETA_BACKUP_KEY_FILE=${BETA_BACKUP_KEY_FILE:-$HOME/ege-beta/keys/snapshot.key}
export BETA_BACKUP_STATUS_HOST_FILE=${BETA_BACKUP_STATUS_HOST_FILE:-$HOME/ege-beta/status/backup-status.json}
cd "$(dirname "$0")/.."
: "${BACKUP_DIR:?Set absolute protected backup path (0700)}"
: "${BETA_BACKUP_KEY_FILE:?Set independent key file (0600)}"
: "${BETA_DB_USER:?Set beta database user}"
: "${BETA_DB_NAME:?Set beta database name}"
: "${BETA_BACKUP_STATUS_HOST_FILE:?Set status file outside backup/media roots}"
[[ "$BACKUP_DIR" = /* && "$BETA_BACKUP_KEY_FILE" = /* ]]
[[ "$BETA_DB_USER" =~ ^[a-zA-Z_][a-zA-Z0-9_]{0,62}$ ]]
[[ "$BETA_DB_NAME" =~ ^[a-zA-Z_][a-zA-Z0-9_]{0,62}$ ]]
[[ "$BETA_DB_NAME" != postgres && "$BETA_DB_NAME" != template0 && "$BETA_DB_NAME" != template1 ]]
DC=(docker compose --env-file .env.beta -p ege-beta -f docker-compose.beta.yml)
command -v docker >/dev/null
command -v flock >/dev/null
# Use the API image's Python dependencies without database access or service secrets.
image=$("${DC[@]}" images -q api | head -n1)
[[ -n "$image" ]]
snapshot_python() {
  local uid
  uid="$(id -u):$(id -g)"
  if docker info --format '{{json .SecurityOptions}}' | grep -q rootless; then uid=0:0; fi
  docker run --rm -i --network none --user "$uid" --workdir /work \
    -v "$(pwd -P)/scripts:/work/scripts:ro" -v "$BACKUP_DIR:$BACKUP_DIR" \
    -v "$BETA_BACKUP_KEY_FILE:$BETA_BACKUP_KEY_FILE:ro" \
    -v "$(dirname "$BETA_BACKUP_STATUS_HOST_FILE"):$(dirname "$BETA_BACKUP_STATUS_HOST_FILE")" \
    "$image" python "$@"
}
snapshot_python - "$BACKUP_DIR" "$BETA_BACKUP_KEY_FILE" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,'scripts')
from beta_snapshot import protect_dir,read_key,no_symlinks
root=protect_dir(Path(sys.argv[1]));key=no_symlinks(Path(sys.argv[2]));read_key(key)
if root==key or root in key.parents: raise SystemExit('Key must be independent of snapshots.')
PY
exec 9>"$BACKUP_DIR/.lock"
flock -n 9 || exit 1
api_id=$("${DC[@]}" ps -q api)
[[ -n "$api_id" && "$(docker inspect --format '{{.State.Running}}' "$api_id")" = true ]]
tmp=$(mktemp -d "$BACKUP_DIR/.beta-private-XXXXXXXX")
stamp=$(date -u +%Y%m%dT%H%M%SZ)
checkdb="beta_restore_${stamp,,}_$$"
created=0
stopped=0
cleanup() {
  rc=$?
  set +e
  if [[ "$created" = 1 ]]; then "${DC[@]}" exec -T db dropdb -U "$BETA_DB_USER" --if-exists "$checkdb"; fi
  rm -rf -- "$tmp"
  if [[ "$stopped" = 1 ]]; then
    "${DC[@]}" start api || rc=1
  fi
  if [[ "$stopped" = 1 ]]; then
    "${DC[@]}" up -d --no-recreate --no-deps --wait --wait-timeout 180 api || rc=1
  fi
  exit "$rc"
}
trap cleanup EXIT
# No public/main compose file is ever referenced.
"${DC[@]}" stop api
stopped=1
"${DC[@]}" exec -T db pg_dump -U "$BETA_DB_USER" -d "$BETA_DB_NAME" -Fc --no-owner --no-acl > "$tmp/database.dump"
[[ -s "$tmp/database.dump" ]]
"${DC[@]}" exec -T db createdb -U "$BETA_DB_USER" "$checkdb"
created=1
"${DC[@]}" exec -T db pg_restore -U "$BETA_DB_USER" -d "$checkdb" --exit-on-error --no-owner --no-acl < "$tmp/database.dump"
sql='SELECT count(*) FROM users; SELECT count(*) FROM topics; SELECT count(*) FROM attempts; SELECT count(*) FROM beta_invitations;'
"${DC[@]}" exec -T db psql -U "$BETA_DB_USER" -d "$BETA_DB_NAME" -At -v ON_ERROR_STOP=1 -c "$sql" > "$tmp/source-counts"
"${DC[@]}" exec -T db psql -U "$BETA_DB_USER" -d "$checkdb" -At -v ON_ERROR_STOP=1 -c "$sql" > "$tmp/restored-counts"
cmp "$tmp/source-counts" "$tmp/restored-counts"
"${DC[@]}" exec -T db dropdb -U "$BETA_DB_USER" "$checkdb"
created=0
mkdir -m 700 "$tmp/media"
"${DC[@]}" run --rm --no-deps --user 0:0 -v "$tmp/media:/snapshot-media" --entrypoint python api -c \
  'import shutil; shutil.copytree("/app/media", "/snapshot-media", dirs_exist_ok=True, symlinks=True)'
"${DC[@]}" run --rm --no-deps --user 0:0 -v "$tmp/media:/snapshot-media" --entrypoint chown api -Rh "$(stat -c '%u:%g' "$tmp")" /snapshot-media
args=(create --database "$tmp/database.dump" --database-format postgresql --verified-postgres-dump
  --media "$tmp/media" --output "$BACKUP_DIR" --key-file "$BETA_BACKUP_KEY_FILE"
  --status-file "$BETA_BACKUP_STATUS_HOST_FILE" --retention-days "${BETA_BACKUP_RETENTION_DAYS:-14}")
if [[ -n "${BETA_BACKUP_MIRROR_DIR:-}" ]]; then args+=(--mirror "$BETA_BACKUP_MIRROR_DIR"); fi
snapshot_python scripts/beta_snapshot.py "${args[@]}"
if [[ -d "$HOME/ege-beta/monitor" ]]; then
  python3 - "$BETA_BACKUP_STATUS_HOST_FILE" "$HOME/ege-beta/monitor" <<'PYTHON'
import json, os, sys
from pathlib import Path
status=json.loads(Path(sys.argv[1]).read_text())
dest=Path(sys.argv[2])/'backup-status.json'
tmp=dest.with_suffix('.tmp')
tmp.write_text(json.dumps({key:status[key] for key in ('success','verified_at','encrypted','integrity_verified','offsite_verified')}))
tmp.chmod(0o644)
os.replace(tmp,dest)
PYTHON
fi
snapshot_python scripts/beta_snapshot.py prune --directory "$BACKUP_DIR" --key-file "$BETA_BACKUP_KEY_FILE"
# An optional mirror is not proof of off-server storage. Verify a separate host,
# restore there, replay the erasure ledger, then attach the operator receipt.
printf 'Encrypted snapshot verified locally. Off-server restore still requires operator evidence.\n'
