#!/usr/bin/env bash
set -euo pipefail

# Скрипт быстрого переезда стека «без Шпор» на новый российский VPS.
# Использование:
#   ./scripts/vps-migrate.sh export [backup_dir]
#   ./scripts/vps-migrate.sh import <archive.tar.gz>

APP_DIR="${APP_DIR:-/opt/ege}"
WEB_DIR="${WEB_DIR:-/var/www/ege}"
MEDIA_VOLUME="${MEDIA_VOLUME:-ege_media}"
COMPOSE_FILE="${APP_DIR}/docker-compose.yml"

ACTION="${1:-}"
TARGET="${2:-}"

read_env_var() {
  local key="$1"
  local default_val="$2"
  if [[ -f "${APP_DIR}/.env" ]]; then
    local val
    val="$(grep -E "^${key}=" "${APP_DIR}/.env" | tail -n1 | cut -d'=' -f2- || true)"
    echo "${val:-$default_val}"
  else
    echo "${default_val}"
  fi
}

cmd_export() {
  local out_dir="${TARGET:-./ege-backup}"
  local stamp
  stamp="$(date +%Y%m%d_%H%M%S)"
  local work_dir="${out_dir}/ege_export_${stamp}"
  local archive="${out_dir}/ege_backup_${stamp}.tar.gz"

  mkdir -p "${work_dir}"
  echo "[1/5] Копируем .env..."
  if [[ -f "${APP_DIR}/.env" ]]; then
    cp "${APP_DIR}/.env" "${work_dir}/.env"
  else
    echo "WARN: ${APP_DIR}/.env не найден" >&2
  fi

  local pg_user pg_db
  pg_user="$(read_env_var POSTGRES_USER ege)"
  pg_db="$(read_env_var POSTGRES_DB ege)"

  echo "[2/5] Снимаем дамп PostgreSQL (${pg_db})..."
  docker compose -f "${COMPOSE_FILE}" exec -T db pg_dump -U "${pg_user}" -d "${pg_db}" --clean --if-exists > "${work_dir}/db.sql"

  echo "[3/5] Выгружаем Docker volume ${MEDIA_VOLUME}..."
  docker run --rm \
    -v "${MEDIA_VOLUME}:/data:ro" \
    -v "$(realpath "${work_dir}"):/backup" \
    alpine tar -czf /backup/media.tar.gz -C /data .

  echo "[4/5] Архивируем статику ${WEB_DIR}..."
  if [[ -d "${WEB_DIR}" ]]; then
    tar -czf "${work_dir}/www.tar.gz" -C "${WEB_DIR}" .
  else
    echo "WARN: ${WEB_DIR} не найден" >&2
  fi

  echo "[5/5] Собираем общий архив ${archive}..."
  tar -czf "${archive}" -C "${out_dir}" "ege_export_${stamp}"
  rm -rf "${work_dir}"
  echo "Готово: ${archive}"
}

cmd_import() {
  local archive="${TARGET}"
  if [[ -z "${archive}" || ! -f "${archive}" ]]; then
    echo "Укажите существующий архив: $0 import <archive.tar.gz>" >&2
    exit 1
  fi

  local tmp_dir
  tmp_dir="$(mktemp -d)"
  trap 'rm -rf "${tmp_dir}"' EXIT

  echo "[1/6] Распаковываем архив..."
  tar -xzf "${archive}" -C "${tmp_dir}"
  local src_dir
  src_dir="$(find "${tmp_dir}" -mindepth 1 -maxdepth 1 -type d | head -n1)"
  if [[ -z "${src_dir}" ]]; then
    echo "Не найдена папка внутри архива" >&2
    exit 1
  fi

  mkdir -p "${APP_DIR}" "${WEB_DIR}"
  echo "[2/6] Восстанавливаем .env..."
  if [[ -f "${src_dir}/.env" ]]; then
    cp "${src_dir}/.env" "${APP_DIR}/.env"
    chmod 600 "${APP_DIR}/.env"
  fi

  echo "[3/6] Поднимаем PostgreSQL..."
  docker compose -f "${COMPOSE_FILE}" up -d db
  local pg_user pg_db
  pg_user="$(read_env_var POSTGRES_USER ege)"
  pg_db="$(read_env_var POSTGRES_DB ege)"

  echo "Ждём готовности PostgreSQL..."
  for _ in $(seq 1 30); do
    if docker compose -f "${COMPOSE_FILE}" exec -T db pg_isready -U "${pg_user}" -d "${pg_db}" >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done

  echo "[4/6] Восстанавливаем дамп БД..."
  if [[ -f "${src_dir}/db.sql" ]]; then
    docker compose -f "${COMPOSE_FILE}" exec -T db psql -U "${pg_user}" -d "${pg_db}" < "${src_dir}/db.sql"
  fi

  echo "[5/6] Восстанавливаем Docker volume ${MEDIA_VOLUME} и ${WEB_DIR}..."
  docker volume create "${MEDIA_VOLUME}" >/dev/null
  if [[ -f "${src_dir}/media.tar.gz" ]]; then
    docker run --rm \
      -v "${MEDIA_VOLUME}:/data" \
      -v "${src_dir}:/backup:ro" \
      alpine sh -c "rm -rf /data/* && tar -xzf /backup/media.tar.gz -C /data"
  fi
  if [[ -f "${src_dir}/www.tar.gz" ]]; then
    tar -xzf "${src_dir}/www.tar.gz" -C "${WEB_DIR}"
  fi

  echo "[6/6] Собираем и запускаем API..."
  docker compose -f "${COMPOSE_FILE}" up -d --build api
  echo "Импорт завершён! Проверьте nginx-конфиг deploy/nginx/ege.conf и curl http://127.0.0.1:8089/api/health"
}

case "${ACTION}" in
  export) cmd_export ;;
  import) cmd_import ;;
  *)
    echo "Использование: $0 {export [backup_dir] | import <archive.tar.gz>}" >&2
    exit 1
    ;;
esac
