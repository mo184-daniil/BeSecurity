# 10. HTTPS, заголовки, cookies, CORS, кэш, TLS (З1–З10)

> Нужна всегда. Скрипт: `python <набор>/scripts/check_site.py <домен>`; для Telegram Mini App — с флагом `--miniapp`. Скрипт смотрит З1–З4, З6–З10 (З8 — только то, что видно без входа); ручные `curl` не нужны. Актуально на 04.12.2026. Оглавление — [INDEX.md](INDEX.md).

### З1 · HTTPS принудительно, HSTS · высоко
- **Должно быть:** `http://` → 301 или 308 на `https://`, включён заголовок HSTS со сроком `max-age` не меньше полугода (15768000 секунд, порог MDN HTTP Observatory). `max-age=0` выключает HSTS.
- **Как проверить:** скрипт (смотрит и HSTS, и переход с http; срок меньше полугода — «!», нет или `max-age=0` — ✗). Только для человека, агент не запускает: `curl.exe -sI http://<домен>` → `Location: https://…`.
- **Как исправить:** включить переадресацию на HTTPS у хостинга или в прокси; заголовок `Strict-Transport-Security: max-age=63072000; includeSubDomains`.
- **Источник:** 9·1, 27·4.

### З2 · Защитные заголовки · средне
- **Должно быть:** HSTS, `X-Content-Type-Options: nosniff`, защита от встраивания во фрейм, `Referrer-Policy`.
  - **Обычный сайт:** `Content-Security-Policy: frame-ancestors 'self'` (или `'none'`) либо `X-Frame-Options`.
  - **Telegram Mini App — исключение:** Telegram Web открывает Mini App во фрейме, и с `X-Frame-Options: DENY/SAMEORIGIN` или `frame-ancestors 'none'` приложение будет пустым. Нужно `Content-Security-Policy: frame-ancestors https://web.telegram.org` и **никакого** `X-Frame-Options` (ТГ7). Официального текста у Telegram нет, только багрепорты — проверь руками в web.telegram.org.
  - **По желанию:** `Permissions-Policy` выключает камеру, микрофон и геолокацию, если они не нужны. `Cross-Origin-Opener-Policy: same-origin` защищает от управления твоим окном из чужой вкладки; если есть всплывающее окно входа через Google или оплаты — `same-origin-allow-popups`.
- **Как проверить:** скрипт (с `--miniapp` для Mini App). MDN HTTP Observatory — оценка не ниже B, цель A.
- **Как исправить:** заголовки в `next.config` (`headers()`), `vercel.json`, middleware или nginx.
- **Источник:** 27·14, Р; ACS: performing-security-headers-audit, performing-clickjacking-attack-test.

### З3 · CSP с `script-src` · средне
- **Должно быть:** Content-Security-Policy с `script-src`, по возможности без `unsafe-inline`. Это страховка от XSS: по отчёту Veracode, ИИ-код не защищает от XSS в 86% тестовых задач.
  - В `script-src` нет `'unsafe-eval'`, `*`, `https:`, `data:` и общих CDN (`cdn.jsdelivr.net`, `unpkg.com`, `cdnjs.cloudflare.com`, `ajax.googleapis.com`). С них загружается любой пакет или старая библиотека, и CSP перестаёт защищать.
  - Есть `object-src 'none'` и `base-uri 'self'`. Лучший вариант — nonce и `'strict-dynamic'`.
- **Как проверить:** скрипт (заголовок CSP главной: есть ли `script-src` или `default-src`, нет ли голого `'unsafe-inline'`). Глубже — MDN HTTP Observatory, раздел CSP. Агент: где задаётся CSP (`next.config`, middleware, `vercel.json`, nginx) и нет ли в ней значений из списка выше.
- **Как исправить:** начать с `Content-Security-Policy-Report-Only`, посмотреть, что ломается, потом включить; для Next.js — nonce в middleware. Режим наблюдения (Report-Only) браузер не применяет: пока заголовок только такой, З3 «закрыто частично» — скрипт так и пишет. Закрыто — когда та же политика стоит в `Content-Security-Policy`.
- **Источник:** 27·14, 27·7, Р; ACS: performing-content-security-policy-bypass, performing-security-headers-audit.

