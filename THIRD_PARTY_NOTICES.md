> **Примечание поставки 2026-12-30:** бинарные шрифты из исходного архива в эту поставку не входят; сохранены уведомления и хеши. Их восстановление из собственного исходного ZIP описано в `delivery/OPERATIONS_RU.md`. Прежние заявления о проверке лицензий ниже относятся к исходному документу и не переутверждаются этой работой.

# THIRD_PARTY_NOTICES — Сторонние компоненты, шрифты и библиотеки проекта «без Шпор»

> Дата актуализации: 2026-12-27 (LEGAL PHASE 3.2).
> Все лицензии проверены по официальным источникам правообладателей.
> **Важно:** шрифтам **KaTeX** НЕ присваивается лицензия SIL OFL 1.1 — они распространяются под лицензией **MIT** (Khan Academy).

## 1. Шрифты (vendored локально в репозитории)

| Компонент | Путь | Кол-во файлов | Правообладатель | Официальная лицензия | Коммерческое использование | Файл лицензии в репо |
|---|---|---:|---|---|---|---|
| **Manrope** | `site/vendor/fonts/manrope/` | 10 `.woff2` | The Manrope Project Authors (Mikhail Sharanda) | **SIL Open Font License 1.1 (OFL-1.1)** | Разрешено (нельзя продавать шрифт сам по себе) | `site/vendor/fonts/manrope/OFL.txt` |
| **Unbounded** | `site/vendor/fonts/unbounded/` | 4 `.woff2` | The Unbounded Project Authors (Studio Koto / NaN / Parity / Web3 Foundation) | **SIL Open Font License 1.1 (OFL-1.1)** | Разрешено (нельзя продавать шрифт сам по себе) | `site/vendor/fonts/unbounded/OFL.txt` |
| **JetBrains Mono** | `site/vendor/fonts/jetbrains-mono/` | 4 `.woff2` | JetBrains s.r.o. / The JetBrains Mono Project Authors | **SIL Open Font License 1.1 (OFL-1.1)** | Разрешено (нельзя продавать шрифт сам по себе) | `site/vendor/fonts/jetbrains-mono/OFL.txt` |
| **KaTeX Fonts** (`KaTeX_*.woff2`) | `site/app/vendor/katex/fonts/` | 20 `.woff2` | Khan Academy (`KaTeX/katex-fonts`) | **MIT License** (НЕ OFL!) | Разрешено при сохранении уведомления об авторских правах и текста лицензии | `site/app/vendor/katex/LICENSE` |

## 2. Клиентские библиотеки (vendored локально)

| Компонент | Путь | Лицензия | Коммерческое использование | Файл лицензии |
|---|---|---|---|---|
| **KaTeX** (`katex.min.js`, `katex.min.css`) | `site/app/vendor/katex/` | **MIT License** (Copyright © 2013–2020 Khan Academy and other contributors) | Разрешено | `site/app/vendor/katex/LICENSE` |

## 3. Серверные Python-пакеты (`backend/requirements.txt`)

| Пакет | Официальная лицензия | Примечание по коммерческому использованию |
|---|---|---|
| `fastapi` | MIT | Разрешено |
| `uvicorn[standard]` | BSD-3-Clause | Разрешено |
| `sqlalchemy` | MIT | Разрешено |
| `psycopg[binary]` | **LGPL-3.0-only** | Разрешено для коммерческих сервисов (при неизменённой библиотеке код приложения не обязан открываться под LGPL; при модификации самой библиотеки изменения публикуются под LGPL) |
| `pydantic` | MIT | Разрешено |
| `pydantic-settings` | MIT | Разрешено |
| `PyJWT` | MIT | Разрешено |
| `httpx` | BSD-3-Clause | Разрешено |
| `pytest` (dev/CI) | MIT | Разрешено |
| `alembic` | MIT | Разрешено |

*(Полная транзитивная выгрузка установленных версий: `pip-licenses` в CI/Docker при подготовке релиза.)*

## 4. Базовые Docker-образы и внешние сервисы

| Компонент | Лицензия / условия |
|---|---|
| `pgvector/pgvector:pg16` | PostgreSQL License + pgvector PostgreSQL-like License |
| `python:3.12-slim` | PSF License (Debian userland — открытые лицензии) |
| **Yandex SpeechKit** | [Условия использования SpeechKit](https://yandex.ru/legal/cloud_terms_speechkit/) (вкл. п. 1.3.2, 1.3.3, 5.1) и [Оферта Yandex Cloud](https://yandex.ru/legal/cloud_oferta/) |
| **YandexGPT / AI Studio** | [Условия Yandex AI Studio](https://yandex.ru/legal/cloud_terms_yandex_ai_studio/) (передача `x-data-logging-enabled: false`) |
| **DeepSeek API** | Ограничено обезличенными математическими запросами без ПДн; резервный контур — локальный разбор / российский API |

## 5. Собственные графические ресурсы (inline SVG)

В каталоге `site/` растровые изображения (`.png`, `.jpg`, `.webp`, `.gif`, отдельные `.svg`) отсутствуют. Маскоты («Кот Пифагор», «Бобёр Байт») и интерактивные схемы реализованы встроенным SVG в:
- `site/app/mascots.js`
- `site/app/modules/widgets.js`
- `site/landing.js`
