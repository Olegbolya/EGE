# Чек-лист юридической готовности к коммерческому запуску (`LEGAL_RELEASE_CHECKLIST.md`)

> **Текущий флаг системы:** `PUBLICATION_MODE=development` · **`commercial_ready=false`**  
> **Правило выпуска:** запрещено переключать `PUBLICATION_MODE=commercial` и принимать реальные платежи до закрытия всех обязательных пунктов `OWNER_ACTION` и `NOT_VERIFIED`.

| № | Область | Требование | Статус | Доказательство / комментарий |
|---|---|---|---|---|
| 1 | Контент | Отсутствие массового автоодобрения существующих 626 задач | `PASS` | Staging БД: `staged=626`, `rights_status=unknown`, `commercial_publish_allowed=false`, `external_ai_allowed=false`, `tasks_commercial_verified=0`. |
| 2 | Контент | Поддержка 9 правовых оснований (`self_created` .. `unknown`) | `PASS` | `VALID_LEGAL_BASES` в `content_governance.py`, `models.py`, `schemas.py`, `admin.py`. |
| 3 | Контент | Модель `self_created` без договора с самим собой (8 полей) | `PASS` | `owner_declaration_ref`, `creation_date`, `source_commit`, `evidence_ref`, `human_contribution`, `third_party_components`, `review_date`, `reviewer_id` валидируются в `validate_rights_basis_fields()`. |
| 4 | Контент | Экран пакетной проверки семейств генераторов (10 секций + 5 чекбоксов) | `PASS` | `backend/app/family_review.py`, `/api/admin/families*`, UI в `renderAdminFamiliesPanel()`. |
| 5 | Контент | Фактическая проверка и фиксация прав по всем 52 семействам и 484 сегментам лекций | `OWNER_ACTION` | Необходимо заполнить реальную декларацию / договоры (без вымысла) и провести предметную/редакционную проверку. |
| 6 | TTS | Yandex SpeechKit: фиксация п. 5.1 и ссылок + отделение лицензии синтеза от прав на текст | `PASS` | `SPEECHKIT_PROVIDER_TERMS` в `tts_service.py`, заголовки `X-TTS-Provider-Terms` / `X-TTS-Text-Rights-Basis`, блок `403` в `commercial` режиме. |
| 7 | LLM (РФ) | YandexGPT и Vision OCR передают `x-data-logging-enabled: false` (primary и fallback) | `PASS` | `build_llm_headers()` и `extract_text_from_image_b64()` в `llm_gateway.py`; покрыто тестами. |
| 8 | LLM (Зарубеж) | DeepSeek firewall: запрет передачи ПДн, фото, документов, профиля, ID | `PASS` | `detect_personal_data_markers()`, `anonymize_text()`, `build_anonymized_math_prompt()`, обход иностранного primary при маркерах ПДн/фото. |
| 9 | LLM (Зарубеж) | Решение владельца по трансграничной передаче (ст. 12 152-ФЗ) или переход полностью на РФ LLM | `OWNER_ACTION` | Проверить актуальный `LLM_BASE_URL` в проде и при необходимости уведомить РКН о трансграничной передаче либо полностью переключиться на YandexGPT / Cloud.ru. |
| 10 | ПДн | Реестр операций обработки (OCR, TTS, LLM, email, аналитика, бэкапы, логи) | `PASS` | Сформирован [LEGAL_DATA_FLOW.md](file:///C:/Users/Ivano/.gemini/antigravity/scratch/EGE/docs/LEGAL_DATA_FLOW.md). |
| 11 | ПДн | Перенос на российский VPS, домен, HTTPS, уведомление РКН, политика ПДн с реквизитами оператора | `OWNER_ACTION` | Сейчас используется временный staging `95.105.7.135:8088` по HTTP. |
| 12 | Регистрация | Возрастные категории (`under_14`, `age_14_17`, `adult_18_plus`), родитель-плательщик, раздельные согласия (оферта / ПДн / реклама) | `PASS` | `models.py`, `schemas.py`, `routers/auth.py`, `routers/billing.py`, `site/app/app.js`, `site/landing.js`. |
| 13 | Подписки и возвраты | Раздельное отключение автопродления, отзыв реквизитов, эл. обращение за возвратом, фиксация `tariff_version`/`terms_version`/`terms_snapshot`, **удаление ограничения `<20%`** | `PASS` | Удалено ограничение «менее 20%» в `site/landing.js` (FAQ и раздел `refund`); на бэкенде нет порога 20%. |
| 14 | Продукт | Самостоятельный выбор тем, пропуск маршрута, тренировочные тесты без аттестации (`?practice_only=true`) | `PASS` | `GET /api/topics/{id}/test?practice_only=true` и кнопка «Тренировка без зачёта» в интерфейсе. |
| 15 | Эквайринг / 54-ФЗ | Боевой эквайринг (СБП/карты), онлайн-касса (54-ФЗ), фискальные чеки | `OWNER_ACTION` | Сейчас включён тестовый режим `54-FZ-DEMO`. |
| 16 | Юр. проверка | Финальная правовая экспертиза текстов оферты, политики ПДн, согласий, декларации и квалификации продукта (необразовательная услуга / тренажёр) | `NOT_VERIFIED` | Автоматически невозможно подтвердить — требуется живой юрист (РФ). |
| 17 | Лицензии | Сохранение текстов `OFL.txt` для шрифтов и аудит `pip-licenses` | `OWNER_ACTION` | См. [LEGAL_THIRD_PARTY_LICENSES.md](file:///C:/Users/Ivano/.gemini/antigravity/scratch/EGE/docs/LEGAL_THIRD_PARTY_LICENSES.md). |
| 18 | Релиз-флаг | `commercial_ready=false` сохранён до выполнения обязательных пунктов | `PASS` | Подтверждается `/api/meta/version`. |
