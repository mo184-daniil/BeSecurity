# 11. Зависимости и сборка (Д1–Д18)

> Нужна всегда. Д11–Д16 — только если есть GitHub Actions. Актуально на 04.12.2026. Оглавление — [INDEX.md](INDEX.md). Инструменты и команды установки — [tools.md](../tools.md).

### Д1 · Нет известных critical и high; Dependabot включён · высоко
- **Должно быть:** в зависимостях нет известных уязвимостей уровня critical и high; включены Dependabot alerts (бывший Д7) — они бесплатны во всех планах GitHub.
- **Как проверить:** `npm audit --omit=dev`; если OSV-Scanner уже стоит — `osv-scanner scan source -r .`; для Python — `pip-audit -r requirements.txt` (если стоит). Dependabot alerts: агент, если `gh` уже стоит и вошёл, — `gh api repos/<владелец>/<репо>/vulnerability-alerts` (ответ 204 — включены, 404 — выключены или нет прав администратора); иначе человек: GitHub → Settings → Code security → Dependabot alerts.
- **Как исправить:** обновить пакет до исправленной версии точечно; `npm audit fix --force` вслепую не запускать — он молча поднимает мажорные версии и ломает сборку. Мажорное обновление — только по согласию человека. Порядок: сначала уязвимости из каталога CISA KEV (их уже используют в атаках; список — `https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json`), потом остальные critical и high.
- **Свой сервер за прокси** (nginx, Cloudflare, балансировщик; на Vercel и Netlify — n/a): от «контрабанды запросов» (request smuggling) защищают версии сервера приложения — gunicorn ≥ 22.0 (CVE-2024-1135, CVE-2024-6827), h11 ≥ 0.16.0 (CVE-2025-43859, на нём работает uvicorn), Node — поддерживаемая LTS (Д10). Агент смотрит версии в lock-файлах и Dockerfile. Активную проверку на контрабанду не делать даже на staging за общим прокси: она портит чужие запросы.
- **Источник:** 20·18, 27·21, Р; ACS: performing-cve-prioritization-with-kev-catalog, exploiting-http-request-smuggling; https://www.cisa.gov/known-exploited-vulnerabilities-catalog

### Д2 · Next.js и React — последний патч своей ветки · критично
- **Должно быть:** стоит последний патч своей ветки, и по ней нет открытых бюллетеней. Правило важнее списка CVE: список устаревает. Что известно на 02.12.2026:
  - **22.10.2026 — две критичные RCE без входа в Next.js:** GHSA-2464-fhr4-w9xw (Image Optimization + SVG; уязвимы 10.0.0–15.5.27 и 16.0.0–16.4.0, исправлено в 15.5.28 и 16.4.1) и GHSA-673q-mjm6-r5xr (`use cache`; 16.0.0–16.4.0, исправлено в 16.4.1). В ноябре 2026 — ещё 7 средних.
  - **React2Shell (CVE-2025-55182, 12.2025):** первые патчи 19.0.1 / 19.1.2 / 19.2.1 не финальные — 11–12.12.2025 вышли ещё три CVE. Нужно не ниже 19.0.3 / 19.1.4 / 19.2.3.
  - **Обход middleware (CVE-2025-29927):** исправлен в 12.3.5, 13.5.9, 14.2.25, 15.2.3; уязвим только self-hosted (`next start`, standalone), на Vercel и Netlify уязвимости нет.
- **Как проверить:** `npm ls next react` и сверка с https://github.com/vercel/next.js/security/advisories и GitHub Advisory Database. `npm audit` ловит то, что уже в базе.
- **Как исправить:** обновить до последнего патча своей ветки (`npm install next@<версия> react@<версия> react-dom@<версия>`), собрать и проверить сайт. Переход на новую мажорную ветку — отдельный пункт плана с согласием человека.
- **Источник:** Р.

### Д3 · (по желанию) Лишние зависимости удалены · низко
- **Должно быть:** нет пакетов, которые нигде не импортируются. Для защиты даёт немного — меньше кода, который может оказаться уязвимым.
- **Как проверить:** агент: какие пакеты из `package.json` нигде не импортируются.
- **Как исправить:** `npm uninstall <пакет>` после проверки, что сборка проходит.
- **Источник:** 27·22.

