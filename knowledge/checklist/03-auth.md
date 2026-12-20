# 3. Login, sessions and server-side permissions (П1–П29)

> n/a if there is no login at all. **If login is only through Telegram** (Mini App): П7, П8, П9, П13, П17, П19, П26 — n/a; П10 — partly; П11, П12 work differently — see ТГ2 and ТГ8 in [15-telegram.md](15-telegram.md). Current as of 04.12.2026. Table of contents — [INDEX.md](INDEX.md).

### П1 · Every route checks login itself · критично
- **Must be:** every API route, Server Action, Edge and serverless function checks by itself who is logged in. In Next.js any Server Action is a public address, even if there is no button for it.
  - Middleware (`middleware.ts`, in Next.js 16 — `proxy.ts`) is not the only protection: its `matcher` can easily miss `/api/...`.
  - Every method is closed: if GET is protected, so are PUT, PATCH and DELETE on the same address. Old API versions (`/api/v1`) are removed or protected the same way.
  - Service routes (cron, seed, debug, revalidate) check a secret. Functions whose platform does not check login check the login or the webhook signature themselves.
- **How to check:** the agent builds a table of ALL endpoints: «эндпоинт → проверка входа → проверка владельца». An empty cell is a hole if there is no check higher up the chain either (middleware, route wrapper, RLS).
  - The agent compares `matcher` with the list of `app/api` folders and looks for `export async function PUT|PATCH|DELETE` next to a protected GET.
  - Looks for `/v1/`, `legacy`, folders `cron`, `seed`, `debug` and Vercel cron routes without `CRON_SECRET`.
  - Looks for `verify_jwt = false` in `supabase/config.toml` and `--no-verify-jwt` in deploy scripts; Firebase `onRequest` and AWS Lambda Function URL with `AuthType: NONE` without their own check.
  - Staging: every route found, without the cookie and with every method → 401 or 403.
