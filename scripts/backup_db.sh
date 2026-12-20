#!/usr/bin/env bash
set -euo pipefail

# Резервное копирование и восстановление PostgreSQL («без Шпор»)
# Использование:
#   ./scripts/backup_db.sh backup
#   ./scripts/backup_db.sh restore /opt/ege/backups/ege_2026-12-20_03-00.sql.gz

CONTAINER="${DB_CONTAINER:-ege_db}"
DB_USER="${POSTGRES_USER:-ege}"
DB_NAME="${POSTGRES_DB:-ege}"
BACKUP_DIR="${BACKUP_DIR:-/opt/ege/backups}"
KEEP_DAYS="${KEEP_DAYS:-14}"

cmd="${1:-backup}"

case "$cmd" in
  backup)
    mkdir -p "$BACKUP_DIR"
    stamp="$(date +%Y-%m-%d_%H-%M)"
    out="${BACKUP_DIR}/ege_${stamp}.sql.gz"
    echo "[backup] Dumping ${DB_NAME} from ${CONTAINER} -> ${out}"
    docker exec "$CONTAINER" pg_dump -U "$DB_USER" -d "$DB_NAME" | gzip > "$out"
    ls -lh "$out"
    find "$BACKUP_DIR" -name "ege_*.sql.gz" -mtime +"$KEEP_DAYS" -delete
    echo "[backup] Done (retention: ${KEEP_DAYS}d)."
    ;;
  restore)
    file="${2:-}"
    if [[ -z "$file" || ! -f "$file" ]]; then
      echo "Usage: $0 restore <path-to-dump.sql.gz>" >&2
      exit 1
    fi
    echo "[restore] Restoring ${file} -> ${CONTAINER}/${DB_NAME}"
    gunzip -c "$file" | docker exec -i "$CONTAINER" psql -U "$DB_USER" -d "$DB_NAME"
    echo "[restore] Done."
    ;;
  *)
    echo "Unknown command: $cmd (expected backup|restore)" >&2
    exit 1
    ;;
esac
