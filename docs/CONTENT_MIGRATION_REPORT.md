# CONTENT_MIGRATION_REPORT — Отчёт версионированной миграции `p33-cat-d-v1`

> Версия миграции: `p33-cat-d-v1` · Новый `template_version`: **`v2.1-p33`**.
> Модуль: `backend/app/content_migration_p33.py` · Запуск в CI/CD: `.github/workflows/deploy.yml`.

## 1. Правила безопасности миграции
1. **Резервная копия до миграции:** `./scripts/backup_db.sh backup` (`pg_dump | gzip`).
2. **Проверка восстановления:** создаётся временная БД `ege_restore_check`, дамп разворачивается в неё, сверяются `count(*) FROM tasks` и `count(*) FROM attempts`, после чего временная БД удаляется.
3. **Dry-run до применения:** `python -m app.content_migration_p33 --dry-run` (без изменений в БД).
4. **Неразрушающее применение:** старые записи `Task` **не удаляются**, история `Attempt` / `TestSubmission` / `AssessmentSession` / `MockExam` / `Bookmark` **не изменяется**, старые `ContentVersion.payload` остаются неизменными (помечаются `withdrawn=True`).
5. **Замена:** создаётся точное количество новых независимых задач из переработанных генераторов (`rights_status="unknown"`, `publish_status="staged"`, `commercial_publish_allowed=False`).
6. **Исправление `seed.py`:** учёт только активных не отозванных задач при автозаполнении, чтобы снятые legacy-записи не блокировали пополнение на свежей БД.
7. **Редакционные и лекционные остатки:** заменены `3` остаточных упоминания в `editorial/batch_02.py` (каналы телеметрии вместо лампочек с 2 заводов), `editorial/batch_03.py` (книжные сканеры вместо труб/резервуара), `lectures_oge_math_full.py` (карточки/компасы вместо билетов/фонариков).

## 2. Итоги применения на staging
*(Будет заполнено точными числами из CI/Deploy run и живого `GET /api/admin/content-migration/audit` после деплоя.)*
