# 2. Ключи и секреты (К1–К16)

> Нужна всегда. Главное правило группы: **нашёлся ключ — сначала перевыпусти его у провайдера**, потом разбирайся с кодом и историей git. Актуально на 04.12.2026. Оглавление — [INDEX.md](INDEX.md).

### К1 · В файлах репозитория нет ключей · критично
- **Должно быть:** ни одного секретного ключа в файлах проекта, которые попадут или уже попали в git. Git ещё нет — скрипт обходит файлы сам (без `node_modules`, `.git`, `.besecurity`, `.berkn`, `.beseo`) и пишет «истории git нет — проверены только файлы».
- **Как проверить:** `node <набор>/scripts/check_secrets.mjs` → «✓ [К1] ключей в файлах репозитория нет». Скрипт знает около 30 шаблонов по префиксу ключа: ИИ-провайдеры (OpenAI и совместимые `sk-…`, Anthropic, Groq, Perplexity, Hugging Face), AWS, GitHub, GitLab, Stripe, Supabase (`sb_secret_` и старый service_role), Google OAuth (`GOCSPX-`), npm, PyPI, DigitalOcean, Notion, Linear, токен Telegram-бота, ЮKassa и CloudPayments по имени переменной и др. Плюс общий шаблон: длинное случайное значение у переменной `*SECRET*`, `*TOKEN*`, `*API_KEY*` — «секрет по имени переменной», его агент открывает и решает сам. Пример в строке не прячет ключ: пропускается только само значение-заглушка (`EXAMPLE`, `xxxx`, `<…>`, `your_…`).
- **Как исправить:** вынести значение в переменную окружения, в коде читать `process.env.X` / `os.environ["X"]`. Если ключ уже был в git — это утечка, дальше К3.
- **Источник:** 27·2, 20·1, Р.

### К2 · В истории git нет ключей и `.env` · критично
- **Должно быть:** ключей и файлов `.env` нет ни в одном коммите, включая ветки на GitHub.
- **Как проверить:** `node <набор>/scripts/check_secrets.mjs --history`. Глубже — `betterleaks git .` или `gitleaks git .` (установка — [tools.md](../tools.md)).
- **Как исправить:** сначала К3. Чистка истории (`git filter-repo`) переписывает все коммиты — только по отдельному «да» человека и после перевыпуска ключа.
- **Источник:** 27·24, 20·1, DgFlIFHiJab, Р.

### К3 · Утёкший ключ перевыпущен, потом вычищена история · критично
- **Должно быть:** старый ключ отключён у провайдера; удаления файла мало — ключ остаётся в истории и копиях.
- **Как проверить:** в кабинете провайдера старый ключ отключён, дата замены записана.
- **Как исправить:** это делает человек: кабинет провайдера → выпустить новый → обновить переменную на хостинге → отключить старый. Агент не трогает ключи и кабинеты.
- **Источник:** 27·25, Р.

### К4 · В браузере нет секретных ключей · критично
- **Должно быть:** во фронтенде только задуманные публичными: Supabase anon и `sb_publishable_…`, Firebase `apiKey`, Stripe `pk_`, номер счётчика аналитики.
- **Как проверить:** скрипт `check_site.py` ищет секретные ключи в коде главной и пяти своих скриптах. Остальные страницы — агент по коду (ниже) или человек: сайт → DevTools (F12) → Sources → Ctrl+Shift+F, искать префиксы **целиком**: `sk-proj-`, `sk-ant-`, `sk_live_`, `service_role`, `sb_secret_`, токен бота (`:AA`). Короткие `sk-` и `secret` дают десятки ложных совпадений в сжатом JS. Агент проверяет `NEXT_PUBLIC_*`, `VITE_*`, `EXPO_PUBLIC_*` и отличает публичные ключи от секретных (секреты вебхуков, ключи ИИ, ЮKassa, CloudPayments, Robokassa, `DATABASE_URL` с паролем).
- **Как исправить:** убрать секрет из клиентского кода и из публичных переменных; вызов провайдера — через свой серверный роут. Ключ уже побывал в браузере — перевыпустить (К3).
- **Источник:** 12·3, 20·2, DgFlIFHiJab, Р.

