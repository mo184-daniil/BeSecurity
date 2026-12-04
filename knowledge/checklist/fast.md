# Быстрый режим: только вероятные ✗

> 43 пункта, где у сервисов, собранных с ИИ, дыры находятся чаще всего, — вместо 229. Для первого прогона и когда жалко токенов. Актуально на 04.12.2026. Полный список — [INDEX.md](INDEX.md).
> **Ловит не всё.** Поиск по словам находит частые дыры, но не логику: на проекте на Python и FastAPI прошлая версия этого файла нашла 3 из 8 настоящих ✗ полного аудита. Перед запуском сайта и после крупных правок — полный аудит.

**Как работать.**
- Этот файл читается **вместо** INDEX.md и файлов групп. Группы, которых нет в стеке, пропускаешь целиком (колонка «Группа»).
- Группа 01 — только если браузер ходит в базу сам (Supabase, Firebase). База только за своим сервером (SQLAlchemy, SQLite, Postgres без Supabase) — Б1 и Б7 пропускаешь, Б3 смотри как П5, Б6 оставь.
- Сначала ищешь поиском по коду (Grep / поиск по файлам) то, что в колонке «Что искать», и открываешь **только найденные места**. Тесты, `docs/`, `node_modules`, сборку (`dist`, `build`, `*.min.js`) не смотришь. Не нашлось ни одного места — пункт не пишешь вовсе.
- Совпадений больше 20 — не читай все подряд: сначала сузь (что именно в колонке «✗, если»), потом смотри 3–5 мест, где в дело идёт ввод пользователя. Остальное — работа полного аудита.
- Нашёл кандидата — открой в файле группы **только этот пункт**: там «Должно быть» и «Как исправить». Соседние пункты группы не читаешь.
- Перед ✗ попробуй опровергнуть (middleware, зависимость роута, RLS, обёртка) — правила «Как отличить настоящую дыру» из `besecurity-audit` действуют и здесь.
- В отчёт — только ✗ и «вероятно ✗» (уверенность низкая). ✓ не перечисляешь, «?» не ставишь. Последней строкой: «Быстрый режим: проверено N пунктов из 43, полный аудит — 229».
- Пункты скриптов (К1, К2, К4 по главной, З1–З4, З6–З10, А1–А6, А8–А10, В5, В15, Д1, ДП1, ДП2, ДП5, ДП6, ТГ7) уже есть в разделе «Этап 0» отчёта — их ✗ переносишь оттуда. З5 скрипт **не** проверяет: он в таблице ниже.

