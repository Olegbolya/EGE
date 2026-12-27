# PARENT_CONSENT_VALIDATION — Коммерческая валидация и принудительное применение согласия родителя

> Изменены: `backend/app/config.py`, `backend/app/models.py`, `backend/app/main.py`, `backend/app/parent_privacy.py`, `backend/app/routers/parent.py`, `backend/app/routers/billing.py`, `backend/app/routers/tutor.py`.

## 1. Исключение утечки токена и имитации доставки
- В `PUBLICATION_MODE=commercial`:
  - `delivery_mode="demo_test"` **запрещён** (`400 Bad Request`).
  - При незаданных `SMTP_HOST` / `SMTP_FROM` возвращается **`503 Service Unavailable`** (успешная верификация никогда не имитируется).
  - При настроенном SMTP токен и `confirm_url` **не возвращаются инициатору запроса** ни в `POST /api/parent-consent/request`, ни в `GET /api/parent-consent/status` — доставка выполняется только законному представителю на email.
- Демонстрационная ссылка сохраняется **исключительно** для `development` / `sandbox` и всегда помечается `is_demo_verification=True`, `commercial_valid=False`.

## 2. Разделённая проверка (не два булевых поля!)
Введены отдельные поля и шаги на `ParentConsentRequest`:
1. `delivery_status` (`demo_link | sent | failed | not_configured`);
2. **`POST /api/parent-consent/{token}/verify-email`** — проверка одноразового OTP-кода (`email_code_hash` → `email_verified_at`);
3. `POST /api/parent-consent/{token}/confirm` — привязка к конкретному `student_id` и `consent_version`, обязательное имя родителя, `parent_action_at`, `authority_checked_at`, `authority_verification_method`.

Двух булевых флагов клиента недостаточно для получения `commercial_valid=True`!

## 3. Применение `is_parent_consent_valid` на реальных операциях
В `PUBLICATION_MODE=commercial` без валидного коммерческого согласия законного представителя блокируются (`403 Forbidden`):
- **`POST /api/orders`** — оформление платного доступа для бенефициара `under_14` / `age_14_17` (в т.ч. через родительский кабинет);
- **`POST /api/tutor/chat` и `POST /api/tutor/check-part2`** — для учеников `under_14`;
- **`POST /api/parent/link`** — привязка аккаунта ребёнка `under_14`.
