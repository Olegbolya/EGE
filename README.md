# без Шпор — ИИ-школа подготовки к ЕГЭ и ОГЭ

Математика и информатика с ИИ-репетитором. Прод: http://95.105.7.135:8088/

| Документ | О чём |
|---|---|
| [docs/ROADMAP.md](docs/ROADMAP.md) | План по этапам и статусы |
| [docs/decisions/](docs/decisions/) | Принятые и обсуждаемые решения |
| [docs/INFRA.md](docs/INFRA.md) | Сервер, доступы, деплой |
| [AGENTS.md](AGENTS.md) | Правила для ИИ-агентов |
| [.agents/skills/ege-team](.agents/skills/ege-team/SKILL.md) | ИИ-команда: роли и маршрутизация моделей |

Деплой: `git push` → `powershell -File scripts/deploy.ps1`.

## Закрытая бета (отдельная сборка)

Инструкция для локальной синтетической проверки, повторного аудита и безопасного выпуска: [docs/CLOSED_BETA_IMPLEMENTATION.md](docs/CLOSED_BETA_IMPLEMENTATION.md). Используйте отдельный `docker-compose.beta.yml` и готовый `build/beta-site`, а не публичный лендинг. До подтверждения прав, согласий и инфраструктуры приглашения реальных семей заблокированы.
