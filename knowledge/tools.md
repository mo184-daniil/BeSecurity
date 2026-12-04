# Инструменты: что брать, чем запускать, чего не брать

> Ступени: 0 — наши скрипты, 1 — ИИ-аудиторы, 2 — сканеры, 3 — ИИ-пентестеры (только staging), 4 — сервер. В конце — «Чего не брать».
> Звёзды, лицензии и даты релизов — из GitHub API на 02.12.2026. **Что** проверять — [checklist/INDEX.md](checklist/INDEX.md); в колонке «Пункты» — какие пункты закрывает инструмент.
> Правило для агента: всё, чего нет на компьютере, он **не ставит сам** — показывает точную команду и официальный источник и ждёт «да». Команды ниже одинаково работают в PowerShell и bash, если не сказано иное.

**«Сложн.»:** 1 — открыть сайт; 2 — встроено в сервис или Claude Code; 3 — скачать exe/zip или поставить плагин одной командой; 4 — нужен Docker, Java или Python; 5 — Docker, WSL2, ключ ИИ и staging.

## Ступень 0. Наши скрипты

`<набор>` — папка, куда ты положил BeSecurity (при установке плагином агент знает путь сам).

| Инструмент | Что делает | Нужно | Сложн. | Пункты | Запуск | Вердикт |
|---|---|---|---|---|---|---|
| [check_secrets.mjs](../scripts/check_secrets.mjs) | Ищет ключи — около 30 шаблонов по префиксу (OpenAI и совместимые, Anthropic, Hugging Face, Google OAuth `GOCSPX-`, Supabase старые и `sb_secret_`, Stripe, GitHub, GitLab, npm, PyPI, ЮKassa, CloudPayments, токен Telegram-бота и др.) плюс длинное случайное значение у переменных `*SECRET*`, `*TOKEN*`, `*API_KEY*` — и опасные файлы: в рабочих файлах, в коммите и во всей истории git (все ветки, теги и stash). Без git обходит файлы сам. Вывод маскирует (тип и первые 4 символа). Ставится хуком pre-commit, не затирая свой | Node 18+ (git — по желанию) | 2 | К1, К2, К6, ТГ6 | `node <набор>/scripts/check_secrets.mjs --history` (`--staged` — только коммит, `--help` — справка) | **Всегда первым**, потом в хуке и раз в месяц |
| [items.py](../scripts/items.py) | Выводит пункты чек-листа без лишнего, чтобы агент не читал файлы групп целиком: `audit 01 03` — пункты «агент» нужных групп: заголовок и «Как проверить» (треть объёма файлов), `ids 04 14` — только ID групп по колонке «Чем», `fix П1 Б1` — только «Как исправить», `show П1` — пункт без источников | Python 3.10+ | 1 | все | `python <набор>/scripts/items.py audit 01 02 03` | **Этапы 1, 3, 4** — вместо чтения файлов групп; код выхода 2 — нет такой группы или ID |
| [check_site.py](../scripts/check_site.py) | Пассивная проверка живого сайта: до ~60 запросов к сайту и обычно 10–20 (не больше ~35) к DNS через HTTPS и RDAP на домен, таймаут 8 с на запрос (к DNS и RDAP — до 6 с) и 150 с на домен, прогресс по 18 шагам. Агенту — один домен на команду, с таймаутом 600000 мс или в фоне: терминал Claude Code по умолчанию обрывает команду через 120 с. Домен перенаправляет на другой или закрыт паролем (401) — пишет это одной строкой, а не ложные ✗. Свой сайт на компьютере — `http://localhost:<порт>` (до выкладки; сертификат, `Host`, DNS и срок домена там не проверяются). Код выхода: 0 — ✗ нет, 1 — есть ✗, 3 — проверка прервана. Срок сертификата (TLS 1.0/1.1 не проверяет — SSL Labs), редирект http→https и HSTS, nosniff, защита от фрейма (с `--miniapp` — правила Telegram Mini App), Referrer-Policy, CSP, флаги кук главной, CORS с чужим `Origin`, `/.env*`, `/.git`, `/.gitmodules`, адрес с точкой, бэкапы, `/docs`, `/openapi.json`, `/swagger`, `/api-docs`, отладка в бою (страница ошибки Django и др., `/console`, `/_ignition/health-check`, `/actuator/env`), схема GraphQL, `.js.map`, секретные ключи в JS главной, чужие скрипты (домен можно купить, polyfill.io, нет SRI на общих CDN), кука из кэша CDN и обман кэша, сайт на чужое имя в `Host` и голый IP, `security.txt` с `Contact:` и `Expires:`, переход www; через DNS по HTTPS (Cloudflare, `--doh`) и RDAP (rdap.org, `--rdap`) — SPF, DMARC, CAA, срок домена и запрет переноса, висячие CNAME у www и поддоменов с главной. Сбой DoH или RDAP — «?», проверку сайта не прерывает; `--no-dns` — без них | Python 3.10+ | 2 | З1–З4, З6–З10, А1–А6, А8–А10, К4, В5, В15, ДП1, ДП2, ДП5, ДП6, ТГ7 | `python <набор>/scripts/check_site.py <домен> --short` (в Windows без `python` — `py`) | **После каждой выкладки**, только свои домены |

