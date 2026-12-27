# LEGAL THIRD PARTY LICENSES — Сводка сторонних лицензий

> Полный реестр с уведомлениями об авторских правах и ссылками на локальные файлы лицензий находится в корне репозитория: [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

## Проверенные файлы лицензий в репозитории
- `site/app/vendor/katex/LICENSE` — **MIT License** (KaTeX `katex.min.js`, `katex.min.css` и **20** шрифтов `KaTeX_*.woff2`, Khan Academy). **Не SIL OFL 1.1.**
- `site/vendor/fonts/manrope/OFL.txt` — **SIL Open Font License 1.1** (**10** `.woff2`).
- `site/vendor/fonts/unbounded/OFL.txt` — **SIL Open Font License 1.1** (**4** `.woff2`).
- `site/vendor/fonts/jetbrains-mono/OFL.txt` — **SIL Open Font License 1.1** (**4** `.woff2`).

## Критические замечания
1. `psycopg[binary]` распространяется под **LGPL-3.0-only** — использование в закрытом веб-сервисе допускается без раскрытия кода приложения при сохранении unmodified-библиотеки.
2. Перед коммерческим запуском рекомендуется сохранить снапшот транзитивных зависимостей через `pip-licenses --format=markdown` внутри финального production-образа.
3. Официальные тексты условий внешних API (Yandex SpeechKit, YandexGPT, DeepSeek) учтены в [LEGAL_PROVIDER_REGISTER.md](LEGAL_PROVIDER_REGISTER.md).
