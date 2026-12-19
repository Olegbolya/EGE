# Инфраструктура и деплой

> Секреты (ключи, токены, пароли) **никогда** не коммитим. Здесь только «где лежит» и «как устроено».

## Репозиторий
- GitHub: https://github.com/Olegbolya/EGE, основная ветка `main`.
- Доступ на push: `gh` CLI, аккаунт `Olegbolya` (HTTPS, токен в системном keyring).
- Автор коммитов: `Oleg <ivanovoleg771@outlook.com>`.

## Продакшн-сервер
| Параметр | Значение |
|---|---|
| IP | `95.105.7.135` (hostname `bst-server`), Ubuntu |
| Сайт | http://95.105.7.135:8088/ |
| SSH | алиас `bst` в `~/.ssh/config` → пользователь `deploy`, ключ `~/.ssh/bst_server` |
| Права | `deploy` в группах `sudo` (без пароля), `docker` |
| Веб-сервер | nginx 1.24, конфиг `server { listen 8088; root /var/www/ege; }` в `/etc/nginx/sites-enabled/` |
| Web root | `/var/www/ege` (владелец `root`, пишем через `sudo`) |
| Бэкапы | `~deploy/backups/ege-<timestamp>.tgz`, хранятся последние 10 |
| Версия | `/version.txt` на сайте = короткий hash задеплоенного коммита |

На сервере также есть `/var/www/html`, `/var/www/certbot` и Docker — это другие проекты, **не трогаем**.

## Структура репозитория
```
site/            ← ровно то, что лежит в /var/www/ege (index.html = лендинг)
scripts/deploy.ps1
docs/            ← вся проектная документация (план, решения, инфраструктура)
.agents/         ← ИИ-команда: роли и навыки (skills)
AGENTS.md        ← постоянные правила для ИИ-агентов
```

## Деплой
```powershell
git push                                   # сначала всё в GitHub
powershell -File scripts/deploy.ps1        # проверяет чистоту дерева и что HEAD == origin/main
powershell -File scripts/deploy.ps1 -Rollback   # откат на последний бэкап
```
Скрипт: упаковывает `site/` → `scp` → бэкап текущей версии → распаковка в `/var/www/ege.new` → подмена каталога → проверка `version.txt`.
Перезапуск nginx для статики не нужен. При изменении конфига nginx: `ssh bst "sudo nginx -t && sudo systemctl reload nginx"`.

## Открытые вопросы
- [ ] Домен + HTTPS (certbot на сервере уже есть).
- [ ] Где физически находится сервер — важно для 152-ФЗ (персональные данные граждан РФ должны храниться в РФ).
- [ ] Когда появится бэкенд — перейти на Docker Compose + CI-деплой (GitHub Actions).