### З4 · Флаги куки входа · средне
- **Должно быть:** кука входа с `Secure` и `SameSite=Lax` или `Strict`; `HttpOnly` — где сессию держит сервер.
  - **Оговорка Supabase SSR:** документация Supabase прямо пишет, что `HttpOnly` для его кук не обязателен — JS нужен доступ к токену. Тогда защита — CSP и отсутствие XSS (З3, В3).
  - **Mini App:** во фрейме Telegram Web куки могут не сохраняться вовсе — сессия заголовком (ТГ8).
- **Как проверить:** скрипт — флаги кук, которые главная ставит без входа. Куку входа агент смотрит по коду: где она ставится и с какими параметрами (`cookies().set`, `res.cookie`, настройки библиотеки входа). Человеку — DevTools → Application → Cookies после входа, только если по коду не видно.
- **Как исправить:** выставить флаги при установке куки (или в настройках библиотеки входа).
- **Источник:** 27·15, Р.

### З5 · Защита от CSRF · средне
- **Должно быть:** у форм и запросов, которые меняют данные, — `SameSite` плюс проверка `Origin` или CSRF-токен. Если сессия передаётся заголовком, а не кукой (Mini App), CSRF обычно не применим.
  - GET никогда не меняет данные.
  - JSON-роуты требуют `Content-Type: application/json` и отклоняют `text/plain` и формы. Иначе обычная HTML-форма с чужого сайта отправит «почти JSON».
  - Next.js Server Actions сами сверяют `Origin` с адресом сайта. Если перед приложением свой прокси с другим доменом, домен прокси нужно вписать в `serverActions.allowedOrigins` (в Next.js 15 — внутри `experimental`).
