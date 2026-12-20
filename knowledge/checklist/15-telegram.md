# 15. If your product is a Telegram bot / Mini App (ТГ1–ТГ16)

> Optional group: n/a if the product has no bot. Current as of 04.12.2026. Contents — [INDEX.md](INDEX.md).
> What we protect here: **access to content** (often «free while you are subscribed to the channel») and **the bot itself**: the bot token is full control over it, and the `initData` verification key is derived from it too.

## What changes in the other groups

- **Works as is:** К1–К6, К9–К11, К13–К16, П1–П4, П16, П18, П22–П25, П28, П29, В1–В15, Ф (if there are uploads), Л1–Л3, И (if there is AI), Д1–Д18, А1–А11, М1–М20, ВЛ1–ВЛ5, ЛВ1–ЛВ5, С1–С17 and Н1–Н6 (if the bot runs on a VPS or in containers), Б1–Б9 (if the database is Supabase), ЗЛ — per the conditions in its file; ДП1–ДП7 — if the product has its own domain.
- **n/a with sign-in via Telegram:** П7, П8, П9, П13, П17, П19, П26 (passwords, email, reset, sign-in via Google etc., passkey), П20 and П21 — if there is no own 2FA and no email in the profile, ЗЛ2 (disposable emails); П10 — partly: a Telegram account filters out some bots, but not all.
- **Works differently:** П11, П12, З4, З5 — the session goes in a header, not a cookie (ТГ8); З2 — an exception for the Telegram Web frame (ТГ7); О1–О7 — not needed while the product is free; digital goods in Telegram are sold for Stars, «paid» is set only on the `successful_payment` update on the server, not on an event in the Mini App.
- **Hosting:** if the bot is on Vercel Hobby, active checks and pentest are forbidden ([law.md](../law.md)) — localhost only.

### ТГ1 · The server checks the `hash` from `initData` · критично
- **Must be:** the Mini App gets the `initData` string from Telegram (user id and name, `auth_date`, `hash`, `signature`). The server verifies its signature, and the `initDataUnsafe` object from the browser is not used for any decision — Telegram's documentation explicitly forbids trusting it. The algorithm from the documentation: take all fields except `hash`, sort them alphabetically in the form `key=<value>` separated by line breaks; `secret_key = HMAC_SHA256(<bot_token>, "WebAppData")`; the data is valid if `hex(HMAC_SHA256(data_check_string, secret_key)) == hash`.
- **Common mistake:** the Login Widget recipe («sign-in via Telegram on a website») is different: there `secret_key = SHA256(<bot_token>)`. It does not fit a Mini App.
- **How to check:** open the Mini App URL in a regular browser, not in Telegram, and request an article → 401. Agent: «show where the server checks the `hash` from `initData`, and whether there is an endpoint that serves content without this check».
- **How to fix:** signature verification on the server for every request (or once — issuing your own session, ТГ2); compare the hash with a constant-time comparison (`crypto.timingSafeEqual` and equivalents — common practice, Telegram does not mention it). If the backend must not know the bot token — verify the `signature` field with Ed25519 and Telegram's public key.
- **Source:** Р — https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app, https://core.telegram.org/bots/webapps#validating-data-for-third-party-use, https://core.telegram.org/widgets/login

