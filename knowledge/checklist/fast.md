# Fast mode: only likely ✗

> 48 items where services built with AI most often have holes — instead of 245. For a first run and when you want to save tokens. Up to date as of 14.12.2026. The full list is [INDEX.md](INDEX.md).
> **It does not catch everything.** Searching by words finds common holes, but not logic: on a Python and FastAPI project the previous version of this file found 3 of the 8 real ✗ of the full audit. Before launching the site and after big changes — a full audit.

**How to work.**
- This file is read **instead of** INDEX.md and the group files. Skip entirely the groups that are not in the stack («Group» column).
- Group 01 — only if the browser reaches the database itself (Supabase, Firebase). If the database is only behind your own server (SQLAlchemy, SQLite, Postgres without Supabase) — skip Б1 and Б7, look at Б3 like П5, keep Б6.
- First search the code (Grep / file search) for what is in the «What to look for» column, and open **only the places found**. Do not look at tests, `docs/`, `node_modules`, the build (`dist`, `build`, `*.min.js`). If not a single place is found — do not write the item at all.
- More than 20 matches — do not read them all one after another: first narrow down (by exactly what is in the «✗ if» column), then look at 3–5 places where user input is used. The rest is the full audit's job.
- The «What to look for» and «✗ if» columns are enough to decide. Do not open the group files: the plan will take «How to fix» itself. In doubt about an item — `python <набор>/scripts/items.py show <ID>` prints only that item.
- Script items (К1, К2, К4 for the home page, З1–З4, З6–З10, А1–А6, А8–А10, В5, В15, Д1, ДП1, ДП2, ДП5, ДП6, ТГ7) are already in the «Этап 0» section of the report — carry their ✗ over from there. If the site is not deployed yet — they go in one line «после выкладки», not counted. The script does **not** check З5: it is in the table below.
- If there is a `Dockerfile` or compose in the repository but the hosting is a platform (Vercel, Netlify): check С2, С15, Н5 anyway, severity one step lower, the advice «не используешь — удали».

**How to tell a real hole.**
- A public key is not a leak: Supabase anon and `sb_publishable_`, Firebase `apiKey`, Stripe `pk_`. Dangerous: `service_role`, `sb_secret_`, `sk_live_`, AI keys, webhook secrets, the bot token, `DATABASE_URL` with a password.
- Finding = where the untrusted input comes from + which check it bypasses + what the attacker gets. «No validation» without a path to harm is not ✗.
- Before ✗, try to refute it: middleware, a route dependency, RLS, a wrapper. Not refuted — ✗; in doubt — «вероятно ✗».
- Not ✗: `.env.example` with placeholders, test keys (`sk_test_`), MD5 for checksums, `dangerouslySetInnerHTML` after a sanitizer, `eval` in build scripts.

**Report** — by the template `<набор>/knowledge/templates/report.md`:
- Stop findings («Стоп-находки») — at the very top. Only ✗ and «вероятно ✗»; do not list ✓, do not put «?». A fingerprint («Отпечаток») for every ✗ (`ID | файл | функция или роут`).
- Findings blocks («Находки») — only for «критично», one per cause (П1, П2, П23 with one cause — one block); everything else is a table row.
- An obvious hole outside the 48 items, noticed on the way — one line «Попутно, вне счёта: …» (up to 5): it is a reason for a full audit.
- Last line: «Быстрый режим: проверено N пунктов из 48, полный аудит — 245». N is the items of the table below from groups that are not n/a, including those where no matches were found. ✗ from the stage 0 scripts (К1, К2…) count in the ✗ score, but not in N.
- In the answer to the person: the score, the stop findings, «чинить сегодня» (up to 5), «руками» (below), «один прогон находит не всё — повтори в новом чате и сравни отпечатки» (Т1), «это 48 частых дыр из 245, полный аудит — „проверь безопасность полностью“». If there are payments — add: «деньги глубже — „проверь оплату“».

