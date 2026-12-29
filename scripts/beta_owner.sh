#!/usr/bin/env bash
# Interactive only. Password is entered in the container's TTY, never in the command line.
set -euo pipefail
cd "$HOME/ege-beta/current"
docker compose --env-file .env.beta -p ege-beta -f docker-compose.beta.yml exec api \
  python -m app.beta_cli rotate-owner-password owner@beta.invalid
echo 'Откройте http://127.0.0.1:8092/app/ и войдите как owner@beta.invalid'
echo 'Чтобы завершить подключение, закройте окно или нажмите Ctrl+C.'
exec sleep infinity
