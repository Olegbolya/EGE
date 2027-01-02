# Инфраструктура и деплой

> Секреты (ключи, токены, пароли) **никогда** не коммитим. Здесь только «где лежит» и «как устроено».

## Действующий порядок для закрытой беты

1. Проверь изменения локально, сделай коммит и пуш в `main`. Дождись успешного Source verification для нужного SHA. Для изменений только в документации на этом выпуск заканчивается.
2. Перед обновлением приложения запусти Private beta на `main` в режиме `check`. Проверь параметры окружения по [разделу о копировании](ROADMAP.md#резервное-копирование-закрытой-беты). Проверка настроек выполняется без подключения к серверу.
3. При выполненных условиях выпуска запусти Private beta в режиме `deploy` с подтверждением закрытого выпуска. Проверь, что задание deploy действительно выполнилось. Скрипт `scripts/beta_private.sh` создаёт резервную копию существующего стенда перед обновлением и сверяет `version.txt` через локальный порт 8092.
4. Убедись, что SHA запуска совпадает с проверенным коммитом, а серверные проверки завершились успешно. Сохрани ссылку на запуск в отчёте.

Сведения ниже о публичном сайте, порте 8088 и PowerShell относятся к прежнему способу публикации. Для закрытой беты используй только Private beta.

## Репозиторий
- GitHub: https://github.com/Olegbolya/EGE, основная ветка `main`.
- Доступ на push: `gh` CLI, аккаунт `Olegbolya` (HTTPS, токен в системном keyring).
- Автор коммитов: `Oleg <ivanovoleg771@outlook.com>`.
- ⚠️ Глобальный `credential.helper=manager` (Git Credential Manager) у агента **зависает** на `git push` (ждёт GUI). В локальном `.git/config` рабочей копии прописано:
  ```
  [credential]
      helper =
      helper = !gh auth git-credential
  ```
  В PowerShell 5.1 `git config credential.helper ""` не работает (пустой аргумент теряется) — дописывать в `.git/config` напрямую. При новом клоне — повторить.
- Файлы из Windows-tar приходят с правами 777/666 — скрипт деплоя сам выставляет 755/644.

## Продакшн-сервер
| Параметр | Значение |
|---|---|
| IP | `95.105.7.135` (hostname `bst-server`), Ubuntu |
| Сайт | http://95.105.7.135:8088/ |
| SSH | алиас `bst` в `~/.ssh/config` → пользователь `deploy`, ключ `~/.ssh/bst_server` |
| Права | `deploy` в группах `sudo` (без пароля), `docker` |
| Веб-сервер | nginx 1.24, конфиг `server { listen 8088; root /var/www/ege; }` в `/etc/nginx/sites-enabled/` |
| Web root | `/var/www/ege` (владелец `root`, пишем через `sudo`) |
| Назначение | **Сервер для обкатки**; после валидации продукта — переезд на отдельный российский VPS (см. `scripts/vps-migrate.sh`) |
| Ресурсы | 12 vCPU, 15 GiB RAM (~12 GiB свободно), 98 GiB SSD (~58 GiB свободно), Docker 29.9.0 |
| Локация | РФ, г. Уфа, АО «Уфанет» (`AS57128`, `95.105.7.135`) — сервер физически в РФ (закрывает требование первичной локализации БД по 152-ФЗ) |
| Занятые порты хоста | `80`, `443`, `3000`, `3002`, `3110`, `5432` (127.0.0.1), `6379` (127.0.0.1), `8001` — чужие сервисы, не трогать и не занимать; `8088` — наш nginx. Стек «без Шпор» (`/opt/ege`) изолирован в Docker Compose с named volumes (`ege_pgdata`, `ege_media`) и публикует только `127.0.0.1:8089` |
| Бэкапы | `~deploy/backups/ege-<timestamp>.tgz`, хранятся последние 10 |
| Версия | `/version.txt` на сайте = короткий hash задеплоенного коммита |

На сервере также есть `/var/www/html`, `/var/www/certbot` и Docker — это другие проекты, **не трогаем**.

## Структура репозитория
```
site/            ← ровно то, что лежит в /var/www/ege (index.html = лендинг)
scripts/deploy.ps1
docs/            ← вся проектная документация (план, решения, инфраструктура)
.agents/         ← ИИ-команда: роли и навыки (skills)
AGENTS.md        ← постоянные правила для ИИ-агентов
```

## Деплой
```powershell
git push                                   # сначала всё в GitHub
powershell -File scripts/deploy.ps1        # проверяет чистоту дерева и что HEAD == origin/main
powershell -File scripts/deploy.ps1 -Rollback   # откат на последний бэкап
```
Скрипт: упаковывает `site/` → `scp` → бэкап текущей версии → распаковка в `/var/www/ege.new` → подмена каталога → проверка `version.txt`.
Перезапуск nginx для статики не нужен. При изменении конфига nginx: `ssh bst "sudo nginx -t && sudo systemctl reload nginx"`.

## GitHub Secrets и автодеплой (GitHub Actions)
Секреты хранятся в **GitHub → Settings → Secrets and variables → Actions → Repository secrets** (ключи никогда не коммитятся):
- Подключённые ключи LLM:
  - `LLM_API_KEY_DEEPSEEK` → основной провайдер (`LLM_API_KEY`, по умолчанию `https://api.deepseek.com/v1` / `deepseek-chat`).
  - `LLM_API_KEY_AI_STUDIO_YANDEX` → резервный провайдер (`LLM_FALLBACK_API_KEY`, по умолчанию `https://llm.api.cloud.yandex.net/v1`).
- Опционально для удалённого автодеплоя (и автоматического переноса ключей при смене VPS):
  - `DEPLOY_SSH_KEY` (приватный SSH-ключ деплоя; если не задан, CI прогоняет тесты и пропускает шаг SSH-деплоя);
  - `DEPLOY_HOST` (по умолчанию `95.105.7.135`), `DEPLOY_USER` (`deploy`), `DEPLOY_PORT` (`22`).
- Несекретные переменные (**Variables**):
  - `LLM_BASE_URL`, `LLM_MODEL` — переопределить основной эндпоинт/модель;
  - `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_MODEL` — переопределить резерв;
  - `YANDEX_FOLDER_ID` — если задан и `LLM_FALLBACK_MODEL` пуст, автоматически подставится `gpt://<folder_id>/yandexgpt-lite/latest`.

Workflows:
- `.github/workflows/deploy.yml` — при `push` в `main` прогоняет `pytest`, а при наличии `DEPLOY_SSH_KEY` деплоит `site/` и `backend/`, безопасно обновляет только `LLM_*` строки в `/opt/ege/.env` (не трогая `POSTGRES_PASSWORD`/`JWT_SECRET`), перезапускает Docker и проверяет `/version.txt`, `/api/health`, `/app/`.
- `.github/workflows/benchmark-llm.yml` — ручной запуск (`workflow_dispatch`) сравнения провайдеров через `scripts/benchmark_llm.py` с выгрузкой отчёта в Summary и артефакты.

## Открытые вопросы
- [ ] Домен + HTTPS (certbot на сервере уже есть) — отложено на этап после обкатки.
- [x] Где физически находится сервер — г. Уфа, РФ (АО «Уфанет», `AS57128`), требование первичной локализации БД по 152-ФЗ выполнено.
- [x] Статичность IP `95.105.7.135` — подтверждено Олегом (статический, 2026-12-19).
- [ ] Переезд с `bst-server` на отдельный российский VPS перед масштабированием (переносимая сборка `docker-compose.yml` + `deploy/nginx/ege.conf` + `scripts/vps-migrate.sh`).
- [x] Переход на Docker Compose + CI-деплой (GitHub Actions: `.github/workflows/deploy.yml`, `.github/workflows/benchmark-llm.yml`; для включения удалённого SSH-шага достаточно добавить `DEPLOY_SSH_KEY`).
