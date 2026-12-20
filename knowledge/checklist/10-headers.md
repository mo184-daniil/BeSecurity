# 10. HTTPS, headers, cookies, CORS, cache, TLS (З1–З10)

> Always needed. Script: `python <набор>/scripts/check_site.py <домен>`; for a Telegram Mini App — with the `--miniapp` flag. The script checks З1–З4, З6–З10 (З8 — only what is visible without login); manual `curl` is not needed. Current as of 04.12.2026. Table of contents — [INDEX.md](INDEX.md).

### З1 · HTTPS enforced, HSTS · высоко
- **Must be:** `http://` → 301 or 308 to `https://`, the HSTS header is on with `max-age` of at least half a year (15768000 seconds, the MDN HTTP Observatory threshold). `max-age=0` turns HSTS off.
- **How to check:** script (checks both HSTS and the redirect from http; term under half a year — «!», missing or `max-age=0` — ✗). Only for the person, the agent does not run it: `curl.exe -sI http://<домен>` → `Location: https://…`.
- **How to fix:** turn on the redirect to HTTPS at the hosting or in the proxy; the header `Strict-Transport-Security: max-age=63072000; includeSubDomains`.
- **Source:** 9·1, 27·4.

### З2 · Security headers · средне
- **Must be:** HSTS, `X-Content-Type-Options: nosniff`, protection against embedding in a frame, `Referrer-Policy`.
  - **Regular site:** `Content-Security-Policy: frame-ancestors 'self'` (or `'none'`) or `X-Frame-Options`.
  - **Telegram Mini App — an exception:** Telegram Web opens the Mini App in a frame, and with `X-Frame-Options: DENY/SAMEORIGIN` or `frame-ancestors 'none'` the app will be blank. You need `Content-Security-Policy: frame-ancestors https://web.telegram.org` and **no** `X-Frame-Options` at all (ТГ7). Telegram has no official text on this, only bug reports — check by hand in web.telegram.org.
  - **Optional:** `Permissions-Policy` turns off the camera, microphone and geolocation if they are not needed. `Cross-Origin-Opener-Policy: same-origin` protects your window from being controlled from someone else's tab; if there is a popup window for login via Google or for payment — `same-origin-allow-popups`.
- **How to check:** script (with `--miniapp` for a Mini App). MDN HTTP Observatory — grade not lower than B, the goal is A.
- **How to fix:** headers in `next.config` (`headers()`), `vercel.json`, middleware or nginx.
- **Source:** 27·14, Р; ACS: performing-security-headers-audit, performing-clickjacking-attack-test.

### З3 · CSP with `script-src` · средне
- **Must be:** Content-Security-Policy with `script-src`, if possible without `unsafe-inline`. It is a safety net against XSS: according to a Veracode report, AI code does not protect against XSS in 86% of test tasks.
  - `script-src` has no `'unsafe-eval'`, `*`, `https:`, `data:` and no public CDNs (`cdn.jsdelivr.net`, `unpkg.com`, `cdnjs.cloudflare.com`, `ajax.googleapis.com`). Any package or old library can be loaded from them, and the CSP stops protecting.
  - There is `object-src 'none'` and `base-uri 'self'`. The best option — nonce and `'strict-dynamic'`.
- **How to check:** script (the home page CSP header: is there `script-src` or `default-src`, is there no bare `'unsafe-inline'`). Deeper — MDN HTTP Observatory, the CSP section. Agent: where the CSP is set (`next.config`, middleware, `vercel.json`, nginx) and whether it has values from the list above.
- **How to fix:** start with `Content-Security-Policy-Report-Only`, see what breaks, then turn it on; for Next.js — nonce in middleware. The browser does not enforce the observation mode (Report-Only): while the header is only that one, З3 is «закрыто частично» — the script writes exactly that. Closed — when the same policy is in `Content-Security-Policy`.
- **Source:** 27·14, 27·7, Р; ACS: performing-content-security-policy-bypass, performing-security-headers-audit.