- **How to fix:** a session check at the start of every handler or a shared wrapper; in a Server Action — the check inside the function itself, not only on the page. Vercel Cron: compare the `Authorization` header with `Bearer ${CRON_SECRET}` and refuse if the variable is not set. Delete routes you do not need.
- **Source:** 27·1, 20·4, Р; ACS: bypassing-authentication-with-forced-browsing, detecting-shadow-api-endpoints, performing-api-inventory-and-discovery, securing-serverless-functions, performing-serverless-function-security-review; [Vercel Cron](https://vercel.com/docs/cron-jobs/manage-cron-jobs), [Supabase: verify_jwt](https://supabase.com/docs/guides/functions/function-configuration).

### П2 · A request by ID checks the owner (IDOR) · критично
- **Must be:** an object by ID is returned, changed and deleted only by its owner.
- **How to check:** agent: whether every request by ID has a condition on the owner. Staging, two test accounts: logged in as A, open, change, delete B's object by its ID in the URL and in the API → 403 or 404. It is a finding only if **B's data** came back.
- **How to fix:** add the condition `where id = ? and user_id = <текущий>` to the database query (or RLS by owner, Б1).
- **Source:** 12·2, 20·14, DfCSD2ODGu9, Р.

### П3 · Lists and exports do not return other people's data · критично
- **Must be:** `/api/users`, export, search return only the user's own records; IDs cannot be enumerated. Paid and private content (articles, files, skills) is not in `public/`, in a public bucket, in a shared JSON or in rendered pages — otherwise the access check is bypassed with a link.
- **How to check:** open the lists without logging in and as a regular user. The agent checks the owner filter and where private content is stored.
- **How to fix:** an owner filter on the server, pagination with a limit; private content is served only by the API after a permission check, files — by a signed link (Б4).
- **Source:** DfCSD2ODGu9, Р.

### П4 · The server decides permissions · критично
- **Must be:** the decision «admin / premium / paid / subscribed» is made by the server, not by a hidden button, a flag in `localStorage` or a request parameter.
- **How to check:** agent: where such a decision is made in the browser.
- **How to fix:** move the check to the server; the browser only shows the result.
- **Source:** 20·4, Р.

### П5 · Sign-up and profile accept only allowed fields · критично
- **Must be:** extra `role`, `is_admin`, `plan`, `credits` in the request body are ignored; the request body is not saved to the database as a whole. The same for `email_verified`, `user_id`/`owner_id`, `org_id`/`team_id`, `status`, `price`/`amount`, `stripe_customer_id` and nested objects (`profile.role`).
- **How to check:** the agent looks for `...req.body`, `update(body)`, `**data`, `Object.assign(user, body)`. Staging: sign-up and profile edit with an extra `"role":"admin"` → the role stays regular.
- **How to fix:** a schema with an explicit list of fields (zod `.pick()`/`.strict()`, a pydantic model) and writing only those fields.
- **Source:** 12·7, 20·15; ACS: exploiting-mass-assignment-in-rest-apis, testing-api-for-mass-assignment-vulnerability.

### П6 · The admin panel is closed by login and a server-side role · критично
- **Must be:** the admin panel is closed by a role check on the server, not by a «secret address». `/admin` in the login field gives nothing.
- **How to check:** open `/admin` without logging in and as a regular user → login or 403. Agent: a role check in every admin route.
- **How to fix:** a role check from a server-side source (your own table, `app_metadata`) in every admin handler.
- **Second factor for admins** (important, but not critical: missing — «!», not ✗). If admins log in to the admin panel with a password, admins have a second factor turned on: an authenticator app (TOTP codes) or a passkey. Agent: whether the admin role has MFA — a login provider setting or a TOTP library in the code. How to fix: with the login provider's tools (Supabase Auth MFA, Clerk, Auth0) or a ready-made library (pyotp, otplib); do not write your own code generator. Admin login through Google or Telegram — the second factor lives in that account, the item is n/a.
- **Source:** 27·9, 20·11, 12·1, Р, Dge1Ojds9qQ.

### П7 · Passwords are stored as a hash · критично · n/a with Telegram login
- **Must be:** argon2, bcrypt or scrypt, not plain text, md5 or sha1. Or there is no password login at all (email code, OAuth, Telegram).
- **How to check:** agent. MD5/SHA-1 for file checksums is not a finding.
- **How to fix:** a ready-made hashing library (or login through a provider: Supabase Auth etc.), rehashing at the next login.
- **Source:** 27·5, 20·9, 9·2.

### П8 · Weak and leaked passwords are not accepted · средне · n/a with Telegram login
- **Must be:** a minimum length and a check against a breach database.
- **How to check:** agent: length and check settings. In Supabase Auth, leaked password protection exists only on the Pro plan and above.
- **How to fix:** turn on a minimum length (from 8–12 characters) and the leak check where the plan allows.
- **Source:** 20·19.

### П9 · Email is confirmed at sign-up · средне · n/a with Telegram login
- **Must be:** access appears only after following the link from the email.
- **How to check:** staging: sign up with an email you have no access to → no access.
- **How to fix:** turn on email confirmation at the login provider.
- **Source:** 20·13.

### П10 · Public forms are protected from bots · средне · with Telegram login — partly
- **Must be:** sign-up and public forms are protected by a captcha (Cloudflare Turnstile etc.); a solved captcha cannot be reused. A Telegram account by itself filters out some bots, but not all.
- **How to check:** agent: the captcha token is verified on the server. Resubmitting with the same token → refusal.
- **How to fix:** server-side verification of the captcha token with the provider on every form request.
- **Source:** 9·3, Р.

### П11 · Sessions expire, logout ends the session on the server · высоко · different in a Mini App (ТГ2, ТГ8)
- **Must be:** «Выйти» ends the session on the server; a password change ends the other sessions; a short access token lifetime.
  - At login a new session ID is issued. Otherwise a cookie planted in advance stays valid («session fixation»).
  - The refresh token is single-use: reusing an old one ends the whole session.
- **How to check:** **on Supabase** the short access token (JWT) keeps working after logout until it expires — 1 hour by default; this is by design, not a hole. So the test «copy the cookie, log out, paste it into another browser» gives a false alarm on Supabase. Check two things: after logout **session refresh does not work** (the refresh token is revoked), and the JWT lifetime in the Auth settings is no more than 1 hour. For your own server-side sessions the cookie test works as is.
  - Own sessions: the agent looks for express-session without `req.session.regenerate()` after the password check (Django changes the session key in `login()` by itself).
  - Own refresh tokens: whether they are stored as a hash and marked as used.
- **How to fix:** on logout, revoke the session on the server (in Supabase — `signOut`), access token lifetime ≤ 1 hour, on password change — log out on all devices. A new session at login (`req.session.regenerate()`). In Supabase single-use refresh tokens are on by default: do not turn off reuse protection (Auth → Advanced Settings).
- **Source:** 9·4, 27·15, Р; ACS: testing-jwt-token-security, detecting-oauth-token-theft; [Supabase: sessions](https://supabase.com/docs/guides/auth/sessions).

### П12 · The login token is not in `localStorage` · средне · [спорно]
- **Must be:** the token is in a cookie with the right flags (З4). **[спорно]** Supabase по умолчанию хранит сессию в `localStorage`; тогда обязательны CSP и защита от XSS (В3, З3). In a Mini App the session goes in a header (ТГ8).
- **How to check:** the agent looks for `localStorage.setItem` with tokens; if this is the Supabase default, check З3 and В3.
- **How to fix:** the Supabase server client with cookies (SSR) or — if `localStorage` stays — a strict CSP and output sanitizing.
- **Source:** 20·10.

### П13 · Password reset links are single-use and short-lived · средне · n/a with Telegram login
- **Must be:** a reset link works once and not for long. The same for magic links and codes from email and SMS: once, up to 15 minutes, no more than 5 entry attempts per code, a new code cancels the old one. The code is made by a cryptographically secure generator (`crypto.randomInt`, `secrets.randbelow`), not `Math.random`.
- **How to check:** staging: request a reset and open the link twice → the second time is refused. Agent: your own codes have a lifetime and an attempt counter; no `Math.random` next to `otp`/`code`.
- **How to fix:** a single-use token with a lifetime (at the login provider — the link lifetime setting); for your own codes — a lifetime and an attempt counter in the database, decremented atomically (О8).
- **Source:** 27·17; ACS: testing-api-authentication-weaknesses, exploiting-race-condition-vulnerabilities.

### П14 · — merged into Л1
The log of failed logins and slowing down after N errors are now part of item Л1 ([08-limits.md](08-limits.md)).

### П15 · No test accounts with simple passwords · высоко
- **Must be:** no `admin` / `test` / `123456` in code, seed files and migrations.
- **How to check:** the agent searches code, seed files, migrations.
- **How to fix:** delete such accounts from seeds and from the production database (deleting from the database — the person); test users only in staging.
- **Source:** Р.

### П16 · The login token (JWT) is verified, not just read · критично · n/a if there is no JWT
- **Must be:**
  - The server verifies the signature of every token; the allowed algorithms are listed in the code. A token with `alg: none` or with RS256 swapped for HS256 is rejected.
  - Expiry (`exp`), issuer (`iss`) and audience (`aud`) are checked. The signing secret is random, from 32 bytes; the token headers `jku`, `x5u`, `jwk` are ignored.
  - Anyone can read the token's contents: there are no secrets or unneeded personal data in it.
- **How to check:**
  - Agent: PyJWT `jwt.decode(` without `algorithms=` or with `verify_signature: False`; `jsonwebtoken` — `jwt.decode(` where access is decided (it does not check the signature), and `jwt.verify(` without `algorithms`; `jose` — `jwtVerify(` without `issuer`/`audience`; a weak `JWT_SECRET` in `.env.example`.
  - Supabase: on the server (middleware/proxy, Server Components, routes) permissions are decided by `getSession()` — it reads the cookie without checking the signature.
  - Staging: a token with `alg: none`, with a changed `sub` or `role`, with an expired lifetime → 401.
- **How to fix:** PyJWT `jwt.decode(token, key, algorithms=["HS256"], audience=..., options={"require": ["exp", "sub"]})`; jsonwebtoken `jwt.verify(token, key, { algorithms: ["HS256"], issuer, audience })`; jose `jwtVerify(token, key, { issuer, audience })`. Secret — `openssl rand -base64 48`. Supabase on the server — `getClaims()` (or `getUser()`).
- **Source:** ACS: exploiting-jwt-algorithm-confusion-attack, performing-jwt-none-algorithm-attack, testing-for-json-web-token-vulnerabilities, testing-jwt-token-security, implementing-jwt-signing-and-verification; [Supabase: getClaims on the server](https://supabase.com/docs/guides/auth/server-side/nextjs).

### П17 · Login through Google, GitHub etc. does not let anyone hijack someone else's account · критично · if there is OAuth login
- **Must be:**
  - `state` is created and verified, there is PKCE; the return address (`redirect_uri`) matches exactly, without wildcards; no `response_type=token`; `client_secret` only on the server.
  - The ID token is verified: signature, `iss`, `aud` equals your client_id. Permissions (scopes) are minimal.
  - Accounts are linked by email only if the provider confirmed the email (`email_verified`).
- **How to check:**
  - Agent: own OAuth without `state` and `code_verifier`; Auth.js with `allowDangerousEmailAccountLinking: true`; the Google token is decoded without `verifyIdToken`; `NEXT_PUBLIC_…SECRET`.
  - The person: wildcards `*.vercel.app` and `**` in the return addresses at Google/GitHub and in Supabase → Authentication → URL Configuration.
  - Staging: login with an old `state` → refusal. Sign up with a password on the second test account's email without confirming it, then log in through Google with that account → the password from the first step does not open the account.
- **How to fix:** a ready-made library (Auth.js, Better Auth, Supabase Auth, Authlib). Google token — `client.verifyIdToken({ idToken, audience })` from `google-auth-library`, in Python — `id_token.verify_oauth2_token(token, requests.Request(), CLIENT_ID)`. Exact return addresses, separate OAuth apps for the production site and previews.
- **Source:** ACS: exploiting-oauth-misconfiguration, testing-oauth2-implementation-flaws, configuring-oauth2-authorization-flow, performing-oauth-scope-minimization-review.

### П18 · Links in emails are built from your site's own address, not from a request header · высоко
- **Must be:** the site address in password reset emails, invitations and magic links comes from a setting (`SITE_URL`), not from `Host` or `X-Forwarded-Host`. Otherwise an attacker requests a password reset for the victim with their own header, and the link with the token leads to their domain.
- **How to check:**
  - Agent: `req.headers.host`, `req.get('host')`, `headers().get('host')` or `get('origin')` next to `redirectTo`/`emailRedirectTo`; FastAPI `request.base_url` or `url_for` in emails; Django `build_absolute_uri` with `ALLOWED_HOSTS = ['*']`; `x-forwarded-host`.
  - Staging: a password reset for your own test account with the header `X-Forwarded-Host: evil.example` → the link in the email leads to your domain.
- **How to fix:** `SITE_URL` from an environment variable; Django — an `ALLOWED_HOSTS` list; Starlette/FastAPI — `TrustedHostMiddleware(allowed_hosts=[...])`; Supabase — Site URL and a narrow Redirect URLs list (the person).
- **Source:** ACS: testing-for-host-header-injection, performing-web-cache-poisoning-attack.

### П19 · Responses do not reveal whether an email is registered · средне · n/a with Telegram login
- **Must be:** login, sign-up and password reset respond the same way (text and response code) for an existing and a non-existent email: «если такая почта есть, мы отправили письмо».
- **How to check:**
  - Agent: texts «User not found», «Email already registered», «Пользователь не найден»; different codes 404 and 401 on login.
  - Supabase `signUp` on a taken email tries not to reveal it — do not add your own «email taken» check on top of it.
  - Staging: password reset for an existing and a made-up email → the same response.
- **How to fix:** one message for both cases, the only difference is in the email sent to that address; plus the Л1 limits.
- **Source:** ACS: testing-api-authentication-weaknesses; [Supabase: signUp](https://supabase.com/docs/reference/javascript/auth-signup).

### П20 · Your own two-factor check cannot be bypassed · высоко · if 2FA is built in the project
- **Must be:** complements the second factor for admins (П6) and for users (П26).
  - Until the code is entered, the server lets you into no page and no API.
  - Per code — no more than 5 attempts and a short lifetime; you cannot send many codes in one request or in parallel.
  - Backup codes are stored as a hash and are single-use. 2FA can be turned off only with the password or a code.
- **How to check:**
  - Agent: a «2FA passed» flag in a cookie or `localStorage` that the browser sets; the full session is issued right after the password; in Supabase the server code and RLS do not look at `aal`.
  - Staging: after the password, without entering the code, open `/dashboard` and the API directly → refusal; 10 wrong codes → block.
- **How to fix:**
  - Before the second step — a «half-session» without access to data; the attempt counter is decremented atomically (О8).
  - Supabase: `supabase.auth.mfa.getAuthenticatorAssuranceLevel()` and a restrictive (`as restrictive`) RLS policy `(select auth.jwt()->>'aal') = 'aal2'` on important tables.
- **Source:** ACS: testing-for-business-logic-vulnerabilities, exploiting-race-condition-vulnerabilities, performing-graphql-security-assessment; [Supabase MFA](https://supabase.com/docs/guides/auth/auth-mfa).

### П21 · Changing email, password and 2FA — with re-verification and an email · высоко
- **Must be:** changing the email, password, 2FA, payout details and deleting the account require a fresh login or the current password — a stolen cookie does not let anyone take the account for good. The new email is confirmed by an email; a notification «это были не вы?» goes to the old one.
- **How to check:**
  - Agent: email and password change handlers (`updateUser`, `change_email`, `set_password`) without a current password check and without an email to the old address.
  - The person, Supabase: in the Email provider settings «Secure email change» is on (confirmation from both addresses). In the password settings — «Require reauthentication when changing password» or «Require current password when changing password».
  - Staging: with only the cookie, change the email → refused without the password.
- **How to fix:** login provider settings. In your own code — a `last_reauth_at` field and the rule «no older than 5–10 minutes» before a dangerous action; an email to the old address.
- **Source:** ACS: testing-for-business-logic-vulnerabilities, performing-csrf-attack-simulation, hunting-saas-sso-token-abuse; [Supabase: password security](https://supabase.com/docs/guides/auth/password-security).

### П22 · Teams and organizations: no way into someone else's · критично · if there are teams or workspaces
- **Must be:**
  - The current organization is determined on the server from the session and the membership in the database, not from `X-Org-Id`, a parameter or the request body.
  - An invitation is single-use, has a lifetime and is bound to the invitee's email. You cannot grant a role higher than your own.
  - Removal from a team and role demotion take effect immediately.
- **How to check:**
  - Agent: `org_id`, `team_id`, `workspace_id` from `req.body`, `searchParams` or headers without a membership check; RLS by `org_id` without a membership table; the role only in the JWT (custom claims live until the token is refreshed).
  - Staging: A substitutes organization B's `org_id` → 403; accepting an invitation issued to another email → refusal; an admin makes themselves the owner → refusal.
- **How to fix:** one server function «current organization» with a membership check; RLS via `exists (select 1 from members where …)`. Invitation: a random token, a hash in the database, a 7-day lifetime, an email match. Check the role against the database, not the token.
- **Source:** ACS: testing-for-broken-access-control, testing-for-business-logic-vulnerabilities, exploiting-broken-function-level-authorization.

### П23 · The API returns only the fields the screen needs · высоко
- **Must be:** API responses and page data contain no other people's emails, phone numbers, hashes and internal flags just because they are in the object.
- **How to check:**
  - Agent, Supabase: `select('*')` or `.select()` on tables with personal columns. RLS restricts rows, not columns: a public `profiles` with an `email` column gives it to everyone.
  - Express — `res.json(user)`; FastAPI — routes without `response_model`; Prisma — `findMany`/`findUnique` without `select`; DRF — `fields = '__all__'`; Next.js — the whole user object in a client component.
  - Staging: DevTools → Network — whether the response has fields that are not on the screen.
- **How to fix:**
  - An explicit list of fields: FastAPI `response_model=UserPublic`, Prisma `select`.
  - Supabase: public data — in a separate table or view. Column privileges also work, but first you need `revoke select` on the whole table, then `grant select (id, name, …)`, otherwise the column restriction has no effect.
- **Source:** ACS: exploiting-excessive-data-exposure-in-api, detecting-broken-object-property-level-authorization, testing-for-sensitive-data-exposure; [Supabase: column privileges](https://supabase.com/docs/guides/database/postgres/column-level-security).

### П24 · API keys the product issues to users are stored like passwords and have a spending cap · высоко · if there is an API for customers
- **Must be:**
  - The key is random, from 32 bytes, with a product prefix (`myapp_live_…`) so that secret scanners recognize it.
  - The key is shown once; the database stores the SHA-256 hash and the last 4 characters.
  - The key has permissions, a lifetime, a «последнее использование» mark, revocation and its own request limit (Л2). It is sent in a header, not in the URL (К11).
  - The key spends money — it has a **spending cap** per day or month: a leaked key will burn the whole balance even within the request limit.
- **How to check:** agent: a keys table with a plain-key column; a key from `uuid` or `Math.random`; key lookup by plain-text comparison; the key charges the shared balance without its own cap (a request limit, the remaining balance and a revoke button do not count as a cap).
- **How to fix:** `crypto.randomBytes(32).toString('base64url')` or `secrets.token_urlsafe(32)`; store `sha256(ключ)` in the database, look up by hash; «отозвать» and «перевыпустить» buttons. The cap — in the key's row, checked by the same operation as the charge (О8); once it is reached — refusal and an email to the key's owner.
- **Source:** ACS: implementing-api-key-security-controls.

### П25 · The user sees their sign-ins and can log out on all devices · средне
- **Must be:** an email about a login from a new device or a new country; a list of active sessions and a «выйти на всех устройствах» button; admins have a short session — hours, not weeks.
- **How to check:** agent: whether sessions are tracked with the device and there is an email about a new login; in Supabase «выйти везде» calls `signOut({ scope: 'global' })`.
- **How to fix:** a sessions table (device, IP, time) and an email on a new device, or the login provider's ready-made session list, if it has one.
- **Source:** ACS: detecting-anomalous-authentication-patterns, hunting-credential-stuffing-attacks, hunting-saas-sso-token-abuse, detecting-oauth-token-theft.

### П26 · Users have a passkey or an authenticator app · средне · n/a with Telegram login
- **Must be:** a second factor or a passkey is available to everyone, not only to admins (П6). SMS is the weakest option. A phishing proxy site will trick out the password and the code from SMS or an app, but not a passkey.
- **How to check:**
  - Agent: whether there is MFA or a passkey for regular users.
  - If WebAuthn is hand-written: RP ID and origin are checked; the challenge is single-use, with a short lifetime; user verification is checked; recovery is no weaker than login.
- **How to fix:**
  - With the provider's tools: Supabase Auth has TOTP and phone, passkey — in beta (since May 2026); passkey is also in Clerk, Auth0, Better Auth (passkey plugin).
  - Own code: `@simplewebauthn/server` (Node), `webauthn` or `fido2` (Python).
- **Source:** ACS: implementing-passwordless-authentication-with-fido2, implementing-hardware-security-key-authentication, performing-initial-access-with-evilginx3; [Supabase MFA](https://supabase.com/docs/guides/auth/auth-mfa), [Supabase passkeys](https://supabase.com/docs/guides/auth/passkeys).

### П27 · Company login through SAML is verified by a library · критично · n/a without SAML
- **Must be:** no hand-written SAML verification. A maintained library checks the signature of the assertion itself (not only of the response), `Audience`, the `NotOnOrAfter` expiry and `InResponseTo`. XML is parsed without external entities (В11).
- **How to check:** agent: manual parsing of `SAMLResponse` with `xml2js`, `lxml`, `xml.etree`; outdated SAML library versions in the lock file.
- **How to fix:** a current version of `python3-saml` or `@node-saml/node-saml`; or SAML at the login provider (Supabase SSO, Auth0, WorkOS).
- **Source:** ACS: implementing-saml-sso-with-okta, testing-for-xml-injection-vulnerabilities.

### П28 · WebSocket and realtime: login and permissions on every message · высоко · if there is a chat or live updates
- **Must be:**
  - Login is checked on connect: a token in the first message or a cookie, not only in the URL (URLs get written to logs). The server checks `Origin`, otherwise a foreign site will open a connection with the victim's cookies.
  - Permissions are checked on every action and room subscription; after logout the connection is dropped; there are limits on message size and rate; only `wss://`.
- **How to check:**
  - Agent: Socket.IO — `io.on('connection'` without a token check, `socket.join(roomId)` without a membership check (this is IDOR, П2); `ws` without a `req.headers.origin` check; no `maxHttpBufferSize`.
  - Supabase: `supabase.channel(` with personal data without `config: { private: true }`. Pusher and Ably: the channel authorization endpoint does not check membership.
  - Staging: A subscribes to B's channel → refusal; connecting with `Origin: https://evil.example` → refusal.
- **How to fix:** `io.use(...)` with a token check and a membership check in every handler. Supabase: private channels with RLS policies on `realtime.messages` and «Allow public access» turned off in the Realtime settings; Postgres Changes obey the table's RLS (Б1).
- **Source:** ACS: exploiting-websocket-vulnerabilities, testing-websocket-api-security; [Supabase Realtime Authorization](https://supabase.com/docs/guides/realtime/authorization).

### П29 · A restriction really restricts: it has refused at least once in a test · высоко
- **Must be:** every important restriction (permissions, plan, expiry, limit, country) has a test where it refused. A restriction that reads a non-existent field or swallows an error looks correct in the code, but lets everyone in and stays silent.
- **How to check:** agent:
  - Restriction conditions with a fallback value: `getattr(user, "поле", None)`, `.get("поле")`, `user?.поле`, `(user as any).поле`. Compare the field name with the model or the database schema; no such field — ✗.
  - A check error lets the request through: `except: return True`, `catch { next() }` — ✗. With a rate limit this is sometimes deliberate (the store went down) — then an alert is needed.
  - There is no refusal test, but the restriction works — a note, not ✗.
- **How to fix:** read the field directly so that a typo fails with an error; a check failure = refusal; two tests for every restriction: whoever is not allowed — refusal, whoever is allowed — passes. Check the test itself too: remove the restriction — the test must fail.
- **Source:** Р.