### К5 · Ключи в переменных окружения, `.env*` в `.gitignore` · высоко
- **Должно быть:** в репозитории только `.env.example` без значений. Других файлов с паролями и ключами в git тоже нет: `*.tfstate` и `*.tfvars` (Terraform хранит в них пароли открытым текстом), `.git-credentials`, `.pgpass`, `.netrc`, `.htpasswd`, `.pypirc`, `.npmrc` с `_authToken`, `*.kdbx`, закрытые ключи (`id_rsa`, `id_ed25519`, `id_ecdsa`, `*.pem`, `*.ppk`, `*.p12`, `*.jks`), конфиги WireGuard с `PrivateKey`, `rclone.conf`, `.s3cfg`.
- **Как проверить:** `git check-ignore .env` печатает `.env` — значит, файл игнорируется (команда одинакова в bash и PowerShell). Остальные файлы по имени ловит скрипт `check_secrets.mjs` (строка «такой файл в репозиторий не кладут»; `.npmrc` с `_authToken` — по содержимому); руками:
  - bash: `git ls-files | grep -Ei '\.tfstate|\.tfvars|git-credentials|pgpass|netrc|htpasswd|pypirc|\.kdbx$|id_(rsa|ed25519|ecdsa|dsa)$|\.ppk$|\.jks$|rclone\.conf|\.s3cfg'` → пусто
  - PowerShell: `git ls-files | Select-String -Pattern '\.tfstate|\.tfvars|git-credentials|pgpass|netrc|htpasswd|pypirc|\.kdbx$|id_(rsa|ed25519|ecdsa|dsa)$|\.ppk$|\.jks$|rclone\.conf|\.s3cfg'` → пусто
- **Как исправить:** добавить в `.gitignore` строки `.env*` и `!.env.example`, а также имена файлов из списка выше. Если файл уже в git — `git rm --cached <файл>` и К3.
- **Источник:** 27·11, Р; ACS: auditing-terraform-infrastructure-for-security.

### К6 · Перед каждым коммитом срабатывает сторож ключей · средне
- **Должно быть:** коммит с ключом не проходит.
- **Как проверить:** где хуки — `git config core.hooksPath` (пусто — `.git/hooks`); ещё `.husky/`, `.pre-commit-config.yaml`, `lefthook.yml`. ✓, если перед коммитом запускается **любой** сканер секретов: `check_secrets.mjs --staged`, Gitleaks, Betterleaks, TruffleHog, detect-secrets или свой скрипт проекта (например `tools/net-klyuchey.mjs` — открой и убедись, что он смотрит именно то, что уйдёт в коммит). Буквально нашего скрипта не требуется.
- **Как исправить:** скопировать `<набор>/scripts/check_secrets.mjs` в `.githooks/check_secrets.mjs` и **дописать** строку в хук. Хук уже есть — не затирай его: команды ниже создают файл, только если его нет, и добавляют строку в конец. Хук кончается на `exec …` или `exit 0` — перенеси строку выше: после них ничего не выполняется. `core.hooksPath` уже указывает на другую папку (`.husky`) — пиши в неё и `git config` не меняй.
  - bash: `mkdir -p .githooks && { [ -f .githooks/pre-commit ] || printf '#!/bin/sh\n' > .githooks/pre-commit; } && { grep -q check_secrets .githooks/pre-commit || printf '\nnode .githooks/check_secrets.mjs --staged || exit 1\n' >> .githooks/pre-commit; } && chmod +x .githooks/pre-commit && git config core.hooksPath .githooks`
  - PowerShell: ``New-Item -ItemType Directory -Force .githooks | Out-Null; $h = Join-Path $PWD '.githooks/pre-commit'; if (-not (Test-Path $h)) { [IO.File]::WriteAllText($h, "#!/bin/sh`n") }; if (-not (Select-String -Quiet check_secrets $h)) { [IO.File]::AppendAllText($h, "`nnode .githooks/check_secrets.mjs --staged || exit 1`n") }; git config core.hooksPath .githooks``
  - Хук на компьютере можно обойти (`git commit --no-verify`, другой компьютер). Если есть GitHub Actions, тот же скрипт стоит запускать и шагом workflow на `push` и `pull_request`: `node .githooks/check_secrets.mjs` — ключ в коммите уронит проверку.
- **Источник:** Р; ACS: implementing-secrets-scanning-in-ci-cd.

### К7 · GitHub не пропускает push с ключом · средне
- **Должно быть:** Secret scanning и Push protection включены там, где они доступны.
- **Как проверить:** агент, если `gh` уже стоит и вошёл, — `gh api repos/<владелец>/<репо> --jq .security_and_analysis` (поля `secret_scanning` и `secret_scanning_push_protection`; поля нет — функция недоступна); иначе человек: GitHub → Settings → Code security. Что доступно на 02.12.2026: публичные репозитории — бесплатно; **приватные репозитории личного аккаунта (Free и Pro) — недоступно вовсе, купить нельзя**; репозитории организаций — платная GitHub Secret Protection на Team или Enterprise Cloud.
- **Как исправить:** включить, если доступно. Для приватного личного репозитория защиту дают хук (К6) и сканеры истории (К2).
- **Источник:** Р.