### З4 · Login cookie flags · средне
- **Must be:** the login cookie has `Secure` and `SameSite=Lax` or `Strict`; `HttpOnly` — where the server holds the session.
  - **Supabase SSR caveat:** the Supabase documentation says directly that `HttpOnly` is not required for its cookies — JS needs access to the token. Then the protection is CSP and the absence of XSS (З3, В3).
  - **Mini App:** in the Telegram Web frame cookies may not be saved at all — session via a header (ТГ8).
- **How to check:** script — flags of the cookies that the home page sets without login. The agent checks the login cookie in the code: where it is set and with what parameters (`cookies().set`, `res.cookie`, login library settings). For the person — DevTools → Application → Cookies after login, only if it is not visible from the code.
- **How to fix:** set the flags when setting the cookie (or in the login library settings).
- **Source:** 27·15, Р.

### З5 · CSRF protection · средне
- **Must be:** forms and requests that change data have `SameSite` plus an `Origin` check or a CSRF token. If the session is passed in a header, not a cookie (Mini App), CSRF usually does not apply.
  - GET never changes data.
  - JSON routes require `Content-Type: application/json` and reject `text/plain` and forms. Otherwise a plain HTML form from someone else's site will send "almost JSON".
  - Next.js Server Actions check `Origin` against the site address themselves. If there is your own proxy with a different domain in front of the app, the proxy domain must be added to `serverActions.allowedOrigins` (in Next.js 15 — inside `experimental`).