### Д4 · Пакеты, которые предложил ИИ, существуют · высоко
- **Должно быть:** каждый новый пакет существует, живой и без опечатки в имени (slopsquatting — злоумышленники регистрируют «выдуманные» ИИ имена пакетов). Нет подозрительных `postinstall`. Нет пакетов из базы известных вредоносных.
- **Как проверить:** агент выписывает пакеты, добавленные недавно, и `postinstall`-скрипты; человек открывает каждый на npmjs.com или pypi.org. Агент по каждому новому пакету: `https://registry.npmjs.org/<имя>` (404 — имени нет, оно выдумано) или `npm view <имя> time.created`; пакету меньше месяца или у него единицы скачиваний (`https://api.npmjs.org/downloads/point/last-week/<имя>`) — разобрать с человеком; PyPI — `https://pypi.org/pypi/<имя>/json`. Известные вредоносные OSV-Scanner (Д1) показывает с ID `MAL-…`.
- **Как исправить:** удалить подозрительный пакет, заменить известным аналогом. Вредоносный пакет уже ставился — перевыпустить ключи, которые были на компьютере или в CI во время установки (К3). Разбирать подозрительный пакет — без установки: `npm pack <имя>` скачивает архив, не запуская его скрипты.
- **Источник:** Р; ACS: detecting-typosquatting-packages, detecting-malicious-npm-packages; https://osv.dev

### Д5 · Lock-файл в git · средне
- **Должно быть:** `package-lock.json`, `pnpm-lock.yaml`, `poetry.lock` или аналог закоммичен.
- **Как проверить:** `git ls-files` показывает lock-файл (в PowerShell и bash одинаково).
- **Как исправить:** закоммитить lock-файл, ставить зависимости через `npm ci`.
- **Источник:** Р.

### Д6 · GitHub Actions закреплены по полному SHA · средне
- **Должно быть:** после `@` — 40 символов хеша, а не тег; нет `pull_request_target` с чекаутом чужого кода; секреты не печатаются в лог. Оговорка из бюллетеня Trivy (GHSA-69fq-xp46-6x23): закрепление `trivy-action` на коммит старше 09.04.2025 всё равно тянуло заражённый `setup-trivy` — закреплённое действие может подгружать незакреплённые.
- **Как проверить:**
  - bash: `grep -rn "uses:" .github/workflows`
  - PowerShell: `Select-String -Path .github\workflows\*.yml -Pattern "uses:"`
- **Как исправить:** заменить `@v4` на `@<полный SHA> # v4`; убрать `pull_request_target` или не делать в нём чекаут кода из PR. Чтобы закреплённые SHA не застыли на старых версиях — в `.github/dependabot.yml` добавить `package-ecosystem: "github-actions"`: Dependabot сам предложит новый SHA. Его задержка `cooldown` (без настройки — 3 дня) действует на обычные обновления, а обновления безопасности не задерживает.
- **Источник:** Р; ACS: securing-github-actions-workflows; https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference

### Д7 · — слит в Д1
Dependabot alerts теперь часть Д1.

### Д8 · Свежие версии пакетов ставятся с задержкой · средне
- **Должно быть:** новая версия ставится не сразу после выхода — защита от свежих заражённых пакетов. Внимание к единицам:
  - npm 11.10+: `min-release-age` — **в днях**, по умолчанию выключено (`min-release-age=7` в `.npmrc`).
  - pnpm 10.16+: `minimumReleaseAge` — **в минутах** (7 дней = `10080` в `pnpm-workspace.yaml`). Без единиц легко поставить «7 минут» вместо «7 дней».
- **Как проверить:** агент смотрит `.npmrc` и `pnpm-workspace.yaml`.
- **Как исправить:** добавить настройку с правильными единицами.
- **Источник:** Р.

### Д9 · Чужие скиллы, плагины и MCP прочитаны до установки · высоко
- **Должно быть:** каждый установленный скилл, плагин, MCP-сервер прочитан. В исследовании Snyk (02.2026) у 13,4% из 3 984 скиллов нашлась критическая проблема, 76 оказались вредоносными. MCP-серверы запускаются с закреплённой версией (`npx -y <пакет>@1.2.3`, `uvx <пакет>==1.2.3`): без версии каждый запуск берёт то, что опубликовали сегодня.
- **Как проверить:** агент: что лежит в `.claude/`, `.agents/`, `.mcp.json`; человек читает `SKILL.md` и скрипты до установки. Сканер чужих скиллов — NVIDIA/SkillSpector ([bundles.md](../bundles.md)). Агент: в `.mcp.json`, `.cursor/mcp.json`, `.vscode/mcp.json` в `args` после `-y` нет имени пакета без `@<версия>`.
- **Как исправить:** удалить лишнее, ставить только нужное и прочитанное; дописать версии MCP-серверам.
- **Источник:** Р, Df_4ZSjhgI8; ACS: auditing-mcp-servers-for-tool-poisoning.