### К8 · На хостинге секреты помечены как секретные · средне
- **Должно быть:** значения ключей нельзя прочитать в панели после сохранения. У окружения Preview свои, тестовые значения: боевые ключи оплаты, ИИ и базы в preview-сборки не попадают (А7).
- **Как проверить:** Vercel → Settings → Environment Variables — у ключей пометка Sensitive; `vercel env ls` — какие значения стоят для Preview. На других хостингах — аналогичная настройка.
- **Как исправить:** пересоздать переменную с пометкой Sensitive; для Preview завести отдельные тестовые ключи.
- **Источник:** Р.

### К9 · Потолок расходов у каждого платного API · критично
- **Должно быть:** у ИИ, писем, SMS, облака стоит лимит расходов и оповещение о бюджете. Самый важный пункт перед тем, как привести трафик: утёкший ключ или бот без лимита съедят деньги за ночь.
- **Как проверить:** кабинет каждого провайдера → Billing / Limits. Оповещение проверь тестовым низким порогом.
- **Как исправить:** человек ставит лимит и оповещение в каждом кабинете.
- **Источник:** 9·8, DgFlIFHiJab, Р.

### К10 · В журналах нет паролей, токенов, ключей и номеров карт · высоко
- **Должно быть:** приложение не пишет в журнал тело запросов с паролями, заголовки `Authorization`, токены, `initData`.
- **Как проверить:** агент ищет логирование `req.body`, заголовков, токенов. На сервере (Linux) ищи **значения**, а не слово «password» — оно бывает в безобидных строках: `journalctl -u <служба> --since today | grep -Ec "Bearer |eyJ|sk-|:AA"` → 0.
- **Как исправить:** убрать логирование тел и заголовков или маскировать поля (`password`, `token`, `authorization`, `initData`) до записи.
- **Источник:** 9·7, Р.

### К11 · Токены и ключи не передаются в адресе · средне
- **Должно быть:** нет `?token=`, `?key=`, `?secret=` в ссылках и запросах: адреса оседают в журналах прокси и истории браузера.
- **Как проверить:** агент ищет такие параметры в коде и ссылках, в том числе токен бота в адресе вебхука (ТГ5).
- **Как отличить** (не ✗):
  - `https://api.telegram.org/bot<токен>/<метод>` — так устроен Bot API: ✓, если вызов идёт только с сервера и адрес не пишется в журналы (ТГ10). Но ссылку на файл `https://api.telegram.org/file/bot<токен>/<путь>` в браузер, HTML и ответы API отдавать нельзя: в ней токен бота. Файл скачивает сервер и отдаёт сам (ТГ4);
  - отправитель уведомлений не умеет свои заголовки (например, AWS SNS шлёт на адрес вебхука как есть): секрет в адресе вебхука — ✓ с замечанием, если он длинный и случайный, не пишется в журналы и, где можно, проверяется подпись самого сообщения (у SNS — по документации «Verifying the signatures of Amazon SNS messages»).
- **Как исправить:** передавать в заголовке (`Authorization`) или в теле POST.
- **Источник:** Р.

### К12 · Опасные ключи меняются по плану · низко
- **Должно быть:** раз в квартал меняются самые опасные ключи — база, платёжка, ИИ — даже без утечки. Это отдельная плановая задача, не путать с реакцией на утечку (К3).
- **Как проверить:** записана дата последней замены каждого опасного ключа.
- **Как исправить:** человек: календарное напоминание раз в квартал, замена по шагам К3.
- **Источник:** Р.

### К13 · Облачный аккаунт: у root нет ключей, у приложения минимум прав · высоко · если есть аккаунт AWS, Google Cloud, Yandex Cloud и т. п.
- **Должно быть:** у главной учётной записи (root) нет ключей доступа и включена MFA. У каждого приложения своя учётная запись с правами только на свои ресурсы, без `*`. Ключи старше 90 дней и неиспользуемые удалены. На серверах AWS включён IMDSv2, а в user-data серверов (скрипт первого запуска, есть у любого облака) нет паролей и ключей: адрес метаданных `169.254.169.254` — первое, что запрашивает взломщик через SSRF.
- **Как проверить:** человек, если `aws` уже стоит: `aws iam get-account-summary` (`AccountAccessKeysPresent` = 0, `AccountMFAEnabled` = 1); `aws iam generate-credential-report`, затем `aws iam get-credential-report --query Content --output text | base64 -d` — возраст и последнее использование ключей; `aws ec2 describe-instances --query "Reservations[].Instances[].MetadataOptions.HttpTokens"` → `required`. Полный аудит — Prowler или ScoutSuite, если уже стоят.
- **Как исправить:** новый ключ → замена в приложении → проверка → удаление старого (К3); ключ, про который неясно, кто им пользуется, сначала выключить, а не удалять. IMDSv2: `aws ec2 modify-instance-metadata-options --instance-id <id> --http-tokens required --http-endpoint enabled` — перед этим убедиться, что программы на сервере не ходят по старому IMDSv1 (метрика `MetadataNoToken`). Секреты из user-data убрать и перевыпустить.
- **Источник:** ACS: securing-aws-iam-permissions, auditing-cloud-with-cis-benchmarks, detecting-compromised-cloud-credentials, exploiting-server-side-request-forgery; https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-IMDS-existing-instances.html