### ТГ2 · `auth_date` is fresh, then your own session · высоко
- **Must be:** without an age check, a subscriber's `initData` string lives forever: it can be copied (it sits in the Mini App URL after `#tgWebAppData=`) and handed out — everyone gets access under the subscriber's id. Telegram advises checking `auth_date` but sets no threshold.
- **How to check:** save your own `initData` string, send it to the API 2 hours later → refused.
- **How to fix:** our recommendation (not Telegram's): accept `initData` no older than 1 hour (24 at most), after the check issue your own short session bound to `user.id`.
- **Source:** Р — https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app

### ТГ3 · The server checks the subscription via `getChatMember` · критично
- **Must be:** only the server decides «subscribed or not», by `user.id` from **verified** `initData`. The bot is a channel administrator: only then is the method guaranteed to work for other users. Access is granted for the statuses `creator`, `administrator`, `member`; not for `left`, `kicked`; `restricted` occurs only in supergroups, there look at the `is_member` field. A «subscribed» flag from the browser, `localStorage` or a parameter is the same hole as П4.
- **How to check:** with a test account, unsubscribe from the channel, wait out the cache period and open an article → access is gone.
- **How to fix:** cache the result briefly (for example, 10–60 minutes) and recheck, or listen to `chat_member` updates — for that the bot must be an admin and explicitly list `"chat_member"` in `allowed_updates`: by default this type is not delivered.
- **Source:** Р — https://core.telegram.org/bots/api#getchatmember, https://core.telegram.org/bots/api#chatmember, https://core.telegram.org/bots/api#setwebhook, https://core.telegram.org/bots/api#update

### ТГ4 · Content is served only by the API after the checks · критично
- **Must be:** articles, skills, files are not in a public bucket, in the frontend's `public/`, in a shared JSON or in rendered pages. Only the API serves them, after ТГ1–ТГ3; files — via a signed link with a short lifetime. A continuation of П3 and Б4, but for such a product this is the main risk.
- **How to check:** copy the URL of an article's image or file from the Mini App and open it in an incognito window → refused or an expired link. Supabase Advisors — no `public_bucket_allows_listing`.
- **How to fix:** move the content to private storage/a table with RLS, serve it through a server route with the ТГ1–ТГ3 checks.
- **Source:** Р.

### ТГ5 · The webhook checks `secret_token` · высоко
- **Must be:** `setWebhook` is called with `secret_token` (1–256 characters: `A-Z`, `a-z`, `0-9`, `_`, `-`); Telegram sends it in the `X-Telegram-Bot-Api-Secret-Token` header, the server refuses any request without the correct header — otherwise anyone can send the bot forged updates. Telegram retries the request on a non-2xx response, so processing is idempotent by `update_id` (as О5). The bot token is not in the webhook URL (`/webhook/<токен>` from old tutorials ends up in logs, К11). In addition, you can let in only Telegram's subnets `149.154.160.0/20` and `91.108.4.0/22`; webhook ports — only 443, 80, 88, 8443.
- **How to check:** `getWebhookInfo` shows your own URL without the token; on staging, a POST to the webhook URL without the header → 401 or 403.
- **How to fix:** pass `secret_token` to `setWebhook`, compare the header in the handler, store processed `update_id` values.
- **Source:** Р — https://core.telegram.org/bots/api#setwebhook, https://core.telegram.org/bots/webhooks

### ТГ6 · The bot token is only on the server · критично
- **Must be:** the token (format `123456:ABC-DEF…`) is not in the Mini App code, not in `NEXT_PUBLIC_*` or `VITE_*`, not in the repository. A leaked token lets someone control the bot and forge any user's `initData`, passing ТГ1–ТГ3. There is a plan for replacing it.
- **How to check:** `node <набор>/scripts/check_secrets.mjs --history` (the script has a bot token pattern); in the Mini App's DevTools, search for `:AA` → zero matches.
- **How to fix:** if it leaked — issue a new one in @BotFather with the `/token` command (the person does this), update the variable on the server, check the webhook via `getWebhookInfo`.
- **Source:** Р — https://core.telegram.org/bots/api#authorizing-your-bot, https://core.telegram.org/bots/features#botfather

### ТГ7 · Headers for the Telegram Web frame · средне
- **Must be:** `Content-Security-Policy: frame-ancestors https://web.telegram.org` and **no** `X-Frame-Options`. With `X-Frame-Options: DENY/SAMEORIGIN` or `frame-ancestors 'none'` Telegram Web shows an empty window. On a phone the Mini App opens in a WebView, and the problem is visible only in the browser version — easy to miss.
- **How to check:** `python <набор>/scripts/check_site.py <домен-mini-app> --miniapp`; open the Mini App in web.telegram.org. Telegram has no official text on this, only bug reports — check by hand.
- **How to fix:** fix the headers in `next.config` / `vercel.json` / middleware / nginx; remove `X-Frame-Options`.
- **Source:** Р — https://bugs.telegram.org/c/62244, https://bugs.telegram.org/c/37071

### ТГ8 · The Mini App session does not depend on cookies · средне
- **Must be:** in the Telegram Web frame, cookies may not be saved because of browser restrictions (bug report 37071). It is more reliable to send `initData` or your own short session (ТГ2) in a header of every API request.
- **How to check:** sign in to the Mini App in Telegram Web in Safari or Firefox — it works. Agent: how the frontend passes the session.
- **How to fix:** an `Authorization` header with a short session instead of a cookie.
- **Source:** Р — https://bugs.telegram.org/c/37071

### ТГ9 · Limits when you drive traffic · средне
- **Must be:** a request limit on your own API by `user.id` (as Л1, Л2) and a `getChatMember` cache (ТГ3), so that a rush of users does not turn into a flood of requests to the Bot API. Broadcasts are spread out: Bot API — no more than 1 message per second to one chat and about 30 messages per second per broadcast, beyond that 429 errors.
- **How to check:** agent: limits and the broadcast queue; the log of 429 errors.
- **How to fix:** a counter by `user.id` in the database or Redis; a broadcast queue with pauses.
- **Source:** Р — https://core.telegram.org/bots/faq#my-bot-is-hitting-limits-how-do-i-avoid-this

### ТГ10 · `initData` and tokens are not written to logs · высоко
- **Must be:** the log does not contain `initData`, headers with the session, or the bot token.
- **How to check:** the agent looks for logging of headers and `initData` (as К10).
- **How to fix:** remove or mask these fields before writing.
- **Source:** Р.

### ТГ11 · The bot has a privacy policy · средне
- **Must be:** Telegram's terms for developers require every bot and Mini App to have an accessible privacy policy; Telegram has a default Standard Bot Privacy Policy. `user.id`, name and username are personal data (under GDPR, in Russia — under 152-ФЗ).
- **How to check:** a link to the policy in the bot's profile.
- **How to fix:** publish the policy and set it in @BotFather. The legal part — the BeRKN repository (not legal advice).
- **Source:** Р — https://telegram.org/tos/bot-developers, https://telegram.org/privacy-tpa

### ТГ12 · Sign-in to the site via the bot with a `/start <токен>` link is safe · высоко
- **Must be:** the site shows the link `https://t.me/<бот>?start=<токен>`, the person taps «Start», the bot receives `/start <токен>` and the browser gets signed in. Then:
  - the token is random (128 bits or more, for example `secrets.token_urlsafe(16)`), single-use and lives for minutes (5–10), not hours;
  - the token is bound to the session of the browser that requested it: only that browser can sign in with it (a cookie or key issued together with the link), not whoever asks the server first;
  - before signing in, the bot asks for confirmation: «Войти на <домен>? Браузер, время, город» and a «Да, это я» button. Otherwise a stranger creates the link on their side and sends it to the victim — the victim taps «Start», and the victim's account opens in **the stranger's** browser;
  - the token is not written to logs (ТГ10); a return link from the bot to the site with a token in the URL is single-use and short-lived (К11).
  Telegram's limits: the `start` parameter — up to 64 characters, only `A-Z`, `a-z`, `0-9`, `_` and `-`.
  The same rules apply to any «scan the QR code» or «enter the code on another device» sign-in (signing in on a computer or in a CLI via your phone): the confirmation screen shows which device asks to sign in, where and when; the code lives for minutes and is single-use; confirmation is by an explicit button. Otherwise an attacker sends the victim their own code, and the victim lets them into the account herself (device code phishing).
- **How to check:** agent: where the token is created (length, lifetime, single use), how the browser picks up the sign-in (by its own session or by the token alone), whether the bot asks for confirmation. Staging: open the sign-in link from a second browser and with a second Telegram account → the sign-in must not appear in the first browser without confirmation.
- **How to fix:** the token is in the database with the fields «browser session», «expiry», «used»; the bot replies with a confirmation button, the sign-in is granted only to the browser with the same session; after sign-in the token is marked as used.
- **Source:** Р — https://core.telegram.org/bots/features#deep-linking; ACS: attacking-oauth-with-device-code-phishing.

### ТГ13 · The `start` and `startapp` parameters do nothing by themselves · высоко
- **Must be:** anyone can build the links `t.me/<бот>?start=<код>` and `t.me/<бот>/<app>?startapp=<код>`. The parameter is only a hint: a referral code, a section, a source tag. It does not grant a bonus, access or a role, does not confirm a payment and does not choose whose account to open. It is validated like any input (В2): format, length, that the object exists, the current user's rights.
- **How to check:** agent: looks for `start_param`, `startapp`, `tgWebAppStartParam`, `CommandStart(deep_link=True)`, `command.args`, `context.args` and sees what happens based on them; `openLink(` and `openTelegramLink(` with a URL from the parameter. Staging: open the Mini App with `startapp=` set to someone else's id or a made-up promo code → nothing is granted.
- **How to fix:** parameter → check on the server → action on behalf of the user from verified `initData` (ТГ1); referral bonuses — by the ЗЛ6 rules; URLs for `openLink` — only from an allowlist.
- **Source:** ACS: exploiting-deeplink-vulnerabilities, testing-for-business-logic-vulnerabilities; Р — https://core.telegram.org/bots/features#deep-linking

### ТГ14 · Your Telegram account is protected: all your bots are managed through it · критично
- **Must be:** bots are created and managed via @BotFather from your personal account. Whoever hijacks the account issues new tokens, changes the webhook and takes over the channels. Two-step verification (cloud password) is on, with a recovery email; the device list has no sessions that are not yours.
- **How to check:** person: Настройки → Конфиденциальность → Облачный пароль; Настройки → Устройства — you recognise every session.
- **How to fix:** turn on the cloud password, terminate sessions that are not yours. Three common ways of hijacking: they ask for «код из Telegram» (never tell the code to anyone); they send a QR code «для входа» — by scanning it you link someone else's device to your account; a fake Telegram Web on someone else's domain. After a hijack — new bot tokens (ТГ6), a check of the webhooks (ТГ15) and of the channel admins, [incident.md](../incident.md).
- **Source:** ACS: detecting-qr-code-phishing-with-email-security, detecting-oauth-token-theft, hunting-saas-sso-token-abuse; Р — https://telegram.org/faq#q-how-does-2-step-verification-work

### ТГ15 · The bot is monitored: alive and not hijacked · средне
- **Must be:** every 5–15 minutes the server or an external monitor calls `getWebhookInfo` and checks: `url` is yours, `pending_update_count` is not growing, `last_error_date` shows no fresh error. Someone else's webhook URL means someone else has the token; a growing queue means the bot is down.
- **How to check:** agent: whether there is such a scheduled task. Person: where the alert goes.
- **How to fix:** cron or a scheduled GitHub Actions job calls `getWebhookInfo` with the token from an environment variable (the token is not written to the log, ТГ10); on a mismatch — an alert (М9). A bot on `getUpdates` without a webhook — watch the time of the last processed update.
- **Source:** Р — https://core.telegram.org/bots/api#getwebhookinfo

### ТГ16 · Look-alikes of the bot and the channel · средне
- **Must be:** the official @usernames of the bot and the channel are listed on the site and in the descriptions; once a month — a search for look-alikes; look-alikes that ask for payment or «код» are reported to Telegram.
- **How to check:** person: search Telegram for the product name and similar spellings.
- **How to fix:** in the bot's and the channel's description — «Официальный бот — только @<username>. Оплату и коды в личке не просим»; against a look-alike — a report from its profile (menu → «Пожаловаться»); for users — a post with the official addresses.
- **Source:** ACS: performing-brand-monitoring-for-impersonation; Р.
