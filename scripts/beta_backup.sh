#!/usr/bin/env bash
# Use a dedicated beta compose project and protected backup directory.
# Dump and verify by restoring to a new disposable database; never restore over live data.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
: "${BACKUP_DIR:?Set absolute protected backup path}"
: "${BETA_DB_USER:?Set beta database user}"
: "${BETA_DB_NAME:?Set beta database name}"
[[ "$BACKUP_DIR" = /* && "$BETA_DB_NAME" != postgres && "$BETA_DB_NAME" != template0 && "$BETA_DB_NAME" != template1 ]]
DC=(docker compose --env-file .env.beta -p ege-beta -f docker-compose.beta.yml)
mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
exec 9>"$BACKUP_DIR/.lock"
flock -n 9 || exit 1
stamp=$(date -u +%Y%m%dT%H%M%SZ)
tmp=$(mktemp "$BACKUP_DIR/.beta-$stamp-XXXXXX")
checkdb="beta_restore_${stamp,,}_$$"
created=0
cleanup() {
  rm -f "$tmp"
  if [[ "$created" = 1 ]]; then "${DC[@]}" exec -T db dropdb -U "$BETA_DB_USER" --if-exists "$checkdb"; fi
}
trap cleanup EXIT
"${DC[@]}" exec -T db pg_dump -U "$BETA_DB_USER" -d "$BETA_DB_NAME" -Fc --no-owner --no-acl > "$tmp"
[[ -s "$tmp" ]]
"${DC[@]}" exec -T db createdb -U "$BETA_DB_USER" "$checkdb"
created=1
"${DC[@]}" exec -T db pg_restore -U "$BETA_DB_USER" -d "$checkdb" --exit-on-error --no-owner --no-acl < "$tmp"
"${DC[@]}" exec -T db psql -U "$BETA_DB_USER" -d "$checkdb" -v ON_ERROR_STOP=1 -c 'SELECT count(*) FROM users; SELECT count(*) FROM beta_invitations; SELECT count(*) FROM topics; SELECT count(*) FROM attempts;'
"${DC[@]}" exec -T db dropdb -U "$BETA_DB_USER" "$checkdb"
created=0
mv "$tmp" "$BACKUP_DIR/beta-$stamp.dump"
sha256sum "$BACKUP_DIR/beta-$stamp.dump" > "$BACKUP_DIR/beta-$stamp.dump.sha256"
find "$BACKUP_DIR" -maxdepth 1 -type f \( -name 'beta-*.dump' -o -name 'beta-*.dump.sha256' \) -mtime +14 -delete
printf 'Verified backup: %s\n' "$BACKUP_DIR/beta-$stamp.dump"