### К14 · Токены сервисов урезаны, со сроком и записаны в список с адресом перевыпуска · высоко
- **Должно быть:** у человека (не в git) есть таблица: ключ или токен → где лежит (хостинг, CI, сервер, свой компьютер) → страница перевыпуска → что сломается при замене. У каждого — минимум прав и срок: Cloudflare API Token на одну зону вместо Global API Key; GitHub fine-grained PAT на нужные репозитории со сроком; deploy keys — только чтение; токены хостинга и DNS — только чтение, где этого хватает. Отдельно помечены ключи, которые не отзываются по одному: у Supabase старые `service_role` и `anon` выключаются только вместе, а новые `sb_secret_` удаляются по одному — на них стоит перейти заранее.
- **Как проверить:** таблица есть, К12 опирается на неё. Агент собирает имена из `process.env.`, `os.environ`, `.env.example` и `.github/workflows`, человек дописывает кабинеты. Если `gh` стоит и вошёл — `gh api repos/<владелец>/<репо>/keys`: у deploy keys `"read_only": true`. GitHub → Settings → Applications — нет незнакомых OAuth- и GitHub-приложений с доступом к репозиториям.
- **Как исправить:** выпустить новый узкий токен → заменить → проверить → отозвать старый. Лишние приложения и токены отозвать.
- **Источник:** ACS: performing-service-account-audit, performing-service-account-credential-rotation, conducting-cloud-incident-response, implementing-api-key-security-controls; https://supabase.com/docs/guides/security/rotate-leaked-api-keys

### К15 · Токены, коды и ключи — из криптостойкого генератора · высоко
- **Должно быть:** токены сессий, ссылки сброса пароля, коды подтверждения, инвайты и API-ключи для своих пользователей создаются криптостойким генератором. `Math.random()` и модуль `random` в Python предсказуемы: по нескольким значениям можно угадать следующие.
- **Как проверить:** агент ищет `Math.random(` и `random.` (Python) рядом со словами `token`, `code`, `otp`, `invite`, `reset`, `key`, `secret`, `password`, `referral`; `uuid1()`; время (`Date.now()`, `time.time()`) внутри токена.
- **Как исправить:** Node — `crypto.randomBytes(32).toString('base64url')`, `crypto.randomUUID()`, `crypto.randomInt(0, 1000000)`; браузер — `crypto.getRandomValues`; Python — `secrets.token_urlsafe(32)`, `secrets.randbelow(10**6)`, `uuid.uuid4()`.
- **Источник:** ACS: performing-cryptographic-audit-of-application, implementing-api-key-security-controls; https://nodejs.org/api/crypto.html, https://docs.python.org/3/library/secrets.html

### К16 · Чужие ключи и токены в базе зашифрованы · высоко · если продукт хранит чужие ключи
- **Должно быть:** ключи ИИ-сервисов, которые вводят пользователи, refresh-токены Google и GitHub после входа через OAuth, секреты TOTP и банковские реквизиты хранятся зашифрованными, а ключ шифрования лежит не в той же базе (переменная окружения или KMS). Тогда утёкший дамп не отдаёт чужие аккаунты.
- **Как проверить:** агент — колонки вроде `openai_key`, `refresh_token`, `totp_secret` в открытом виде; самодельное «шифрование» (base64, XOR, `btoa`); устаревший `crypto.createCipher(`, режим `ecb`, постоянный IV или nonce в коде; подпись через `md5` или `sha1` от секрета и данных.
- **Как исправить:** Python — `cryptography.fernet.Fernet` (проще всего) или `AESGCM`; Node — `aes-256-gcm` через `createCipheriv` со случайным 12-байтным nonce на каждую запись (хранить рядом с шифртекстом) и `getAuthTag()`; Supabase — Vault (`vault.create_secret`, чтение из `vault.decrypted_secrets` только на сервере). Подпись — HMAC-SHA256. Ключ из пароля — argon2id или PBKDF2-SHA256 от 600 000 итераций.
- **Источник:** ACS: performing-cryptographic-audit-of-application, implementing-aes-encryption-for-data-at-rest, implementing-envelope-encryption-with-aws-kms; https://cryptography.io/en/latest/fernet/, https://supabase.com/docs/guides/database/vault
