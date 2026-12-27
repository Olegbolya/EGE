# Реестр контента и правовых оснований («без Шпор») — LEGAL PHASE 3

> **Статус документа:** черновик технической инвентаризации (НЕ является юридическим заключением).  
> **Режим публикации:** `PUBLICATION_MODE=development` · **`commercial_ready=false`**.  
> **Массовое автоодобрение:** НЕ выполнялось. Все 626 активных задач в staging БД остаются в статусе `staged / rights_status=unknown / subject_review=draft / editorial_review=draft / commercial_publish_allowed=false / external_ai_allowed=false`.

## 1. Поддерживаемые правовые основания (`VALID_LEGAL_BASES`, 10 типов — Phase 3.1)

Реализовано в [content_governance.py](file:///C:/Users/Ivano/.gemini/antigravity/scratch/EGE/backend/app/content_governance.py) и [models.py](file:///C:/Users/Ivano/.gemini/antigravity/scratch/EGE/backend/app/models.py) с учётом ст. 1228, 1257, 1259, 1270, 1274, 1334, 1335.1 ГК РФ:

| Код основания | Назначение | Обязательные подтверждающие поля | Требуется ли договор (`agreement_ref`) |
|---|---|---|---|
| `self_created` | Самостоятельное создание владельцем | `owner_declaration_ref`, `creation_date`, `source_commit`, `evidence_ref`, `human_contribution`, `review_date`, `reviewer_id` (+ `third_party_components`) | **Нет** (договор с самим собой не требуется) |
| `editorial_rework` | Собственная редакционная переработка | `human_contribution`, `evidence_ref`, `review_date`, `reviewer_id` | **Нет** |
| `employee_work` | Служебное произведение (штатный сотрудник) | `agreement_ref` (не заглушка), `territory`, `term_type` | Да |
| `commissioned_work` | Договор авторского заказа / подрядчик | `agreement_ref` (не заглушка), `territory`, `term_type` | Да |
| `licensed_content` | Сторонняя лицензия | `agreement_ref` (не заглушка), `territory`, `term_type`, при необходимости `attribution_text` | Да |
| `ai_assisted` | Самостоятельное создание с помощью ИИ (обязателен вклад человека) | `human_contribution`, `evidence_ref`, `review_date`, `reviewer_id`, плюс `owner_declaration_ref` **или** `agreement_ref` | Опционально |
| `unprotected_method` | Общеизвестная формула / неохраняемый метод | `evidence_ref`, `review_date`, `reviewer_id` | Нет |
| `public_domain` | Общественное достояние | `evidence_ref`, `review_date`, `reviewer_id` | Нет |
| `statutory_exception` | Использование по прямому исключению закона (вкл. ст. 1274 ГК РФ) | `evidence_ref`, `review_date`, `reviewer_id` | Нет |
| `unknown` | Неустановленное происхождение (по умолчанию) | Публикация в `commercial` и `external_ai` запрещена | — |

> **Важные оговорки (Phase 3.1):**
> - Использование ИИ само по себе **не является** автоматическим подтверждением исключительных авторских прав.
> - Отсутствие технических совпадений внутри базы **не доказывает** отсутствие заимствований из внешних источников.
> - Заглушки `""`, `INTERNAL-TEMPLATE-2026`, `todo`, `tbd`, `none`, `n/a`, `-`, `unknown` запрещены.

## 2. Семейства контента (инвентаризация)

| Группа | Файлы / модули | Объём | Текущий правовой статус | Доказательство прав |
|---|---|---|---|---|
| Основные генераторы задач (4 темы) | `backend/app/generators.py` (`_gen_math1`, `_gen_math2`, `_gen_inf1`, `_gen_inf2`) | Часть 626 задач (52 темы) | `unknown` | `[OWNER_ACTION: оформить декларацию или договор]` |
| Дополнительные генераторы (48 тем) | `backend/app/generators_extra.py`, `generators_more.py`, `generators_kim32.py`, `generators_kim40.py`, `generators_kim44.py`, `generators_kim48.py`, `generators_kim52.py` | Часть 626 задач | `unknown` | `[OWNER_ACTION: проверить через экран пакетной проверки]` |
| Вторичные и третичные подсемейства (контрольные) | `backend/app/generators_subfamilies.py` (`SUBFAMILY_GENERATORS`, `CONTROL_EXTRA_FAMILIES` — 34 третичных) | Динамические варианты для 156 сочетаний (тема × сложность) | `unknown` | `[OWNER_ACTION: включить в проверку соответствующих семейств]` |
| Лекции (52 темы, 484 сегмента) | `backend/app/lectures.py`, `lectures_*.py`, `lecture_pedagogy.py` | 484 сегмента | `unknown` (права на текст **отделены** от лицензии SpeechKit) | `[OWNER_ACTION: заполнить декларацию/договор на тексты]` |
| Редакторская переработка (13 партий) | `backend/app/editorial/batch_01.py` .. `batch_13.py` | 484/484 сегмента | `draft` / `unknown` | `[OWNER_ACTION: подтвердить авторство и провести предметную проверку]` |
| 4 пилотных разбора (Section 8) | `math-5-ex2`, `inf-1-ex2`, `oge-math-2-s7`, `oge-inf-1-ex1` | 4 сегмента (встроены в `lec["segments"]`) | `unknown` | `[OWNER_ACTION: зафиксировать основание]` |
| Код проверки и маршрута | `backend/app/answer_checker.py`, `route_engine.py`, `code_sandbox.py` | Служебный код | — | `[OWNER_ACTION: зафиксировать права на ПО]` |

Подробный список коммитов и функций по семействам доступен в [content-provenance-registry.md](file:///C:/Users/Ivano/.gemini/antigravity/scratch/EGE/docs/content-provenance-registry.md) и в интерактивном экране **Админ-панель → Пакетная проверка семейств генераторов** (`GET /api/admin/families`, `GET /api/admin/families/{topic_id}`, `POST /api/admin/families/{topic_id}/approve`).

## 3. Процедура одобрения семейства

1. Администратор/рецензент открывает семейство в `GET /api/admin/families/{topic_id}` (10 секций: файл/функция, исходный шаблон, варианты сюжетов, 10 детерминированных примеров, ответы/решения, используемые материалы, история Git, потенциальные совпадения, правовое основание, коммерческий статус).
2. Подтверждаются все 5 обязательных пунктов чек-листа (`checked_template`, `checked_samples`, `checked_overlaps`, `checked_third_party`, `checked_legal_basis`).
3. Выбирается одно из 9 оснований и заполняются реальные доказательные поля (без заглушек и вымысла).
4. `POST /api/admin/families/{topic_id}/approve` обновляет **только не отозванные задачи данного `topic_id`** и пишет запись в `audit_events`.
5. Предметная, редакционная и аудио-проверка остаются отдельными этапами перед переводом `publish_status` в `live`.