### Д10 · Среда выполнения ещё получает исправления · средне
- **Должно быть:** версии Node, Python и базового образа не сняты с поддержки. На 04.12.2026 уже без исправлений безопасности Node 18 и 20, Python 3.9 и 3.10; Node 22 поддерживается до 30.04.2027 — пора планировать Node 24.
- **Как проверить:** агент — `FROM` в Dockerfile, `.nvmrc`, `.node-version`, `engines.node` в `package.json`, `.python-version`, `runtime.txt`; человек — версия Node в настройках Vercel или Netlify; на своём сервере `node -v`, `python3 -V`. Даты — `https://endoflife.date/api/v1/products/<продукт>` (`nodejs`, `python`).
- **Как исправить:** перейти на поддерживаемую LTS сначала на staging, потом в бою. Мажорное обновление — по отдельному «да».
- **Источник:** ACS: implementing-patch-management-workflow; https://endoflife.date/nodejs, https://endoflife.date/python

### Д11 · У GITHUB_TOKEN права только на чтение · высоко
- **Должно быть:** в каждом workflow наверху `permissions:` (`contents: read` или `{}`), право на запись — только у той job, которой оно нужно. В настройках репозитория «Workflow permissions: Read», выключено «Allow GitHub Actions to create and approve pull requests». У `actions/checkout` стоит `persist-credentials: false`, если дальше нет `git push`: иначе токен остаётся в `.git/config` и может уехать вместе с артефактом.
- **Как проверить:** агент — workflow без `permissions:` на верхнем уровне или с `write-all`. Если `gh` стоит и вошёл — `gh api repos/<владелец>/<репо>/actions/permissions/workflow` → `"default_workflow_permissions": "read"`, `"can_approve_pull_request_reviews": false`.
- **Как исправить:** добавить `permissions:`; job, которая делает релиз или пуш, получает `contents: write` точечно. Прогнать workflow и убедиться, что он проходит.
- **Источник:** ACS: securing-github-actions-workflows; https://docs.github.com/en/rest/actions/permissions

### Д12 · Текст из PR и issue не подставляется в команды workflow · высоко
- **Должно быть:** в `run:` нет `${{ github.event.pull_request.title }}`, `….body`, `github.head_ref`, `github.event.issue.title` и `body`, `github.event.comment.body`, `github.event.review.body`, `github.event.head_commit.message`. Этот текст пишет кто угодно: название PR вида `"; curl … | sh #` выполнится внутри workflow вместе с его секретами.
- **Как проверить:** агент — `${{ github.event.` и `github.head_ref` внутри блоков `run:` в `.github/workflows`. Если уже стоят — `actionlint` и `zizmor .` (без токена GitHub работает офлайн).
- **Как исправить:** передать значение через `env:` (`TITLE: ${{ github.event.pull_request.title }}`), а в скрипте писать `"$TITLE"` в кавычках.
- **Источник:** ACS: securing-github-actions-workflows, detecting-supply-chain-attacks-in-ci-cd; https://docs.zizmor.sh/usage/

### Д13 · Свой раннер (self-hosted) не обслуживает публичный репозиторий · критично
- **Должно быть:** `runs-on: self-hosted` — только в приватном репозитории. В публичном любой PR из форка запускает свой код на твоей машине. Раннер на боевом VPS опасен и в приватном: workflow видит боевые ключи и сам сервер.
- **Как проверить:** агент — `runs-on:` с `self-hosted` в `.github/workflows` и видимость репозитория; если `gh` стоит — `gh api repos/<владелец>/<репо>/actions/runners`.
- **Как исправить:** перейти на раннеры GitHub (`runs-on: ubuntu-latest`); раннер удалить с сервера и перевыпустить секреты, которые он видел (К3).
- **Источник:** своя добавка по мотивам ACS: securing-github-actions-workflows; https://docs.github.com/en/actions/reference/security/secure-use

