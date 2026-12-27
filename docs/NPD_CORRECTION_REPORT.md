# NPD_CORRECTION_REPORT — Учёт возвратов НПД по 422-ФЗ (ст. 8, ч. 3)

> Модуль: `backend/app/npd_finance.py` · Админка: `site/app/app.js` · Тесты: `backend/tests/test_legal_phase33.py`.

## 1. Разделение `Cash Flow` и `NPD Income`
В ответе `GET /api/admin/finance/npd-summary` теперь раздельно возвращаются:
1. **`cash_flow` (движение денежных средств по дате фактической операции, `Europe/Moscow`, `UTC+3`):**
   - `month_inflow_rub`, `month_outflow_rub`, `month_net_rub`
   - `year_inflow_rub`, `year_outflow_rub`, `year_net_rub`
   - `cross_year_refund_outflows_rub`
2. **`npd_income` (налогооблагаемый доход НПД по 422-ФЗ, ст. 8, ч. 3):**
   - Возврат **всегда уменьшает доход налогового периода (`год/месяц МСК`), в котором был получен исходный доход (`order.paid_at`)**.
   - **Контрольный пример (покрыт автотестом):** платёж **`14 300 ₽`** в декабре 2026 + возврат **`10 000 ₽`** в январе 2027:
     - Декабрь 2026: `npd_income.month_net_rub = 4 300 ₽`, `cash_flow.month_net_rub = 14 300 ₽`.
     - Январь 2027: `npd_income.month_refund_adjustments_rub = 0 ₽`, `cash_flow.month_outflow_rub = 10 000 ₽`.

## 2. Отмена возврата и необратимость утраты права на НПД
- **`POST /api/admin/finance/refunds/{refund_id}/cancel`:** переводит возврат в `cancelled`, пересчитывает заказ и статус чека НПД, восстанавливает доход исходного периода оплаты.
- **`npd_status_lost`:** при превышении годового лимита `2 400 000 ₽` статус автоматически фиксируется как `lost=True` (`manual_restore_required=True`). Последующий возврат, снижающий внутренний пересчёт ниже `2 400 000 ₽`, **НЕ восстанавливает статус НПД автоматически** — требуется ручная проверка в ФНС и явное действие администратора (`POST /api/admin/finance/npd-status-lost`).
