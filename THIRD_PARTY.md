# Чужие части и их лицензии

> Скиллы и агенты BeSecurity написаны заново по-русски под наш конвейер и чек-лист. Из открытых связок взяты идеи и отдельные правила — только из репозиториев под MIT и Apache-2.0. Текст из репозиториев под AGPL, CC-BY-SA и без лицензии не копировался: на них только ссылки. В начале каждого файла агента есть комментарий — откуда что взято.
> Лицензии сверены 02.12.2026 по файлу LICENSE в корне каждого репозитория. Скрипты `scripts/` и чек-лист — собственная работа, под [LICENSE](LICENSE) этого репозитория.

## Что откуда взято (MIT)

| Источник | Файлы | Правообладатель | Куда | Что взято |
|---|---|---|---|---|
| [msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) | `security/security-ai-generated-code-auditor.md` | (c) 2025 AgentLand Contributors | `skills/besecurity-audit`, `agents/security-auditor.md` | Публичные и секретные ключи; Supabase `user_metadata` против `app_metadata`; «сначала перевыпусти ключ»; важность prompt injection по месту; без «процента защищённости»; повтор по отпечатку |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | `skills/security-audit/SKILL.md` | (c) 2025-2026 Cloudflare, Inc. | `skills/besecurity-audit` | Находка = граница доверия + последствие; попытка опровергнуть; один прогон — не полный аудит |
| [affaan-m/ECC](https://github.com/affaan-m/ECC) | `agents/security-reviewer.md` | (c) 2026 Affaan Mustafa | `skills/besecurity-audit` | Частые ложные срабатывания |
| [0xSteph/pentest-ai-agents](https://github.com/0xSteph/pentest-ai-agents) | `agents/_scope-guard.md` | (c) 2026 0xSteph | `skills/besecurity-attack`, `agents/security-pentester.md` | Объяснение до запуска; сначала тихое; лимит частоты; доказательства в файлах; метки громкости; жёсткие отказы |
| [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) | `commands/scope.md`, `commands/validate.md`, `skills/hunt-idor`, `skills/hunt-nextjs`, `skills/triage-validation` | (c) 2026 Sachin Sharma | `skills/besecurity-attack` | Область «запрещено всё, что не разрешено»; доказывать вред; ловушка порядка проверок; проверки Next.js |
| [kulchankas/paranoid](https://github.com/kulchankas/paranoid) | `README.md` | (c) 2026 kulchankas | `skills/besecurity-attack`, `skills/besecurity-recheck` | Цикл «нашёл → доказал → исправили → проверил снова» |
| [GoldenWing-360/claude-security-skills](https://github.com/GoldenWing-360/claude-security-skills) | `vps-hardening/SKILL.md` | (c) 2026 GoldenWing-360 | `skills/besecurity-server`, `agents/server-hardening.md` | Снимок до изменений; `sshd -t`; второе окно; Docker обходит ufw; без NOPASSWD ALL; аудит `ss -tlnp` |

## Идеи из репозитория под Apache-2.0

Текст и скрипты не копировались: пункты чек-листа и шаги `check_site.py` написаны заново, своими словами и под наш формат. У пункта, где идея пришла отсюда, в источниках стоит `ACS: <имя навыка>`.

| Источник | Лицензия | Правообладатель | Куда | Что взято |
|---|---|---|---|---|
| [mukul975/Anthropic-Cybersecurity-Skills](https://github.com/mukul975/Anthropic-Cybersecurity-Skills) (проект сообщества, с Anthropic не связан) | [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | авторы репозитория (строки copyright и файла NOTICE в репозитории нет) | `knowledge/checklist/` (группы 01–21), `knowledge/incident.md`, `knowledge/server.md`, `scripts/check_site.py` | Темы проверок из 818 навыков: вход и сессии, API и GraphQL, оплата и злоупотребления, сервер и Docker, домен и почта, ловушки, мониторинг и план на инцидент, ИИ-функции, мобильные приложения. Сверено 04.12.2026 |

## Только ссылки, без заимствования текста

| Источник | Лицензия | Где упомянут |
|---|---|---|
| Рилс DeMh8MwM2c_ ([SOURCES.md](SOURCES.md)) | нет лицензии | `skills/besecurity-server`, `knowledge/server.md`: идея порядка пересказана, текст не копировался |
| [KeygraphHQ/shannon](https://github.com/KeygraphHQ/shannon) | AGPL-3.0 | `skills/besecurity-attack`, `knowledge/tools.md`: только команда запуска |
| [usestrix/strix](https://github.com/usestrix/strix) | Apache-2.0 | то же |
| [zaproxy/zaproxy](https://github.com/zaproxy/zaproxy) | Apache-2.0 | то же |
| [trailofbits/skills](https://github.com/trailofbits/skills) | CC-BY-SA-4.0 | `knowledge/tools.md`, `knowledge/bundles.md`: только ссылка |

## Текст лицензии MIT

Одинаков для всех источников из первой таблицы, отличается только строка правообладателя:

```
Copyright (c) 2025 AgentLand Contributors
Copyright (c) 2025-2026 Cloudflare, Inc.
Copyright (c) 2026 Affaan Mustafa
Copyright (c) 2026 0xSteph
Copyright (c) 2026 Sachin Sharma
Copyright (c) 2026 kulchankas
Copyright (c) 2026 GoldenWing-360
```

```
MIT License

Copyright (c) <год> <правообладатель — см. список выше>

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
