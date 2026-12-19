---
name: deploy-site
description: >-
  Деплой сайта «без Шпор» на продакшн http://95.105.7.135:8088/ (nginx, /var/www/ege) и откат.
  Use this skill whenever files in site/ changed and were pushed, or the user asks to update/roll back the server.
---

# Деплой сайта

1. Убедись, что изменения закоммичены и запушены: `git status` чистый, `git push` выполнен.
2. Запусти из корня репозитория: `powershell -File scripts/deploy.ps1`
   - Скрипт сам: проверит HEAD == origin/main, сделает бэкап на сервере, выложит `site/`, запишет `version.txt`, сверит версию.
3. Успех = строка `Deployed <hash> -> http://95.105.7.135:8088/`.
4. При проблеме на сайте — откат: `powershell -File scripts/deploy.ps1 -Rollback`.
5. Для визуальной проверки после крупных изменений — субагент `browser` (модель `flash`).

SSH-команды требуют сети: если песочница блокирует `ssh`/`scp`, запускай вне песочницы. Детали сервера — `docs/INFRA.md`.
