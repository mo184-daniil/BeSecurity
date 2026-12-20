# 8. Limits and bots (Л1–Л3)

> Always needed. Current as of 04.12.2026. Contents — [INDEX.md](INDEX.md).

### Л1 · Rate limit on sign-in, sign-up, reset and emails · высоко
- **Must be:** a limit on sign-in, sign-up, password reset, sending emails and SMS. Failed sign-ins are written to the log, after N errors sign-in slows down or asks for a captcha (formerly П14).
  - The IP for the limit is taken from the header that your proxy or hosting sets, not from any `X-Forwarded-For`. Otherwise a bot puts a new address into every request.
  - The counter is kept both per account (email in lower case, without spaces) and per IP. `/login`, `/login/` and `/LOGIN` count as one address.
- **How to check:** agent: where the limit and the log are. Staging: 30 quick requests in a row → then 429; five wrong passwords in a row → a delay or a captcha.
  - The agent looks for `x-forwarded-for`, `x-real-ip`, `cf-connecting-ip`, `req.ip`, `trust proxy`, `request.client.host`, `get_remote_address`, `forwarded_allow_ips`.
  - ✗ if the server is reachable directly and at the same time: Express `app.set('trust proxy', true)` (the leftmost, spoofable address is taken); uvicorn `--forwarded-allow-ips="*"`; `x-forwarded-for.split(',')[0]` outside Vercel and Cloudflare.
  - Staging: 30 failed sign-ins with different `X-Forwarded-For` → the block kicks in anyway.
- **How to fix:** a limit per IP and per account (at the sign-in provider or in middleware with a counter store), failed attempts written to the log without the password.
  - Express: `trust proxy` = the number of proxies in front of the app (`1`). Vercel: `ipAddress(request)` from `@vercel/functions`.
  - Cloudflare: `CF-Connecting-IP`, if the server is closed to direct requests. uvicorn: `--forwarded-allow-ips` with your proxy's address.
- **Source:** 20·5, 27·12, 27·8, Р; ACS: performing-api-rate-limiting-bypass, implementing-api-rate-limiting-and-throttling; [Vercel: ipAddress](https://vercel.com/changelog/new-utilities-to-work-with-vercel-functions).

### Л2 · Limit on expensive features · высоко
- **Must be:** a limit on AI, rendering, transcription — per user and per IP. The counter is not kept in the memory of a single process (Redis, database) if there are several processes or the hosting is serverless.
- **How to check:** agent: where the limit is and where the counter is. The question «что будет, если бот вызовет это 10 000 раз?»
- **How to fix:** a counter in Redis or the database, a 429 refusal above the limit, an overall cap at the provider (К9).
- **Source:** Р, Df4CPo4sQCc.

### Л3 · A slow or heavy client does not stall everyone else · высоко · if the server downloads from links, processes files or waits a long time for a third-party service
- **Must be:**
  - A download from a link has an **overall deadline**, not just a timeout. A regular timeout counts the pause between bytes: a server that sends one byte at a time holds the connection as long as it likes.
  - Downloading, processing and waiting for a third-party response are in separate queues, each with a per-person limit. Otherwise a couple of slow links take up all the workers, and the site stalls for everyone.
  - Unusable files count too: no money is charged for them, but the server does work on them.
- **How to check:**
  - Agent, deadline: `requests.get(`, `httpx`, `urllib.request.urlopen` with only a `timeout=` and no overall deadline.
  - Agent, queues: one `ThreadPoolExecutor`, semaphore or queue for downloading, processing and waiting for a third-party response; plain `requests` inside `async def`; no limit on concurrent tasks per person.
  - Agent, unusable files: trace the error branch. The file did not fit → the reservation was returned → the counter of unusable files did not grow (or there is none) — ✗: a hundred broken files in a row cost the client nothing, while the server downloads and decodes them.
  - Staging or localhost: a stub server sends a byte every half second → the download was cut off at the deadline; while two such downloads are running, the other requests respond as usual.
- **How to fix:**
  - The deadline covers the whole download, headers included: Python — `async with asyncio.timeout(60)` around `httpx.AsyncClient` (3.11+), in regular code — a separate process with a deadline; Node — `fetch(url, { signal: AbortSignal.timeout(60000) })`; curl — `--max-time 60`.
  - A separate pool for each kind of work, 1–2 downloads per person. Unusable files — for example, up to 30 per hour, then 429.
- **Source:** Р — measured on our own stub on 15.12.2026: `urllib`, `requests` and `httpx` with `timeout=1` downloaded one byte at a time for 5,5 s without an error; [Requests: timeouts](https://requests.readthedocs.io/en/latest/user/quickstart/#timeouts).
