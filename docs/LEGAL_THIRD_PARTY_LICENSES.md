# Реестр сторонних лицензий и зависимостей (`LEGAL_THIRD_PARTY_LICENSES.md`)

> **Статус документа:** технический перечень зависимостей по состоянию репозитория `937476e` + Legal Phase 3.  
> **Оговорка:** лицензии отдельных версий пакетов и шрифтов рекомендуется перепроверить перед коммерческим релизом (`OWNER_ACTION`).

## 1. Python-зависимости (`backend/requirements.txt`)

| Пакет | Версия / ограничение | Типичная лицензия (требует сверки в dist-info) | Применение |
|---|---|---|---|
| `fastapi` | `>=0.115.0` | MIT | Web/API фреймворк |
| `uvicorn[standard]` | `>=0.30.0` | BSD-3-Clause | ASGI-сервер |
| `sqlalchemy` | `>=2.0.35` | MIT | ORM / доступ к БД |
| `psycopg[binary]` | `>=3.2.0` | LGPL-3.0-or-later | Драйвер PostgreSQL *(проверить условия динамической линковки при распространении бинарей)* |
| `pydantic` | `>=2.9.0` | MIT | Валидация схем |
| `pydantic-settings` | `>=2.5.0` | MIT | Конфигурация из env |
| `PyJWT` | `>=2.9.0` | MIT | JWT-аутентификация |
| `httpx` | `>=0.27.0` | BSD-3-Clause | HTTP-клиент (LLM, TTS, OCR) |
| `pytest` | `>=8.3.0` | MIT | Тестирование (dev/CI) |
| `alembic` | `>=1.13.0` | MIT | Миграции схемы БД |

*(Для автоматической выгрузки точных лицензий из установленного окружения можно выполнить `pip-licenses` в CI/контейнере.)*

## 2. Системные и Docker-образы

| Компонент | Образ / источник | Назначение | Лицензионная заметка |
|---|---|---|---|
| Python Runtime | `python:3.12-slim` (`backend/Dockerfile`) | Выполнение бэкенда | PSF License (Python) + пакеты Debian (GPL/MIT/BSD и др.) |
| PostgreSQL + pgvector | `pgvector/pgvector:pg16` (`docker-compose.yml`) | СУБД + векторное расширение | PostgreSQL License + PostgreSQL-like (pgvector) |
| Nginx (если используется на хосте) | Системный пакет | Reverse proxy | BSD-2-Clause |

## 3. Шрифты, локально размещённые в репозитории (`site/vendor/fonts/`)

| Семейство шрифтов | Файлы (18 `.woff2`) | Типичная лицензия | Статус проверки |
|---|---|---|---|
| `Manrope` | `site/vendor/fonts/manrope-*.woff2` | SIL Open Font License 1.1 (OFL-1.1) | `OWNER_ACTION` (сохранить файл текста лицензии `OFL.txt` рядом или в архиве) |
| `Unbounded` | `site/vendor/fonts/unbounded-*.woff2` | SIL Open Font License 1.1 (OFL-1.1) | `OWNER_ACTION` (сохранить `OFL.txt`) |
| `JetBrains Mono` | `site/vendor/fonts/jetbrains-mono-*.woff2` | SIL Open Font License 1.1 (OFL-1.1) | `OWNER_ACTION` (сохранить `OFL.txt`) |

## 4. Облачные API-лицензии и условия (не open-source)

| Сервис | Ссылка | Ключевая оговорка |
|---|---|---|
| Yandex Cloud SpeechKit | https://yandex.ru/legal/cloud_terms_speechkit/ | Коммерческое использование стандартных голосов допускается (вкл. п. 5.1), **но** не предоставляет прав на исходный текст. |
| Оферта Yandex Cloud | https://yandex.ru/legal/cloud_oferta/ | Базовый договор оказания облачных услуг; проверить аккаунт владельца. |
| DeepSeek API | `[OWNER_ACTION: приложить актуальный URL Terms/Privacy]` | Используется **только** для обезличенных запросов без ПДн, фото и документов. |

## 5. Собственная визуальная графика (маскоты и SVG-виджеты)

- Маскоты «Кот Пифагор» и «Бобёр Байт» (`site/app/mascots.js`), SVG-виджеты (`site/app/modules/widgets.js`), мини-песочница Python (`site/app/modules/mini_python.js`) — `[OWNER_ACTION: зафиксировать основание прав (self_created / commissioned_work и т.д.) в декларации или договоре]`.
