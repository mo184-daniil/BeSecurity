# 10. HTTPS, заголовки, cookies, CORS (З1–З7)

> Нужна всегда. Скрипт: `python <набор>/scripts/check_site.py <домен>`; для Telegram Mini App — с флагом `--miniapp`. Скрипт смотрит З1–З4, З6, З7; ручные `curl` не нужны. Актуально на 03.12.2026. Оглавление — [INDEX.md](INDEX.md).

### З1 · HTTPS принудительно, HSTS · высоко
- **Должно быть:** `http://` → 301 или 308 на `https://`, включён заголовок HSTS со сроком `max-age` не меньше полугода (15768000 секунд, порог MDN HTTP Observatory). `max-age=0` выключает HSTS.
- **Как проверить:** скрипт (смотрит и HSTS, и переход с http; срок меньше полугода — «!», нет или `max-age=0` — ✗). Только для человека, агент не запускает: `curl.exe -sI http://<домен>` → `Location: https://…`.
- **Как исправить:** включить переадресацию на HTTPS у хостинга или в прокси; заголовок `Strict-Transport-Security: max-age=63072000; includeSubDomains`.
- **Источник:** 9·1, 27·4.

### З2 · Защитные заголовки · средне
- **Должно быть:** HSTS, `X-Content-Type-Options: nosniff`, защита от встраивания во фрейм, `Referrer-Policy`.
  - **Обычный сайт:** `Content-Security-Policy: frame-ancestors 'self'` (или `'none'`) либо `X-Frame-Options`.
  - **Telegram Mini App — исключение:** Telegram Web открывает Mini App во фрейме, и с `X-Frame-Options: DENY/SAMEORIGIN` или `frame-ancestors 'none'` приложение будет пустым. Нужно `Content-Security-Policy: frame-ancestors https://web.telegram.org` и **никакого** `X-Frame-Options` (ТГ7). Официального текста у Telegram нет, только багрепорты — проверь руками в web.telegram.org.
- **Как проверить:** скрипт (с `--miniapp` для Mini App). MDN HTTP Observatory — оценка не ниже B, цель A.
- **Как исправить:** заголовки в `next.config` (`headers()`), `vercel.json`, middleware или nginx.
- **Источник:** 27·14, Р.

### З3 · CSP с `script-src` · средне
- **Должно быть:** Content-Security-Policy с `script-src`, по возможности без `unsafe-inline`. Это страховка от XSS: по отчёту Veracode, ИИ-код не защищает от XSS в 86% тестовых задач.
- **Как проверить:** скрипт (заголовок CSP главной: есть ли `script-src` или `default-src`, нет ли голого `'unsafe-inline'`). Глубже — MDN HTTP Observatory, раздел CSP. Агент: где задаётся CSP (`next.config`, middleware, `vercel.json`, nginx).
- **Как исправить:** начать с `Content-Security-Policy-Report-Only`, посмотреть, что ломается, потом включить; для Next.js — nonce в middleware. Режим наблюдения (Report-Only) браузер не применяет: пока заголовок только такой, З3 «закрыто частично» — скрипт так и пишет. Закрыто — когда та же политика стоит в `Content-Security-Policy`.
- **Источник:** 27·14, 27·7, Р.

### З4 · Флаги куки входа · средне
- **Должно быть:** кука входа с `Secure` и `SameSite=Lax` или `Strict`; `HttpOnly` — где сессию держит сервер.
  - **Оговорка Supabase SSR:** документация Supabase прямо пишет, что `HttpOnly` для его кук не обязателен — JS нужен доступ к токену. Тогда защита — CSP и отсутствие XSS (З3, В3).
  - **Mini App:** во фрейме Telegram Web куки могут не сохраняться вовсе — сессия заголовком (ТГ8).
- **Как проверить:** скрипт — флаги кук, которые главная ставит без входа. Куку входа агент смотрит по коду: где она ставится и с какими параметрами (`cookies().set`, `res.cookie`, настройки библиотеки входа). Человеку — DevTools → Application → Cookies после входа, только если по коду не видно.
- **Как исправить:** выставить флаги при установке куки (или в настройках библиотеки входа).
- **Источник:** 27·15, Р.

### З5 · Защита от CSRF · средне
- **Должно быть:** у форм и запросов, которые меняют данные, — `SameSite` плюс проверка `Origin` или CSRF-токен. Если сессия передаётся заголовком, а не кукой (Mini App), CSRF обычно не применим.
- **Как проверить:** агент.
- **Как исправить:** проверка заголовка `Origin` на изменяющих запросах или CSRF-токен из фреймворка.
- **Источник:** 9·5, 27·16.

### З6 · CORS не отражает любой `Origin` с credentials · высоко
- **Должно быть:** разрешены только свои домены. Опасно: ответ повторяет любой `Origin` вместе с `Access-Control-Allow-Credentials: true`. `*` без кук — часто не дыра (так устроен REST API Supabase).
- **Как проверить:** скрипт — запрос с `Origin: https://evil.example` к главной, `/api/` и адресам из `--api /api/<роут>` (до трёх). Агент: настройки CORS в коде (`cors(`, `Access-Control-Allow-Origin`, `headers()` в `next.config`, обёртки роутов).
- **Как исправить:** список разрешённых доменов вместо отражения `Origin`.
- **Источник:** 20·12, 27·13, Р.

### З7 · (по желанию) Сервер не называет себя · низко
- **Должно быть:** нет `Server: uvicorn/express/gunicorn` и `X-Powered-By`. Это маскировка, а не защита: делай, если дёшево.
- **Как проверить:** скрипт.
- **Как исправить:** Express — `app.disable('x-powered-by')`; Next.js — `poweredByHeader: false`; uvicorn — `--no-server-header`.
- **Источник:** Р.