### Д14 · Боевые секреты CI — за environment, к облаку — без вечных ключей · средне · если CI деплоит
- **Должно быть:** секреты деплоя лежат в `environment: production`, доступном только ветке main. К AWS, Google Cloud и похожим облакам CI ходит по OIDC (`permissions: id-token: write` и роль в облаке), а не долгоживущим ключом в Secrets.
- **Как проверить:** человек — Settings → Environments; агент — `aws-access-key-id`, `AWS_SECRET_ACCESS_KEY` и другие ключи облаков в `.github/workflows`.
- **Как исправить:** перенести секреты в environment и ограничить ветки. На GitHub Free environments есть только в публичных репозиториях, в приватных — с GitHub Pro (у пользователя) или Team (у организации); обязательный ревьюер на Free, Pro и Team — только в публичных. Без environment — хотя бы отдельные секреты для деплоя и workflow деплоя только на `push` в main.
- **Источник:** ACS: securing-github-actions-workflows; https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments

### Д15 · Деплой по SSH из CI узнаёт сервер по ключу хоста · высоко · если CI деплоит по SSH
- **Должно быть:** отпечаток сервера закреплён (строка `known_hosts` в секрете), а не отключён через `StrictHostKeyChecking=no`: иначе подменённый по дороге сервер получит всё, что деплой туда отправляет (код, `.env`). Ключ деплоя на сервере урезан (С13), пользователь деплоя не в группе docker (С14).
- **Как проверить:** агент — `StrictHostKeyChecking=no` или `StrictHostKeyChecking no` в `.github/`; у `appleboy/ssh-action` задан `fingerprint`.
- **Как исправить:** один раз `ssh-keyscan -t ed25519 <сервер>` и сверить отпечаток с `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` в веб-консоли хостинга; строку положить в секрет и перед подключением записывать в `~/.ssh/known_hosts`.
- **Источник:** ACS: securing-github-actions-workflows; https://man.openbsd.org/ssh_config#StrictHostKeyChecking, https://github.com/appleboy/ssh-action

### Д16 · Ветку main нельзя переписать · низко
- **Должно быть:** правило на main (ruleset или защита ветки) запрещает force-push и удаление: украденный токен не перепишет историю незаметно.
- **Как проверить:** если `gh` стоит — `gh api repos/<владелец>/<репо>/rulesets` и `gh api repos/<владелец>/<репо>/branches/main/protection` (404 — защиты нет); иначе Settings → Rules или Branches.
- **Как исправить:** включить для main «Restrict deletions» и «Block force pushes». В приватных репозиториях на GitHub Free защита веток недоступна (это функция Pro) — тогда n/a.
- **Источник:** ACS: securing-github-actions-workflows; https://docs.github.com/en/get-started/learning-about-github/githubs-plans

### Д17 · Пакеты не запускают свой код при установке · высоко
- **Должно быть:** скрипты установки зависимостей (`preinstall`, `postinstall`) выключены по умолчанию и разрешены только известным пакетам — так распространялись черви вроде Shai-Hulud. pnpm и Bun работают так сами; npm — только с `ignore-scripts=true` в `.npmrc`.
- **Как проверить:** агент — `.npmrc`; пакеты со скриптами установки — в `package-lock.json` по полю `"hasInstallScript": true`.
- **Как исправить:** npm — `ignore-scripts=true`, затем проверить сборку: пакеты с нативной частью (esbuild, sharp, bcrypt, prisma) пересобрать явно `npm rebuild <пакет> --ignore-scripts=false`; свой `prepare` (husky) тоже перестанет запускаться сам. pnpm — разрешённые пакеты через `pnpm approve-builds` (список `allowBuilds` в `pnpm-workspace.yaml`); Bun — `trustedDependencies` в `package.json` (заменяет встроенный список). Сборку и запуск проверить сразу.
- **Источник:** ACS: detecting-malicious-npm-packages, detecting-typosquatting-packages; https://pnpm.io/supply-chain-security, https://bun.sh/docs/install/lifecycle, https://docs.npmjs.com/cli/v11/commands/npm-rebuild

### Д18 · Внутренние пакеты нельзя подменить из npm · средне · если монорепо или свои пакеты
- **Должно быть:** свои пакеты (`@myapp/db`, `utils`) берутся только локально — `workspace:*` в pnpm, Yarn, Bun — или их scope на npm зарегистрирован за тобой. Иначе сборка, не найдя пакет рядом (Dockerfile скопировал одну папку и сделал `npm install`), возьмёт из npm чужой пакет с тем же именем.
- **Как проверить:** агент — внутренние имена из `package.json` и `workspaces`; для каждого `https://registry.npmjs.org/<имя>`: 404 — имя свободно, занять его может кто угодно; `.npmrc` с `@scope:registry=` для своего реестра.
- **Как исправить:** `workspace:*`; в Dockerfile копировать все нужные пакеты; занять scope на npmjs.com (организацию создаёт человек).
- **Источник:** ACS: detecting-dependency-confusion.
