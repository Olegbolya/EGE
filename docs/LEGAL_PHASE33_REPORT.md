# LEGAL_PHASE33_REPORT — Итоговый отчёт LEGAL PHASE 3.3 (Final Consistency Fixes)

> Дата: 2026-12-27 · Базовый коммит: `476ba8e` · Режим: `PUBLICATION_MODE=development`, **`commercial_ready=false`**.
> Реальные списания не включены, юридические документы не подписаны, статус `approved` ни одному семейству автоматически не присвоен.

## 1. Выполнение 4 блоков аудита

| № | Блок | Результат | Статус |
|---:|---|---|---|
| 1 | Реальная БД и миграция `p33-cat-d-v1` | Проведена read-only проверка всех **`629`** живых записей `Task`; найдено **`26`** старых сюжетных формулировок Category D (вкл. `18` из первичного снимка) + `3` остаточных упоминания в лекциях/редакционных батчах. Создана версионированная неразрушающая миграция `content_migration_p33.py`, исправлен `seed.py`, в `deploy.yml` добавлены бэкап, проверка восстановления во временной БД `ege_restore_check`, `dry-run`, `apply` и post-check. | **PASS** *(числа после деплоя ниже)* |
| 2 | Ограниченная область одобрения прав | Запрещено массовое одобрение всей темы по `topic_id`. Реализованы `select_scoped_family_tasks`, `approve-preview`, сохранение `approved_version_ids`/`scope_meta` и безопасный отзыв конкретного пакета `POST /api/admin/rights-batches/{basis_id}/revoke`. | **PASS** |
| 3 | Коммерческая доставка и защита согласия родителя | В `commercial` режиме запрещён `demo_test`, без SMTP возвращается `503`, токен/ссылка никогда не раскрываются инициатору. Добавлен `verify-email` с одноразовым кодом, привязка к `student_id` и `consent_version`, и принудительное применение `is_parent_consent_valid` на `POST /api/orders`, `POST /api/tutor/chat`, `POST /api/tutor/check-part2` и `POST /api/parent/link`. | **PASS** |
| 4 | Учёт возвратов НПД (422-ФЗ, ст. 8, ч. 3) | Разделены `cash_flow` и `npd_income`. Возврат уменьшает исходный период признания дохода. Добавлена отмена возврата и необратимый без ручной проверки флаг `npd_status_lost`. Покрыты все 8 сценариев тестами. | **PASS** |

## 2. Фактические показатели и проверка стенда (`3ae7311`, CI/Deploy run `52160924775`)

- **Проверенных записей БД (до / после):** **`629`** / **`655`** (`629` активных `staged` + `26` исторических `withdrawn`).
- **Проверка восстановления бэкапа (`ege_restore_check`):** `restore_check_tasks=629`, `restore_check_attempts=26` — **PASS**.
- **Старых активных условий Category D (до / после миграции `p33-cat-d-v1`):** **`26`** → **`0`**.
- **Новых созданных версий (`template_version="v2.1-p33"`):** **`26`** (`rights_status="unknown"`, `publish_status="staged"`).
- **Сохранённых исторических попыток / контрольных:** **`26` / `2`** (без потерь; `flagged_with_history_count=1`).
- **Неподтверждённых материалов в БД (`rights_status="unknown"`):** **`655`** (`0` автоодобрено).
- **Full-repo CI `pytest` (`52160924775`):** **`99 passed, 6 warnings in 16.90s`**.
- **Staging backend Docker `pytest`:** **`95 passed, 4 skipped, 6 warnings in 32.14s`**.
- **Живой `/api/meta/version`:** `version="3ae7311"`, `publication_mode="development"`, **`commercial_ready=false`**, `tasks_commercial_verified=0`, `tasks_unverified_live=0`.
- **Живой `/api/admin/finance/npd-summary`:** `environment_scope="production_only"`, `timezone="Europe/Moscow (UTC+3)"`, `npd_refund_legal_basis="422-ФЗ, ст. 8, ч. 3"`, `cash_flow=0`, `npd_income=0` (демо-заказ `1 490 ₽` строго исключён).
- **Остаточные задачи владельца:**
  1. Настроить реальный SMTP (`SMTP_HOST`, `SMTP_FROM`, `SMTP_USER`, `SMTP_PASSWORD`) для коммерческого подтверждения родителя.
  2. Заполнить реальные реквизиты НПД (ФИО, ИНН, email, адрес) и провести пакетное рассмотрение контента (с явной областью `family_id` / `template_version` / `content_version_ids`).
  3. Провести финальную правовую экспертизу перед переводом `PUBLICATION_MODE=commercial` и `commercial_ready=true`.