## Ступень 1. ИИ-аудиторы

Читают код, сами ничего не атакуют. Платишь только за модель.

| Инструмент | Что делает | Лицензия · ★ | Установка → запуск | Сложн. | Вердикт |
|---|---|---|---|---|---|
| BeSecurity: скилл `besecurity-audit`, агент `security-auditor` | Весь чек-лист по группам, отчёт по ID пунктов, правок нет | MIT | см. [README](../README.md) | 2 | **Первым** |
| `/security-review` | Ревью **только изменений ветки** относительно `origin` (`git diff --merge-base origin/HEAD`). Без удалённого `origin` не работает. Сама пропускает DoS, лимиты и устаревшие библиотеки | входит в Claude Code | `/security-review` | 2 | Перед каждым PR, дополнение к полному аудиту |
| [Cloudflare security-audit](https://github.com/cloudflare/security-audit-skill) | Навык из рилса DfCSD2ODGu9. Шесть фаз: разведка; поиск по каждому входу; «адвокат дьявола» пытается опровергнуть каждую находку; отчёт `confirmed` / `needs_validation` / `rejected`; независимая перепроверка; итог. Для проверок нужен Node; без песочницы код не запускает | MIT · 81 520 (релизов нет, последний коммит 14.09.2026) | `npx skills add https://github.com/cloudflare/security-audit-skill --skill security-audit` | 3 | **Второе мнение** после этапа 1. Гоняй дважды: по данным Cloudflare, один прогон нашёл примерно половину того, что нашли все повторные прогоны вместе (не половину всех дыр) |
| [supabase/agent-skills](https://github.com/supabase/agent-skills) | С этим скиллом агент пишет правильные политики RLS и права | MIT · 3 179 | `npx skills add supabase/agent-skills --skill supabase-postgres-best-practices` | 2 | **Если у тебя Supabase** — для этапа 4 |
| [Trail of Bits skills](https://github.com/trailofbits/skills) | Плагины фирмы аудита: `insecure-defaults`, `supply-chain-risk-auditor`, `static-analysis` (Semgrep, CodeQL) и др. | CC-BY-SA-4.0 · 8 605 | `/plugin marketplace add trailofbits/skills`, затем нужные плагины | 3 | Для продвинутых, только нужные плагины |
| [wshobson/agents](https://github.com/wshobson/agents), [VoltAgent subagents](https://github.com/VoltAgent/awesome-claude-code-subagents) | Общие сабагенты `security-auditor`, `penetration-tester` и др. | MIT · 43 146 / 26 888 | по README | 3 | Не обязательно: общие промпты, в шаблонах выдуманные цифры ([bundles.md](bundles.md)) |
| gstack `/cso` | Аудит OWASP и STRIDE | MIT | — | 2 | **Удалён из gstack 25.11.2026** (v1.104.0.0): в их тесте простой промпт нашёл не меньше (на Opus разница в пределах погрешности, на другой модели 13 из 52 против 7 из 52). Ради него ничего не ставь |

## Ступень 2. Сканеры

### Секреты (К1, К2, К7)

| Инструмент | Что делает | Лицензия · ★ | Последний релиз | Установка → запуск | Вердикт |
|---|---|---|---|---|---|
| [Betterleaks](https://github.com/betterleaks/betterleaks) | От авторов Gitleaks. Заявлено примерно в 30 раз быстрее, умеет проверить, живой ли ключ | MIT · 3 185 | v1.10.1 (12.11.2026); v2 в кандидатах | zip из Releases → `betterleaks git .` | **Основной** для глубокой проверки истории. Внимание: у Betterleaks `-v` = `--validate` — ключ уходит провайдеру на проверку (у Gitleaks `-v` — просто подробный вывод). Проверку живости — только на своих ключах |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Ключи в файлах и во всей истории git, шаблонов больше, чем у нашего скрипта. Есть zip для Windows | MIT · 31 498 | v8.30.1 (21.03.2026) | zip из Releases → `gitleaks git -v .` | Если привычнее. Проект объявлен завершённым: дальше только исправления безопасности |
| [TruffleHog](https://github.com/trufflesecurity/trufflehog) | Ключи плюс проверка, живой ли ключ (отправляет его провайдеру) | AGPL-3.0 · 29 847 | v3.100.1 (23.11.2026) | архив из Releases → `trufflehog git file://. --results=verified,unknown` | Второй проход, если первый что-то нашёл |
| [GitHub Secret scanning + Push protection](https://docs.github.com/en/code-security/concepts/secret-security/about-secret-scanning) | Находит ключи в репозитории и блокирует push с ключом | — | — | Settings → Code security | **Включить в публичных репозиториях** (бесплатно). Для приватного репозитория личного аккаунта (Free/Pro) недоступно вовсе, купить нельзя; для организаций — GitHub Secret Protection на Team/Enterprise. Тогда опора — наш хук (К6) |

### Зависимости (Д1, Д2, Д8)

| Инструмент | Что делает | Лицензия · ★ | Последний релиз | Запуск | Вердикт |
|---|---|---|---|---|---|
| `npm audit` | Известные уязвимости в пакетах. Встроен в npm | — | вместе с npm | `npm audit --omit=dev` | **Всегда**. `npm audit fix --force` вслепую не запускай |
| [OSV-Scanner](https://github.com/google/osv-scanner) (Google) | Уязвимости по lock-файлам (npm, pnpm, pip, Go и др.) из базы osv.dev. Есть .exe | Apache-2.0 · 11 687 | v2.7.1 (09.11.2026) | `osv-scanner scan source -r .` | **Всегда**, если стоит. Команду `fix` на чужих проектах не запускай: она может выполнить скрипты пакетов |
| [pip-audit](https://github.com/pypa/pip-audit) (PyPA) | То же для Python | Apache-2.0 · 1 420 | v2.10.1 (10.06.2026) | `pip install pip-audit` → `pip-audit -r requirements.txt --no-deps --disable-pip` | Если бэкенд на Python. Так он ничего не скачивает, но требует, чтобы все строки были закреплены (`пакет==версия`); незакреплённые — отдельно ([besecurity-scan](../skills/besecurity-scan/SKILL.md), «Зависимости»). `pip-audit -r requirements.txt` без флагов скачивает все пакеты во временное окружение |
| GitHub Dependabot alerts | Уязвимые зависимости, письмо при новой находке | — | — | Settings → Code security → Dependabot alerts | **Включить**. Бесплатно во всех планах GitHub |
| [Trivy](https://github.com/aquasecurity/trivy) | Зависимости, секреты, Docker-образы, конфиги инфраструктуры | Apache-2.0 · 39 967 | v0.77.0 (01.12.2026) | официальный релиз → `trivy fs .` | По желанию, если есть Docker. **Осторожно**, см. «Чего не брать» |

Защита от свежих заражённых пакетов — задержка на новые версии (Д8). Единицы разные: npm 11.10+ `min-release-age` — **в днях** (`min-release-age=7` в `.npmrc`, по умолчанию выключено); pnpm 10.16+ `minimumReleaseAge` — **в минутах** (7 дней = `10080`).

### Код

| Инструмент | Что делает | Лицензия · ★ | Установка → запуск | Вердикт |
|---|---|---|---|---|
| [Semgrep CE](https://github.com/semgrep/semgrep) | Ищет шаблоны уязвимостей в коде, 30+ языков. На Windows ставится через pip, поддержка в бете | LGPL-2.1 · 18 143 | `pip install semgrep` → `semgrep scan --config auto` | Дополнение к ИИ-аудиту: находит то, что ИИ пропускает по невнимательности, и наоборот |

### Живой сайт (А1–А11, З1–З10, В5, В15, ДП1–ДП6, Т4)

| Инструмент | Что делает | Лицензия · ★ | Последний релиз | Запуск | Вердикт |
|---|---|---|---|---|---|
| [MDN HTTP Observatory](https://developer.mozilla.org/en-US/observatory) | Заголовки, CSP, HSTS, cookies; оценка от A+ до F | MPL-2.0 · 150 | — | сайт → ввести домен | **После выкладки**, цель — A |
| [securityheaders.com](https://securityheaders.com/) | Только заголовки | — | — | сайт | По желанию, дублирует Observatory |
| [SSL Labs](https://www.ssllabs.com/ssltest/) | Настройки HTTPS | — | — | сайт | По желанию, если HTTPS настраивал сам (свой VPS) |
| [ZAP](https://github.com/zaproxy/zaproxy), режим **Baseline** | Минуту обходит сайт и анализирует ответы. Атак не делает | Apache-2.0 · 16 350 | v2.17.1 (29.11.2026) | `docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t https://твой-домен` | **Раз в месяц** для своего домена — запускает человек сам, если правила хостинга не против ([law.md](law.md)); команда без `--pull never` скачает образ. Агент запускает ZAP только на этапе 2, по staging, с `--pull never`. Нужен Docker или Java 17+ |
| ZAP, режим **Full scan** | Активные атаки | то же | — | `zap-full-scan.py` в том же образе | Только staging и только по этапу 2 |
| [Nuclei](https://github.com/projectdiscovery/nuclei) | Тысячи шаблонов: открытые файлы, панели, известные CVE | MIT · 33 511 | v3.11.1 (08.08.2026) | `nuclei -u https://твой-домен -rl 2 -etags intrusive,dos,fuzz` | По желанию, только свой домен, с низким лимитом запросов |

### База и платформа

| Инструмент | Что делает | Где / запуск | Пункты | Вердикт |
|---|---|---|---|---|
| [Supabase Security Advisor](https://supabase.com/docs/guides/database/database-advisors) | RLS, политики, открытые чувствительные колонки, публичные хранилища | Dashboard → Advisors → Security; CLI: `supabase db advisors --remote --type security` (без `--remote` CLI проверяет **локальную** базу и скажет «ошибок нет») | Б1, Б3, Б4, Б7 | **Обязательно**, если у тебя Supabase |
| [Firebase Rules + Rules Playground](https://firebase.google.com/docs/rules/insecure-rules) | Небезопасные правила Firestore, Realtime Database, Storage | Console → Rules | Б5 | **Обязательно**, если у тебя Firebase |
| [Vercel: Deployment Protection, Sensitive env](https://vercel.com/docs/production-checklist) | Закрывает preview-копии, прячет секреты, даёт WAF и лимиты | Project → Settings (часть функций платная) | А7, К8 | Включить то, что есть на твоём тарифе |
| Проверки Lovable, Replit | Проверка при публикации на своей платформе | в платформе | — | Полезно, но не полный аудит. См. «Чего не брать» |

## Ступень 3. ИИ-пентестеры: только staging

Они **атакуют по-настоящему**: создают пользователей, меняют и удаляют данные, шлют запросы наружу. Только свой код, staging с одноразовыми данными, файл разрешения и правила хостинга ([law.md](law.md)) — этап 2, скилл `besecurity-attack`. Ставит и запускает их **человек**; агент только готовит команду. Кибер-фильтры Anthropic и OpenAI могут прервать проверку — обходить их не надо. Пункты: Т3, Т5.

| Инструмент | Что делает | Лицензия · ★ | Последний релиз | Сложн. | Установка → запуск | Вердикт |
|---|---|---|---|---|---|---|
| [Shannon](https://github.com/KeygraphHQ/shannon) | Читает исходники и подтверждает дыры рабочими атаками: инъекции, XSS, SSRF, вход, права. В отчёт попадает только подтверждённое. Есть GitHub Action | AGPL-3.0 · 52 587 | v3.7.0 (02.12.2026) | 5 | Нужны Docker, Node 22+ и **WSL2** (Windows напрямую не поддерживается), свой ключ ИИ или подписка Claude Pro/Max, ChatGPT. `npx @keygraph/shannon@<версия> setup`, затем `npx @keygraph/shannon@<версия> start -u https://staging... -r ./` — версию закрепи (номер — из Releases), чтобы `npx` не подтянул новую молча | **Лучший выбор для staging.** Бенчмарк самого Keygraph (не независимый): DeepSeek v4 Flash за $6,10 дал 18 находок, все верные; но из 7 реально исправленных дыр приложения нашёл 3 (Opus 5 за $115 — 6). Прогон в их тестах — от 2 ч 24 мин до 5 ч 26 мин. Есть платный Pro |
| [Strix](https://github.com/usestrix/strix) | Несколько агентов-пентестеров: IDOR, бизнес-логика, платежи, лимиты, JWT. Цель — папка, репозиторий или адрес | Apache-2.0 · 78 698 | v1.8.0 (30.11.2026) | 5 | Нужны Docker и ключ ИИ. `pipx install strix-agent` → `strix --target https://staging...`. Основной способ в README — скрипт `curl -sSL https://strix.ai/install \| bash`: скачай и прочитай до запуска | Второй вариант. В бенчмарке Escape (30.04.2026, одно приложение, у всех DeepSeek v3.2; Escape сам продаёт сканер) нашёл 1 дыру из 20, Shannon — 6, PentAGI — 9. Результат сильно зависит от модели |
| [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) | Скиллы bug bounty для Claude Code, связка с Burp Suite через MCP | MIT · 32 736 | v2.1 (05.06.2026) | 4 | по README | **Не для старта**: рассчитан на внешний red team (корпоративные VPN, Microsoft 365) |
| [PentAGI](https://github.com/vxcontrol/pentagi) | Автономная команда агентов с nmap, Metasploit, sqlmap в Docker-песочнице, нужен PostgreSQL | MIT · 35 526 | v2.2.0 (05.10.2026) | 5 | по README | **Не для старта**: тяжёлый, рассчитан на пентестеров |

## Ступень 4. Сервер (С1–С17, Н1–Н6)

Пошагово, в безопасном порядке — [server.md](server.md), процедура — скилл `besecurity-server`.

| Инструмент | Что делает | Лицензия · ★ | Последний релиз | Установка (Debian/Ubuntu) | Вердикт |
|---|---|---|---|---|---|
| [Fail2Ban](https://github.com/fail2ban/fail2ban) | После N неверных попыток банит IP | GPL-2.0+ · 19 161 | 1.1.1 (15.08.2026) | `sudo apt install fail2ban` | **Любой VPS**. Твой IP в `ignoreip`; на Debian 12 `backend = systemd` (на Debian 13 уже по умолчанию) |
| [CrowdSec](https://github.com/crowdsecurity/crowdsec) | Банит атакующие IP заранее по данным с других серверов. Блокирует баунсер фаервола | MIT · 15 894 | v1.8.2 (26.10.2026) | скачать и прочитать скрипт install.crowdsec.net, потом `sudo apt install crowdsec crowdsec-firewall-bouncer-iptables` ([server.md](server.md), раздел 4) | **Любой VPS**. Твой IP в allowlist |
| [Lynis](https://github.com/CISOfy/lynis) | Аудит укрепления сервера: предупреждения, советы, hardening index | GPL-3.0 · 16 864 | 3.1.7 (25.06.2026) | `sudo apt install lynis` → `sudo lynis audit system` | Раз в месяц |
| unattended-upgrades | Сам ставит обновления безопасности | входит в Debian/Ubuntu | — | `sudo apt install unattended-upgrades && sudo dpkg-reconfigure -plow unattended-upgrades` | **Любой VPS** |
| [Endlessh](https://github.com/skeeto/endlessh) | Ловушка на 22-м порту, настоящий SSH на другом | Unlicense · 8 605 | тег 1.1 (31.01.2020), последний коммит 30.04.2021 | `sudo apt install endlessh` | По желанию, вне чек-листа. Риск занять порт SSH |
| [endlessh-go](https://github.com/shizunge/endlessh-go) | Живой форк Endlessh: Docker-образ, метрики Prometheus | GPL-3.0 · 1 472 | 2026.0730.0 | Docker по README | Если ловушка всё же нужна |

И главное правило без всяких утилит: **службы приложения не работают от root** (С2).

## Чего не брать и почему

| Инструмент | Почему нет |
|---|---|
| [CAI](https://github.com/aliasrobotics/cai) (Alias Robotics) | Архивирован 22.08.2026: ни исправлений, ни патчей. Наследник коммерческий |
| [PentestGPT](https://github.com/GreyDGL/PentestGPT) | Сделан под учебные CTF-машины (режим по умолчанию). Режим pentest для веб-целей теперь есть, но для проверки своего SaaS лучше ступени 1–3 |
| [HexStrike AI](https://github.com/0x4m4/hexstrike-ai) | MCP-сервер, через который ИИ управляет набором атакующих утилит. Двойного назначения: в 2025 его обсуждали на форумах злоумышленников (Check Point, 09.2025) |
| [claude-code-security-review](https://github.com/anthropics/claude-code-security-review) (GitHub Action) | Последний коммит 11.02.2026, модель по умолчанию устарела, не защищён от prompt injection, вызовы API платные. Для соло-проекта хватит `/security-review` и этапа 1 |
| Claude-BugHunter, PentAGI на старте | Рассчитаны на профессиональных пентестеров. Сначала ступени 0–2 |
| gstack `/cso` | Удалён из gstack 25.11.2026. Этап 1 и навык Cloudflare закрывают то же |
| **Trivy: не «не брать», а брать осторожно** | В марте 2026 его взломали (GHSA-69fq-xp46-6x23): 19.03 вредоносный релиз v0.69.4, переписаны 76 из 77 тегов `trivy-action` и все теги `setup-trivy`; 22.03 — заражённые образы 0.69.5 и 0.69.6 на Docker Hub. Ставь только официальный релиз, проверяй версию, GitHub Actions закрепляй по полному SHA (Д6). То же было с tj-actions/changed-files в 2025 |
| `npm audit fix --force` | Молча обновляет мажорные версии и ломает сборку |
| Проверка платформы (Lovable, Replit) вместо аудита | Проверяет, есть ли у таблицы политика, но не правильна ли она. По разбору CVE-2025-48757, встроенная проверка Lovable из-за этого пропускала открытые базы |
| Чужие скиллы и MCP без чтения | В исследовании Snyk (02.2026) у 13,4% из 3 984 скиллов нашлась критическая проблема, 76 — вредоносные (Д9) |