- **Как проверить:** агент: `app.get(` или `export async function GET` с записью в базу; `express.text()` или `JSON.parse(await req.text())` без проверки `Content-Type`.
- **Как исправить:** проверка заголовка `Origin` на изменяющих запросах или CSRF-токен из фреймворка; изменения — только через POST, PUT, PATCH, DELETE.
- **Источник:** 9·5, 27·16; ACS: performing-csrf-attack-simulation; [Next.js: serverActions](https://nextjs.org/docs/app/api-reference/config/next-config-js/serverActions).

### З6 · CORS не отражает любой `Origin` с credentials · высоко
- **Должно быть:** разрешены только свои домены. Опасно: ответ повторяет любой `Origin` вместе с `Access-Control-Allow-Credentials: true`. `*` без кук — часто не дыра (так устроен REST API Supabase).
  - `Origin` сверяется со списком точным совпадением.
  - Типичные ошибки: `origin.endsWith('example.com')` пропускает `evilexample.com`; `startsWith('https://example.com')` пропускает `https://example.com.evil.net`; регулярка без экранирования точки и без `^…$`.
  - Не разрешать `null`, все `*.vercel.app` или `*.netlify.app`: там может разместиться кто угодно.
- **Как проверить:** скрипт — запрос с `Origin: https://evil.example` к главной, `/api/` и адресам из `--api /api/<роут>` (до трёх). Агент: настройки CORS в коде (`cors(`, `Access-Control-Allow-Origin`, `headers()` в `next.config`, обёртки роутов); `endsWith`, `includes`, `startsWith`, `RegExp` рядом с `origin`; `'null'` в списке.
- **Как исправить:** список разрешённых доменов вместо отражения `Origin`.
- **Источник:** 20·12, 27·13, Р; ACS: testing-cors-misconfiguration.

### З7 · (по желанию) Сервер не называет себя · низко
- **Должно быть:** нет `Server: uvicorn/express/gunicorn` и `X-Powered-By`. Это маскировка, а не защита: делай, если дёшево.
- **Как проверить:** скрипт.
- **Как исправить:** Express — `app.disable('x-powered-by')`; Next.js — `poweredByHeader: false`; uvicorn — `--no-server-header`.
- **Источник:** Р.

### З8 · CDN не кэширует личные страницы и API · высоко
- **Должно быть:**
  - Ответы с данными пользователя и ответы с `Set-Cookie` идут с `Cache-Control: private, no-store`.
  - Правила «кэшировать всё» (Cloudflare Cache Rules, Page Rules) исключают `/api`, `/account`, `/dashboard`.
  - Адрес вида `/account/x.css` не кладёт личную страницу в кэш. Иначе жертва открывает такую ссылку, а CDN отдаёт её страницу всем («обман кэша»).
- **Как проверить:**
  - Скрипт — строка `[З8]` (ответ с кукой, который разрешено кэшировать; HTML по адресу с `.css` из кэша).
  - Агент: Next.js `export const dynamic = 'force-static'`, `revalidate`, `s-maxage` на страницах после входа; `fetch(..., { cache: 'force-cache' })` с данными пользователя; `Cache-Control: public` на API.
  - Человек: Cloudflare → Caching → Cache Rules. На staging под тестовым аккаунтом открыть `/account/несуществующее.css`, потом то же в окне инкогнито → личных данных нет; `CF-Cache-Status: HIT` на личной странице — ✗.
- **Как исправить:** `Cache-Control: private, no-store` на всё, что зависит от сессии; правило CDN «Bypass cache» для `/api/*` и `/account/*`; не кэшировать по расширению на динамических путях.
- **Источник:** ACS: performing-web-cache-deception-attack, performing-web-cache-poisoning-attack.

### З9 · TLS: сертификат продлевается сам, старые версии выключены · средне
- **Должно быть:** сертификат продлевается автоматически, до конца срока больше 14 дней; TLS 1.0 и 1.1 выключены. Ручное продление больше не вариант. По решению CA/Browser Forum (SC-081) сертификат живёт не дольше 200 дней с 15.03.2026, 100 дней — с 15.03.2027, 47 дней — с 15.03.2029. На Vercel, Netlify и подобных продлевает хостинг.
- **Как проверить:**
  - Скрипт — строка `[З9]` (сколько дней до конца сертификата). Старые версии TLS скрипт честно не проверит: локальный OpenSSL сам от них отказывается.
  - Свой VPS: `systemctl list-timers | grep -i certbot`, `sudo certbot renew --dry-run`, `grep -R ssl_protocols /etc/nginx/`.
  - Человек: SSL Labs или testssl.sh. За Cloudflare: SSL/TLS → Edge Certificates → Minimum TLS Version, по умолчанию там 1.0.
- **Как исправить:** certbot с таймером или Caddy; в nginx `ssl_protocols TLSv1.2 TLSv1.3;`, затем `sudo nginx -t && sudo systemctl reload nginx` (если `nginx -t` выдал ошибку — не перезагружать); в Cloudflare — Minimum TLS Version 1.2.
- **Источник:** ACS: performing-ssl-certificate-lifecycle-management, configuring-tls-1-3-for-secure-communications, performing-ssl-tls-security-assessment; [Cloudflare: Minimum TLS](https://developers.cloudflare.com/ssl/edge-certificates/additional-options/minimum-tls/), [DigiCert о сроках SC-081](https://www.digicert.com/blog/tls-certificate-lifetimes-will-officially-reduce-to-47-days).

### З10 · Сторонние скрипты под контролем · высоко
- **Должно быть:**
  - Каждый внешний `<script src>` идёт с живого домена. Истёкший домен старого виджета или CDN покупается дёшево, и его код выполняется у всех твоих пользователей.
  - Нет известных взломанных CDN: `polyfill.io` в 2024 году сменил владельца и раздавал вредоносный код.
  - Скрипты с общих CDN подключены с `integrity` (SRI) и `crossorigin`. На страницах входа и оплаты — минимум чужого кода; нет `http://` ресурсов на HTTPS-странице.
- **Как проверить:** скрипт — строка `[З10]` (внешние скрипты главной: несуществующий домен, известный плохой, нет `integrity`). Агент: `<script src="https://` и `next/script` в `layout.tsx`, `_document`, `index.html`; аналитика и чаты на `/login` и `/checkout`. Человек: DevTools → Network.
- **Как исправить:** убрать мёртвые скрипты; библиотеки — в свою сборку через npm вместо CDN; где файл не меняется — SRI (`integrity="sha384-…"`); `polyfill.io` удалить.
- **Источник:** ACS: exploiting-broken-link-hijacking, performing-content-security-policy-bypass.