| ID | Group | What to look for | ✗ if |
|---|---|---|---|
| Б1 | 01 database | `create table` in `supabase/migrations/`, `*.sql`, `prisma/` | a table with people's data has no `enable row level security`, or a `using (true)` policy lets anyone read and write other people's data |
| Б3 | 01 database | `user_metadata`; columns `role`, `plan`, `credits`, `balance`, `is_admin`, `is_pro` | permissions or money are taken from `user_metadata`, or your own policy lets the user `update` these columns |
| Б6 | 01 database | `service_role`, `SERVICE_ROLE`, `sb_secret_`, `firebase-admin` | the master key gets into client code: a component without `'use server'`, `pages/` outside `api/`, a `NEXT_PUBLIC_`, `VITE_`, `EXPO_PUBLIC_` variable |
| Б7 | 01 database | `grant all`, `grant … to anon` | `anon` is granted rights without RLS on this table |
| К4 | 02 keys | `NEXT_PUBLIC_`, `VITE_`, `EXPO_PUBLIC_`, `PUBLIC_` in `.env.example` and the code | a secret under a public prefix: an AI, payment provider, bot or webhook key, `DATABASE_URL` |
| К5 | 02 keys | `.gitignore` | there is no `.env*` (or `.env`) line |
| К11 | 02 keys | `?token=`, `?key=`, `?secret=`, `?api_key=`, `&token=`; on the server — `request.query_params`, `req.query.token`, `searchParams.get('token'` | a secret, key or login token comes in the URL. Not ✗: `api.telegram.org/bot<токен>/метод` (the Bot API requires it) — the exceptions are in К11 |
| К15 | 02 keys | `Math.random(`, Python `random.` next to the words `token`, `code`, `otp`, `invite`, `reset`, `secret`, `referral`; `uuid1()`; `Date.now()` or `time.time()` inside a token | a token, login code, reset or invite link is built from a non-cryptographic generator or from the time |
| П1 | 03 login | JS: `app/api/**/route.*`, `pages/api/**`, `'use server'`, `router.post`; Python: `@app.post`, `@router.post`, `.put`, `.patch`, `.delete`, `Depends(`; Edge and serverless functions; internal: `api/cron/`, `verify_jwt = false` in `supabase/config.toml` | a route or action changes data, and there is no session check in it, in the router dependencies (`dependencies=[…]`), or in middleware for this path; a cron route does not check `CRON_SECRET` |
| П2 | 03 login | JS: `[id]`, `:id`, `params.id`, `.eq('id'`, `where: { id`; Python: `{id}`, `{item_id}` and other `{…_id}` in the path, `db.get(`, `session.get(`, `filter_by(id=` | an object is fetched by ID without the condition «the owner is the current user» and without RLS |
| П16 | 03 login | PyJWT `jwt.decode(`; jsonwebtoken `jwt.decode(`, `jwt.verify(`; jose `jwtVerify(`; Supabase `getSession()` in server code (middleware/proxy, routes, Server Components) | the signature is not checked (`jwt.decode` where access is decided, `verify_signature: False`, no `algorithms=`) or permissions on the server are decided by `getSession()` instead of `getClaims()`/`getUser()` |
| П4 | 03 login | `localStorage`, `isAdmin`, `role ===` in client code | permissions are decided only in the browser, the server does not check them |
| П5 | 03 login | JS: `update(`, `insert(`, `create(` with `req.body`, `...body`, `Object.fromEntries(formData)`; Python: `**body`, `**data`, `**payload`, `.model_dump()`, `.dict()` into a database write, `extra="allow"`, `setattr(` in a loop | the whole object from the client goes into the database: one can send `role`, `credits`, `is_admin` |
| П6 | 03 login | `admin` in paths and routes | an admin panel without a server-side role check |
| П8 | 03 login | your own sign-up and password change: `password` next to `len(`, `min_length`, `minLength`, `.min(`; `zxcvbn`, `pwnedpasswords`, `haveibeenpwned` | the password is checked only for length (or not at all), there is no check against a database of leaked passwords. Login only via Telegram, OAuth or Supabase Auth — do not write the item |
| П15 | 03 login | `seed`, `admin@`, `test@`, `password: '` | in seed or migrations for production — an account with a simple password |
| П23 | 03 login | Supabase `select('*')`, an empty `.select()`; Express `res.json(user)`; FastAPI routes without `response_model`; Prisma `findMany`/`findUnique` without `select`; DRF `fields = '__all__'` | the response returns fields that are not on the screen: other people's emails, phones, hashes, roles (RLS cuts rows, not columns) |
| О1 | 04 payments | only payment creation calls: `checkout.sessions.create`, `payments.create`, `Payment.create`, `createPayment`, `create_payment`, `createInvoice`, `create_invoice` | in this call the amount or price is taken from the client's request (`req.body`, `body.`, `request.json()`, a request model field), not from your own price table |
| О3 | 04 payments | `paid`, `status: 'paid'`, `success_url`, the `success` page | «paid» is set by the success page or a client request, not by the webhook |
| О4 | 04 payments | the payment provider's webhook handler: `constructEvent`, routes `/webhook`, `/hooks/`, `ipn`, `notification_url` | the signature is not checked, is computed over the parsed JSON instead of the raw body, or is skipped when the secret is not set. ЮKassa sends no signature — see О11 |
| О5 | 04 payments | the same handler; `unique`, `on conflict` in the payments table schema | the payment ID is not stored, or is checked by code without a unique index: a repeat or two events at once will credit a second time |
| О9 | 04 payments | `refund`, `charge.refunded`, `refund.succeeded`, `dispute`, `adjustment`; `max(0,` next to the balance | refunds are not handled at all, or the balance stops at zero: spent it, got the money back — the goods are free |
| О10 | 04 payments | the place where credit is given: `amount`, `amount_total`, `currency`, `OutSum`, `payment_status`, `waiting_for_capture`, `AUTHORIZED` | the payment amount and currency are not compared with your own order, or the goods are given out while the money has not been charged yet |
| О11 | 04 payments (ЮKassa and others without a signature) | `/payments/` with an ID from the body: `f"…/payments/{`, `` `/payments/${ ``, `Payment.find_one(`, `getPaymentInfo(` | the ID goes into the request without a strict pattern, the `id` in the response is not compared with the requested one, or the replay key is taken from the notification body: `<id>#1` will credit the same payment again |
| О12 | 04 payments | `livemode`, `TestMode`, `IsTest`, `sandbox`, `testnet`, `mock`, `skip_payment`, `BYPASS` | the test payment flag is not checked, or a practice path «pay without money» is available in production |
| О14 | 04 payments | `customData`, `checkout[custom]`, `client_reference_id`, `metadata.plan`, `metadata.credits`, `Shp_` | the plan, quantity or recipient is taken from a tag set by the browser or the link, without checking it against the purchased item |
| О8 | 04 payments | `balance`, `credits`, `tokens_left`, `quota` next to `update(` | the balance or credits are first read, then checked and written with a separate request (`balance - 1` in code), not with one atomic operation in the database |
| В1 | 05 input | `query(`, `execute(`, `raw(`, `$queryRawUnsafe`; Python: `text(f"`, `execute(f"`, `.format(` and `%` inside an SQL string; `+` inside SQL | user input is concatenated into SQL text |
| В3 | 05 input | `dangerouslySetInnerHTML`, `v-html`, `{@html`; Jinja: `\|safe`, `Markup(`, `autoescape false`, `autoescape=False`; `innerHTML`, `outerHTML`, `insertAdjacentHTML` — **only** if the right side is a variable, `${…}` or concatenation with `+`, not a ready string in quotes | user text (a name, title, comment, message) gets there without a sanitizer or your own escaping function (`esc(`, `escapeHtml(`) |
| В4 | 05 input | `fetch(`, `axios`; Python: `httpx`, `requests.get(`, `requests.post(`, `urllib.request.urlopen`, `aiohttp` — with a URL from the request | the server follows the user's link without an allowlist of addresses |
| В8 | 05 input | Node `exec(`, `execSync(`, `spawn(` with `shell: true`; Python `os.system`, `os.popen`, `subprocess` with `shell=True`; `eval(`, `new Function(`, `vm.run`; wrappers around ffmpeg, yt-dlp, ImageMagick | user input (a file name, link, parameter) gets into the command string or into `eval` |
| В12 | 05 input | `sendFile(`, `send_file(`, `FileResponse(`, `readFile(`, `createReadStream(`, `open(f"`; `extractall`, `adm-zip`, `unzipper` | the file path is built from input without checking that it stays inside its own folder (`../.env`), or an archive is extracted without checking the paths |
| И1 | 06 AI | `tools:`, `functions:`, `tool_choice` | the model has a tool that writes, deletes, pays or sends emails without a human's confirmation |
| И6 | 06 AI | `role: 'system'`, `system:`, prompt files | the system prompt has keys, passwords, internal addresses |
| И8 | 06 AI | `req.body.model`, `body.model`, `max_tokens: body`, `messages: body.messages`, an AI SDK route that passes the client's `messages` to the model as is | the client picks the model or the response limit itself, or sends the whole dialogue together with the system instructions |
| И12 | 06 AI | the model's tool schemas (`tools:`, `parameters`, `z.object(`) with fields `userId`, `email`, `accountId`, `tenantId` | the tool takes «who am I» from the model's arguments, not from the session, and does not check permissions itself |
| И13 | 06 AI | `match_documents`, `similarity_search`, `.query(` in Pinecone, Qdrant, Chroma, pgvector | document search runs with the service key or without a filter by `user_id`/`tenant_id`: other people's documents get into the answer |
| Л2 | 08 limits | files where something expensive is called: an import of `openai`, `anthropic`, `@anthropic-ai/sdk`, `@ai-sdk/`, `replicate`, `elevenlabs`, `resend`, `nodemailer`, `smtplib`, `twilio` or the addresses `api.openai.com`, `api.anthropic.com`, `generativelanguage.googleapis.com`, `openrouter.ai`; in them — `ratelimit`, `rate_limit`, `limiter`, `slowapi`, `@upstash/ratelimit`, `express-rate-limit` | the route that calls it has no per-user limit. A counter in process memory (a dict, `Map`) is ✗ **only** if there are several processes (`--workers` more than 1, `gunicorn -w`) or the hosting is serverless; one process — a note, not ✗ |
| З5 | 10 headers | a session in a cookie: `set_cookie`, `cookies().set`, `res.cookie(`, `SessionMiddleware`; nearby — a check of `Origin`, `csrf`, `CSRFProtect`, `csrf_token` | the session is in a cookie, and changing requests (POST, PUT, PATCH, DELETE) check neither `Origin` nor a CSRF token — `SameSite` alone is not enough. Session in a header (`Authorization`, Mini App) — do not write the item |
| Д2 | 11 dependencies | `next`, `react` versions in the lock file | lower than the version in item Д2 in [11-deps.md](11-deps.md) |
| Д8 | 11 dependencies | if there is `package.json` — look at `.npmrc` (`min-release-age`), `pnpm-workspace.yaml` (`minimumReleaseAge`) | there is no delay, or pnpm has less than `10080` (minutes there, not days) |
| С2 | 12 server (own VPS or Docker) | `Dockerfile` (`USER`), systemd units in the repository (`*.service`, `User=`), `docker-compose*.yml` (`user:`) | the Dockerfile has no `USER` with an unprivileged user, a unit has no `User=` or has `User=root`. No units in the repository but there is a VPS — goes to «By hand», item 6 |
| С15 | 12 server (own VPS or Docker) | `ports:` in `docker-compose*.yml`; passwords `postgres`, `password`, `changeme`, `admin`; `listen(` without an address | the database, Redis or panel port is published without `127.0.0.1:`, or a service has a default password |
| Н5 | 20 Docker | `Dockerfile` with `COPY . .` or `ADD .`; `.dockerignore`; `ARG`/`ENV` with `KEY`, `SECRET`, `TOKEN`, `PASSWORD` | there is no `.dockerignore` or it has no `.env`, or a secret is passed via `ARG`/`ENV` and stays in the image |
| ТГ1 | 15 Telegram | `initData`, `initDataUnsafe` | the server does not check `hash` or decides something by `initDataUnsafe` |
| ТГ3 | 15 Telegram | `getChatMember`, `subscribed`, `isMember` | the subscription is checked by the client, not the server |
| ТГ5 | 15 Telegram | `setWebhook`, the bot webhook handler | no `secret_token` or no check of `X-Telegram-Bot-Api-Secret-Token`; the bot token in the webhook URL |
| ТГ13 | 15 Telegram | `start_param`, `startapp`, `tgWebAppStartParam`, `deep_link=True`, `command.args`, `context.args` | the link parameter by itself grants a bonus, access, a promo code or a link to someone else's account, without a check on the server |

## By hand — at most six things

In fast mode the person gets not a list of «?» but a short to-do list (drop the extra ones according to the stack):

1. **К9** — a spending cap and an alert for every paid API (AI, SMS, hosting).
2. **М1, М14** — automatic database backups are on (Supabase → Database → Backups or the hosting panel), and one copy is kept outside the hosting account.
3. **Б1** — Supabase → Advisors → Security with no errors (if Supabase and stage 0 could not run `supabase db advisors`).
4. **А7** — preview and staging copies are closed (Vercel → Settings → Deployment Protection or similar).
5. **М5, ДП6, ТГ14** — 2FA on GitHub, hosting, database, payment provider, email, domain registrar: via an authenticator app or a key, not SMS. At the registrar also auto-renewal and a domain transfer lock; if there is a bot — a cloud password in Telegram.
6. **Own VPS** — С2 (services not as root) and С3 (SSH login only by key): this is not visible from the code, the check is `besecurity-server`, it first only looks and changes nothing.