| ID | Группа | Что искать | ✗, если |
|---|---|---|---|
| Б1 | 01 база | `create table` в `supabase/migrations/`, `*.sql`, `prisma/` | у таблицы с данными людей нет `enable row level security` или политика `using (true)` даёт читать и писать чужое |
| Б3 | 01 база | `user_metadata`; колонки `role`, `plan`, `credits`, `balance`, `is_admin`, `is_pro` | права или деньги берутся из `user_metadata`, или своя политика разрешает пользователю `update` этих колонок |
| Б6 | 01 база | `service_role`, `SERVICE_ROLE`, `sb_secret_`, `firebase-admin` | мастер-ключ попадает в клиентский код: компонент без `'use server'`, `pages/` вне `api/`, переменная `NEXT_PUBLIC_`, `VITE_`, `EXPO_PUBLIC_` |
| Б7 | 01 база | `grant all`, `grant … to anon` | права `anon` выданы без RLS на этой таблице |
| К4 | 02 ключи | `NEXT_PUBLIC_`, `VITE_`, `EXPO_PUBLIC_`, `PUBLIC_` в `.env.example` и коде | под публичным префиксом секрет: ключ ИИ, платёжки, бота, вебхука, `DATABASE_URL` |
| К5 | 02 ключи | `.gitignore` | нет строки `.env*` (или `.env`) |
| К11 | 02 ключи | `?token=`, `?key=`, `?secret=`, `?api_key=`, `&token=`; на сервере — `request.query_params`, `req.query.token`, `searchParams.get('token'` | секрет, ключ или токен входа приходит в адресе. Не ✗: `api.telegram.org/bot<токен>/метод` (так требует Bot API) — исключения в К11 |
| К15 | 02 ключи | `Math.random(`, Python `random.` рядом со словами `token`, `code`, `otp`, `invite`, `reset`, `secret`, `referral`; `uuid1()`; `Date.now()` или `time.time()` внутри токена | токен, код входа, ссылка сброса или приглашения собираются из некриптостойкого генератора или времени |
| П1 | 03 вход | JS: `app/api/**/route.*`, `pages/api/**`, `'use server'`, `router.post`; Python: `@app.post`, `@router.post`, `.put`, `.patch`, `.delete`, `Depends(`; Edge- и serverless-функции; служебные: `api/cron/`, `verify_jwt = false` в `supabase/config.toml` | роут или action меняет данные, а проверки сессии нет ни в нём, ни в зависимостях роутера (`dependencies=[…]`), ни в middleware для этого пути; cron-роут не сверяет `CRON_SECRET` |
| П2 | 03 вход | JS: `[id]`, `:id`, `params.id`, `.eq('id'`, `where: { id`; Python: `{id}`, `{item_id}` и другие `{…_id}` в пути, `db.get(`, `session.get(`, `filter_by(id=` | объект достаётся по ID без условия «владелец — текущий пользователь» и без RLS |
| П16 | 03 вход | PyJWT `jwt.decode(`; jsonwebtoken `jwt.decode(`, `jwt.verify(`; jose `jwtVerify(`; Supabase `getSession()` в серверном коде (middleware/proxy, роуты, Server Components) | подпись не проверяется (`jwt.decode` там, где решается доступ, `verify_signature: False`, нет `algorithms=`) или права на сервере решает `getSession()` вместо `getClaims()`/`getUser()` |
| П4 | 03 вход | `localStorage`, `isAdmin`, `role ===` в клиентском коде | права решаются только в браузере, сервер их не проверяет |
| П5 | 03 вход | JS: `update(`, `insert(`, `create(` с `req.body`, `...body`, `Object.fromEntries(formData)`; Python: `**body`, `**data`, `**payload`, `.model_dump()`, `.dict()` в запись в базу, `extra="allow"`, `setattr(` в цикле | в базу уходит весь объект от клиента: можно прислать `role`, `credits`, `is_admin` |
| П6 | 03 вход | `admin` в путях и роутах | админка без серверной проверки роли |
| П8 | 03 вход | своя регистрация и смена пароля: `password` рядом с `len(`, `min_length`, `minLength`, `.min(`; `zxcvbn`, `pwnedpasswords`, `haveibeenpwned` | пароль проверяется только на длину (или никак), проверки по базе утёкших паролей нет. Вход только через Telegram, OAuth или Supabase Auth — пункт не пишешь |
| П15 | 03 вход | `seed`, `admin@`, `test@`, `password: '` | в seed или миграциях для боя — аккаунт с простым паролем |
| П23 | 03 вход | Supabase `select('*')`, пустой `.select()`; Express `res.json(user)`; FastAPI роуты без `response_model`; Prisma `findMany`/`findUnique` без `select`; DRF `fields = '__all__'` | ответ отдаёт поля, которых нет на экране: почты, телефоны, хеши, роли других людей (RLS режет строки, а не колонки) |
| О1 | 04 оплата | только вызовы создания платежа: `checkout.sessions.create`, `payments.create`, `Payment.create`, `createPayment`, `create_payment`, `createInvoice`, `create_invoice` | в этом вызове сумма или цена берётся из запроса клиента (`req.body`, `body.`, `request.json()`, поле модели запроса), а не из своей таблицы тарифов |
| О3 | 04 оплата | `paid`, `status: 'paid'`, `success_url`, страница `success` | «оплачено» ставится по странице успеха или запросу клиента, а не по вебхуку |
| О4 | 04 оплата | обработчик вебхука платёжки: `constructEvent`, роуты `/webhook`, `/hooks/`, `ipn`, `notification_url` | подпись не проверяется или считается по разобранному JSON вместо сырого тела |
| О5 | 04 оплата | тот же обработчик | номер события не запоминается: повтор начислит второй раз |
| О8 | 04 оплата | `balance`, `credits`, `tokens_left`, `quota` рядом с `update(` | баланс или кредиты сначала читаются, потом проверяются и записываются отдельным запросом (`balance - 1` в коде), а не одной атомарной операцией в базе |
| В1 | 05 ввод | `query(`, `execute(`, `raw(`, `$queryRawUnsafe`; Python: `text(f"`, `execute(f"`, `.format(` и `%` внутри строки SQL; `+` внутри SQL | ввод пользователя склеивается в текст SQL |
| В3 | 05 ввод | `dangerouslySetInnerHTML`, `v-html`, `{@html`; Jinja: `\|safe`, `Markup(`, `autoescape false`, `autoescape=False`; `innerHTML`, `outerHTML`, `insertAdjacentHTML` — **только** если справа переменная, `${…}` или склейка `+`, а не готовая строка в кавычках | туда попадает текст пользователя (имя, название, комментарий, сообщение) без санитайзера или своей функции экранирования (`esc(`, `escapeHtml(`) |
| В4 | 05 ввод | `fetch(`, `axios`; Python: `httpx`, `requests.get(`, `requests.post(`, `urllib.request.urlopen`, `aiohttp` — с адресом из запроса | сервер идёт по ссылке пользователя без списка разрешённых адресов |
| В8 | 05 ввод | Node `exec(`, `execSync(`, `spawn(` с `shell: true`; Python `os.system`, `os.popen`, `subprocess` с `shell=True`; `eval(`, `new Function(`, `vm.run`; обёртки над ffmpeg, yt-dlp, ImageMagick | ввод пользователя (имя файла, ссылка, параметр) попадает в строку команды или в `eval` |
| В12 | 05 ввод | `sendFile(`, `send_file(`, `FileResponse(`, `readFile(`, `createReadStream(`, `open(f"`; `extractall`, `adm-zip`, `unzipper` | путь к файлу собирается из ввода без проверки, что он остался внутри своей папки (`../.env`), или архив распаковывается без проверки путей |
| И1 | 06 ИИ | `tools:`, `functions:`, `tool_choice` | у модели инструмент, который без подтверждения человека пишет, удаляет, платит или шлёт письма |
| И6 | 06 ИИ | `role: 'system'`, `system:`, файлы промптов | в системном промпте ключи, пароли, внутренние адреса |
| И8 | 06 ИИ | `req.body.model`, `body.model`, `max_tokens: body`, `messages: body.messages`, роут AI SDK, который отдаёт модели `messages` клиента как есть | клиент сам выбирает модель, лимит ответа или присылает весь диалог вместе с системными инструкциями |
| И12 | 06 ИИ | схемы инструментов модели (`tools:`, `parameters`, `z.object(`) с полями `userId`, `email`, `accountId`, `tenantId` | инструмент берёт «кто я» из аргументов модели, а не из сессии, и не проверяет права сам |
| И13 | 06 ИИ | `match_documents`, `similarity_search`, `.query(` у Pinecone, Qdrant, Chroma, pgvector | поиск по документам идёт service-ключом или без фильтра по `user_id`/`tenant_id`: в ответ попадают чужие документы |
| Л2 | 08 лимиты | файлы, где вызывается дорогое: импорт `openai`, `anthropic`, `@anthropic-ai/sdk`, `@ai-sdk/`, `replicate`, `elevenlabs`, `resend`, `nodemailer`, `smtplib`, `twilio` или адреса `api.openai.com`, `api.anthropic.com`, `generativelanguage.googleapis.com`, `openrouter.ai`; в них — `ratelimit`, `rate_limit`, `limiter`, `slowapi`, `@upstash/ratelimit`, `express-rate-limit` | на роуте, который это вызывает, нет лимита на пользователя. Счётчик в памяти процесса (словарь, `Map`) — ✗, **только** если процессов несколько (`--workers` больше 1, `gunicorn -w`) или хостинг serverless; один процесс — заметка, не ✗ |
| З5 | 10 заголовки | сессия в куке: `set_cookie`, `cookies().set`, `res.cookie(`, `SessionMiddleware`; рядом — проверка `Origin`, `csrf`, `CSRFProtect`, `csrf_token` | сессия в куке, а изменяющие запросы (POST, PUT, PATCH, DELETE) не проверяют ни `Origin`, ни CSRF-токен — одного `SameSite` мало. Сессия в заголовке (`Authorization`, Mini App) — пункт не пишешь |
| Д2 | 11 зависимости | версии `next`, `react` в lock-файле | ниже версии из пункта Д2 в [11-deps.md](11-deps.md) |
| Д8 | 11 зависимости | есть `package.json` — смотри `.npmrc` (`min-release-age`), `pnpm-workspace.yaml` (`minimumReleaseAge`) | задержки нет, или у pnpm стоит меньше `10080` (там минуты, не дни) |
| С2 | 12 сервер (свой VPS или Docker) | `Dockerfile` (`USER`), юниты systemd в репозитории (`*.service`, `User=`), `docker-compose*.yml` (`user:`) | в Dockerfile нет `USER` с непривилегированным пользователем, юнит без `User=` или с `User=root`. Юнитов в репозитории нет, а VPS есть — в «Руками», пункт 6 |
| С15 | 12 сервер (свой VPS или Docker) | `ports:` в `docker-compose*.yml`; пароли `postgres`, `password`, `changeme`, `admin`; `listen(` без адреса | порт базы, Redis или панели опубликован без `127.0.0.1:`, или у сервиса пароль по умолчанию |
| Н5 | 20 Docker | `Dockerfile` с `COPY . .` или `ADD .`; `.dockerignore`; `ARG`/`ENV` с `KEY`, `SECRET`, `TOKEN`, `PASSWORD` | `.dockerignore` нет или в нём нет `.env`, или секрет передаётся через `ARG`/`ENV` и остаётся в образе |
| ТГ1 | 15 Telegram | `initData`, `initDataUnsafe` | сервер не проверяет `hash` или решает что-то по `initDataUnsafe` |
| ТГ3 | 15 Telegram | `getChatMember`, `subscribed`, `isMember` | подписку проверяет клиент, а не сервер |
| ТГ5 | 15 Telegram | `setWebhook`, обработчик вебхука бота | нет `secret_token` или проверки `X-Telegram-Bot-Api-Secret-Token`; токен бота в адресе вебхука |
| ТГ13 | 15 Telegram | `start_param`, `startapp`, `tgWebAppStartParam`, `deep_link=True`, `command.args`, `context.args` | параметр ссылки сам выдаёт бонус, доступ, промокод или привязку к чужому аккаунту, без проверки на сервере |

## Руками — не больше шести вещей

В быстром режиме человеку уходит не список «?», а короткий список дел (лишние — по стеку уберёшь):

1. **К9** — потолок расходов и оповещение у каждого платного API (ИИ, SMS, хостинг).
2. **М1, М14** — автобэкапы базы включены (Supabase → Database → Backups или панель хостинга), и одна копия лежит вне аккаунта хостинга.
3. **Б1** — Supabase → Advisors → Security без ошибок (если Supabase и этап 0 не смог запустить `supabase db advisors`).
4. **А7** — превью- и staging-копии закрыты (Vercel → Settings → Deployment Protection или аналог).
5. **М5, ДП6, ТГ14** — 2FA на GitHub, хостинге, базе, платёжке, почте, у регистратора домена: через приложение-аутентификатор или ключ, не SMS. У регистратора ещё автопродление и запрет переноса домена; если есть бот — облачный пароль в Telegram.
6. **Свой VPS** — С2 (службы не от root) и С3 (вход по SSH только по ключу): по коду это не видно, проверка — `besecurity-server`, он сначала только смотрит и ничего не меняет.