- **How to check:** agent: `app.get(` or `export async function GET` with a write to the database; `express.text()` or `JSON.parse(await req.text())` without a `Content-Type` check.
- **How to fix:** check the `Origin` header on requests that change data, or a CSRF token from the framework; changes — only via POST, PUT, PATCH, DELETE.
- **Source:** 9·5, 27·16; ACS: performing-csrf-attack-simulation; [Next.js: serverActions](https://nextjs.org/docs/app/api-reference/config/next-config-js/serverActions).

### З6 · CORS does not reflect any `Origin` with credentials · высоко
- **Must be:** only your own domains are allowed. Dangerous: the response echoes any `Origin` together with `Access-Control-Allow-Credentials: true`. `*` without cookies is often not a hole (this is how the Supabase REST API works).
  - `Origin` is checked against the list by exact match.
  - Typical mistakes: `origin.endsWith('example.com')` lets `evilexample.com` through; `startsWith('https://example.com')` lets `https://example.com.evil.net` through; a regex without escaping the dot and without `^…$`.
  - Do not allow `null`, all of `*.vercel.app` or `*.netlify.app`: anyone can host there.
- **How to check:** script — a request with `Origin: https://evil.example` to the home page, `/api/` and the addresses from `--api /api/<роут>` (up to three). Agent: CORS settings in the code (`cors(`, `Access-Control-Allow-Origin`, `headers()` in `next.config`, route wrappers); `endsWith`, `includes`, `startsWith`, `RegExp` near `origin`; `'null'` in the list.
- **How to fix:** a list of allowed domains instead of reflecting `Origin`.
- **Source:** 20·12, 27·13, Р; ACS: testing-cors-misconfiguration.

### З7 · (optional) The server does not name itself · низко
- **Must be:** no `Server: uvicorn/express/gunicorn` and no `X-Powered-By`. This is camouflage, not protection: do it if it is cheap.
- **How to check:** script.
- **How to fix:** Express — `app.disable('x-powered-by')`; Next.js — `poweredByHeader: false`; uvicorn — `--no-server-header`.
- **Source:** Р.

### З8 · The CDN does not cache personal pages and the API · высоко
- **Must be:**
  - Responses with user data and responses with `Set-Cookie` go out with `Cache-Control: private, no-store`.
  - "Cache everything" rules (Cloudflare Cache Rules, Page Rules) exclude `/api`, `/account`, `/dashboard`.
  - An address like `/account/x.css` does not put a personal page into the cache. Otherwise the victim opens such a link, and the CDN serves their page to everyone (cache deception, «обман кэша»).
- **How to check:**
  - Script — the `[З8]` line (a response with a cookie that is allowed to be cached; HTML at an address with `.css` from the cache).
  - Agent: Next.js `export const dynamic = 'force-static'`, `revalidate`, `s-maxage` on pages behind login; `fetch(..., { cache: 'force-cache' })` with user data; `Cache-Control: public` on the API.
  - The person: Cloudflare → Caching → Cache Rules. On staging under a test account open `/account/несуществующее.css`, then the same in an incognito window → no personal data; `CF-Cache-Status: HIT` on a personal page — ✗.
- **How to fix:** `Cache-Control: private, no-store` on everything that depends on the session; the CDN rule «Bypass cache» for `/api/*` and `/account/*`; do not cache by extension on dynamic paths.
- **Source:** ACS: performing-web-cache-deception-attack, performing-web-cache-poisoning-attack.

### З9 · TLS: the certificate renews itself, old versions are off · средне
- **Must be:** the certificate renews automatically, more than 14 days remain until it expires; TLS 1.0 and 1.1 are off. Manual renewal is no longer an option. By the CA/Browser Forum decision (SC-081) a certificate lives no longer than 200 days from 15.03.2026, 100 days — from 15.03.2027, 47 days — from 15.03.2029. On Vercel, Netlify and similar, the hosting renews it.
- **How to check:**
  - Script — the `[З9]` line (how many days until the certificate expires). The script cannot honestly check old TLS versions: the local OpenSSL refuses them itself.
  - Own VPS: `systemctl list-timers | grep -i certbot`, `sudo certbot renew --dry-run`, `grep -R ssl_protocols /etc/nginx/`.
  - The person: SSL Labs or testssl.sh. Behind Cloudflare: SSL/TLS → Edge Certificates → Minimum TLS Version, the default there is 1.0.
- **How to fix:** certbot with a timer or Caddy; in nginx `ssl_protocols TLSv1.2 TLSv1.3;`, then `sudo nginx -t && sudo systemctl reload nginx` (if `nginx -t` gave an error — do not reload); in Cloudflare — Minimum TLS Version 1.2.
- **Source:** ACS: performing-ssl-certificate-lifecycle-management, configuring-tls-1-3-for-secure-communications, performing-ssl-tls-security-assessment; [Cloudflare: Minimum TLS](https://developers.cloudflare.com/ssl/edge-certificates/additional-options/minimum-tls/), [DigiCert on SC-081 lifetimes](https://www.digicert.com/blog/tls-certificate-lifetimes-will-officially-reduce-to-47-days).

### З10 · Third-party scripts under control · высоко
- **Must be:**
  - Every external `<script src>` comes from a live domain. An expired domain of an old widget or CDN can be bought cheaply, and its code runs for all your users.
  - No known compromised CDNs: `polyfill.io` changed owner in 2024 and served malicious code.
  - Scripts from public CDNs are included with `integrity` (SRI) and `crossorigin`. On login and payment pages — a minimum of third-party code; no `http://` resources on an HTTPS page.
- **How to check:** script — the `[З10]` line (external scripts of the home page: a non-existent domain, a known bad one, no `integrity`). Agent: `<script src="https://` and `next/script` in `layout.tsx`, `_document`, `index.html`; analytics and chats on `/login` and `/checkout`. The person: DevTools → Network.
- **How to fix:** remove dead scripts; libraries — into your own build via npm instead of a CDN; where the file does not change — SRI (`integrity="sha384-…"`); remove `polyfill.io`.
- **Source:** ACS: exploiting-broken-link-hijacking, performing-content-security-policy-bypass.
