# FAMILY_APPROVAL_SCOPE — Ограниченная область пакетного подтверждения прав

> Исправлен `POST /api/admin/families/{topic_id}/approve` (`backend/app/routers/admin.py`) и добавлены `approve-preview` и отзыв конкретного пакета.

## 1. Запрет массового одобрения по `topic_id`
Вызов `POST /api/admin/families/{topic_id}/approve` без явного указания хотя бы одного селектора области (`family_id`, `template_version` или непустой `content_version_ids`) **отклоняется с HTTP `400`**.

## 2. Жёсткие исключения (`select_scoped_family_tasks` в `family_review.py`)
Никогда не попадают в пакетное одобрение семейства:
- отозванные задания (`publish_status == "withdrawn"`);
- неизвестные и сторонние источники (`legacy_unknown`, `unknown`, `third_party`);
- ручные задачи и ИИ-черновики (`manual`, `staff`, `ai_draft`, `ai_assisted`);
- задачи другого `family_id`, другого `template_version` или с `content_version_id`, не вошедшим в проверенный список (новые версии, созданные после проверки, не затрагиваются).

## 3. Предпросмотр и отзыв пакета
- **`POST /api/admin/families/{topic_id}/approve-preview`:** до одобрения возвращает точное число затрагиваемых объектов, список `task_id` / `content_version_id`, исходные шаблоны, категории происхождения, ограничения и изменения статусов, а также список исключённых объектов с причиной.
- **Фиксация версий:** на `RightsBasis` сохраняются `approved_version_ids` и `scope_meta`.
- **`POST /api/admin/rights-batches/{basis_id}/revoke`:** безопасно отзывает **только** конкретный пакет `basis_id` (`rights_status="revoked"`, `commercial_publish_allowed=False`, `ContentPermission.allowed=False`), не затрагивая остальные одобренные семейства.
- Массовое юридическое одобрение в рамках Phase 3.3 **не выполнялось**.
