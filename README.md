# BeSecurity

[![Русский](https://img.shields.io/badge/%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-FB5E01?style=for-the-badge)](README.md) [![English](https://img.shields.io/badge/English-555555?style=for-the-badge)](README.en.md)

Проверка безопасности **своего** сайта, SaaS или Telegram-бота с помощью ИИ-агента: сначала разведка и атака на себя, потом план, потом исправления по тому, что известно, и повторная проверка каждого исправленного пункта.

Для тех, кто делает сервис с ИИ и не считает себя программистом. Работает в Claude Code, Codex и Cursor. Всё по-русски. Факты, версии и звёзды — на 02.12.2026.

## Как это работает

| Этап | Что происходит | Кто делает | Что получаешь |
|---|---|---|---|
| 0. Скрипты | Ключи в файлах и истории git, открытые `.env`, `.git`, бэкапы, заголовки сайта — бесплатно, без токенов ИИ | `scripts/` | раздел отчёта |
| 1. Аудит | Весь код по чек-листу из 113 пунктов, только чтение | агент-аудитор | `.besecurity/report-<дата>.md` |
| 2. Атака | По желанию: 12 ручных атак и ИИ-пентестеры — **только на твоём staging** (копии сайта с тестовыми данными) и по файлу разрешения | агент-пентестер | дополнение к отчёту |
| 3. План | Что чинить первым, что делает агент, что ты сам | главный скилл | `.besecurity/plan.md` |
| 4. Исправление | Только после твоего «ок», по пунктам плана | агент-исправитель | правки в коде + отметки в плане |
| 5. Повторная проверка | Те же проверки для исправленного: закрыто или нет | аудитор | обновлённый отчёт |
| Сервер | Если у тебя свой VPS: защита SSH без риска закрыть себе доступ, только после «делай» | агент сервера | `.besecurity/server-<дата>.md` |

Перед правками агент **всегда останавливается** и ждёт «ок». Папку `.besecurity/` добавь в `.gitignore`.

## Установка

**1. Claude Code, одной командой (плагин):**

```
/plugin marketplace add mo184-daniil/BeSecurity
/plugin install besecurity@besecurity
```

**2. Вручную** — скопируй четыре папки в `.claude/` своего проекта (или в `~/.claude/` — тогда во всех проектах). Из папки, куда скачан репозиторий:

bash:
```
mkdir -p ../мой-проект/.claude && cp -r agents skills knowledge scripts ../мой-проект/.claude/
```

PowerShell:
```
New-Item -ItemType Directory -Force ..\мой-проект\.claude | Out-Null
Copy-Item -Recurse -Force agents, skills, knowledge, scripts ..\мой-проект\.claude\
```

Папки `knowledge/` и `scripts/` нужны скиллам: они ищут их рядом с собой.

**3. Codex / Cursor** — скопируй `skills/`, `knowledge/`, `scripts/` в `.agents/` своего проекта и положи `AGENTS.md` в корень проекта:

bash:
```
mkdir -p ../мой-проект/.agents && cp -r skills knowledge scripts ../мой-проект/.agents/ && cp AGENTS.md ../мой-проект/
```

PowerShell:
```
New-Item -ItemType Directory -Force ..\мой-проект\.agents | Out-Null
Copy-Item -Recurse -Force skills, knowledge, scripts ..\мой-проект\.agents\
Copy-Item AGENTS.md ..\мой-проект\
```

Перед установкой прочитай, что ставишь, — это правило для любых чужих скиллов (пункт Д9), и для этого набора тоже.

## Как пользоваться

Открой ИИ в папке своего проекта и скажи:

| Что сказать | Что будет |
|---|---|
| `/besecurity` (в плагине — `/besecurity:besecurity`) или «проверь безопасность моего проекта перед запуском» | Весь конвейер: этапы 0–3 и остановка перед правками |
| «ок» или «ок 1, 3, 5» | Исправление одобренных строк плана, потом повторная проверка |
| «продолжи проверку безопасности» | Продолжение с места остановки по `.besecurity/state.md` |
| «проверь ключи в git» | Только этап 0 |
| «атакуй мой staging» | Этап 2 — сначала понадобится файл разрешения ([шаблон](knowledge/templates/authorization.md)) |
| «ломают ли мой сервер» | Дорожка VPS: разведка и план, ничего не меняется без «делай» |

Атаку на staging и сервер в Claude Code удобнее запускать отдельной сессией: `claude --agent security-pentester`, `claude --agent server-hardening`.

### Если у тебя 30 минут

Из корня своего проекта (`<набор>` — папка, куда скопирован BeSecurity, например `.claude`):

```
node <набор>/scripts/check_secrets.mjs --history     # ключи во всей истории git
python <набор>/scripts/check_site.py твой-домен.ru   # открытые .env, .git, бэкапы, Swagger, заголовки
npm audit --omit=dev                                 # уязвимые пакеты (для Python: pip-audit)
```

В Windows без команды `python` — `py`. Потом: Supabase → Advisors → Security (или Firebase → Rules) — ошибок быть не должно. Нашёлся ключ — **сначала перевыпусти его у провайдера**, потом разбирайся с кодом и историей git.

## Что внутри

```
skills/besecurity/          главный скилл: ведёт по конвейеру
skills/besecurity-*/        этапы: scan, audit, attack, plan, fix, recheck, server
agents/                     агенты Claude Code: security-auditor, security-pentester, security-fixer, server-hardening
knowledge/checklist/        INDEX.md (одна строка на пункт) + 15 групп, покрытие рилсов
knowledge/tools.md          инструменты: команда установки и запуска, вердикт, «чего не брать»
knowledge/law.md            что можно проверять, УК РФ, правила хостингов
knowledge/server.md         защита VPS по шагам с откатом
knowledge/bundles.md        чужие связки агентов: что брать, что нет
knowledge/templates/        отчёт, план, состояние, файл разрешения
scripts/                    check_secrets.mjs (Node 18+), check_site.py (Python 3.10+, без библиотек)
```

Чек-лист: база и RLS, ключи, вход и права, оплата, ввод, ИИ-функции, файлы, лимиты, открытые адреса, заголовки, зависимости, сервер, бэкапы и реакция, атака на себя и необязательная группа **«Если твой продукт — Telegram-бот / Mini App»** (проверка `initData`, подписка через `getChatMember`, вебхук с `secret_token`, токен бота, фрейм Telegram Web). Оглавление — [knowledge/checklist/INDEX.md](knowledge/checklist/INDEX.md).

## Чего набор не делает

- Не проверяет и не атакует чужие сайты. Атака — только твой localhost (по файлу разрешения) или staging (по файлу разрешения и правилам пентеста хостинга) — [law.md](knowledge/law.md#где-можно-атаковать-localhost-и-staging). На Vercel Hobby пентест запрещён — только localhost.
- Не правит код без твоего «ок» и ничего не ставит без «да».
- Не читает `.env` и не проверяет «живость» ключей у провайдеров.
- Не заменяет профессиональный пентест: один прогон ИИ-аудита находит не всё — повторяй аудит в новом чате.
- Не даёт юридических консультаций. Закон о самом сайте (персональные данные, РКН, оферта) — в отдельном репозитории BeRKN.

## Источники и лицензия

Рилсы, документация и бюллетени — [SOURCES.md](SOURCES.md). Чужие части и их лицензии — [THIRD_PARTY.md](THIRD_PARTY.md). Лицензия — [MIT](LICENSE).

## Об авторе

Привет! Я моушен-дизайнер, тимлид в performance-рекламе. Не программист: продукты собираю с ИИ-агентами — как и те, для кого этот набор.

В Telegram-канале [беЦк](https://t.me/danil_betsk) рассказываю, как делаю продукты с ИИ, и выкладываю бесплатные материалы.

[![Telegram: беЦк](https://img.shields.io/badge/Telegram-%D0%B1%D0%B5%D0%A6%D0%BA-26A5E4?logo=telegram&logoColor=white)](https://t.me/danil_betsk)

Этот набор — один из шагов перед запуском: защита — [BeSecurity](https://github.com/mo184-daniil/BeSecurity), закон РФ — [BeRKN](https://github.com/mo184-daniil/BeRKN), SEO и продвижение — [BeSEO](https://github.com/mo184-daniil/BeSEO).
