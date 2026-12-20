# Security checklist: index

> 245 items in 21 groups: 229 general ones (from 15 reels, research and the ACS skills library) and 16 for a Telegram bot and Mini App. Current as of 15.12.2026.
> One line per item here. The details — «Must be», «How to check», «How to fix», source — are in the group file.
> **For the agent:** do not read this file in full — it is for the person and for the case when there is no Python. Mark groups by the table «Which groups to open» in `skills/besecurity-audit/SKILL.md`, print the items of the groups you need with the script `python <набор>/scripts/items.py audit <номера>`, the IDs of the rest — `items.py ids <номера>`, one item — `items.py show <ID>`. Items where «By» is only `человек` or `staging` are not checked from the code: first look at the section «Before „?“» in `besecurity-audit` (settings files, script output), then «?»; do not open the group file for them.
> **Fast mode** (48 most common holes, only ✗ go into the report, does not catch everything) — [fast.md](fast.md): it is read instead of this file.

## How to read

- **ID** (Б1, К2, ТГ3…) — the report, the plan and the recheck refer to items by it. IDs do not change: merged items stay in the list marked «merged into …».
- **Severity:** «критично» — a hole gives away someone else's data, money or the whole server; «высоко» — a serious risk; «средне» — defense in depth; «низко» — optional.
- **By:** `скрипт` — a script from `scripts/` checks it (stage 0, no tokens); `агент` — the AI reads the code (stage 1); `человек` — open a settings page or a dashboard; `staging` — only by an active check on a test copy under the authorization file (stage 2).
- **Commands** run from the root of your project. `<набор>` is the BeSecurity folder: when installed as a plugin the agent knows the path itself, when installed by hand — `.claude` (or `.agents` for Codex). `curl` commands to the site in the items are **for the person only**: the agent goes over the live site with the single script `check_site.py` and runs no `curl` of its own. In PowerShell write `curl.exe`, not `curl`; where the command differs between bash and PowerShell, both are given.
- **Source** — labels: `12·N` — the reel «12 attacks» (Dga1zquI8H3), item N; `27·N` — «27 checks» (DfWhApnRzYh + Df4CPo4sQCc); `20·N` — «20 typical holes» (DcOvfg-qmzj); `9·N` — «9 questions» (Dbbe7ZGx78w); a reel code — the other reels; `Р` — research: incidents of 2025–2026, OWASP, platform documentation, the fact-check report. `ACS: <навык>` — an idea from the library [mukul975/Anthropic-Cybersecurity-Skills](https://github.com/mukul975/Anthropic-Cybersecurity-Skills) (Apache-2.0), retold in our own words and checked against the documentation, see [THIRD_PARTY.md](../../THIRD_PARTY.md). All reels are in [SOURCES.md](../../SOURCES.md), which items come from which reel — in [coverage.md](coverage.md).

## Groups

| No. | Group | File | Items | When n/a |
|---|---|---|---|---|
| 1 | Database | [01-database.md](01-database.md) | Б1–Б9 | no database of your own |
| 2 | Keys and secrets | [02-secrets.md](02-secrets.md) | К1–К16 | never |
| 3 | Login, sessions, permissions | [03-auth.md](03-auth.md) | П1–П29 | no login |
| 4 | Payments and business logic | [04-payments.md](04-payments.md) | О1–О23 | no payments |
| 5 | Input and injections | [05-input.md](05-input.md) | В1–В15 | never |
| 6 | AI features | [06-ai.md](06-ai.md) | И1–И18 | no AI calls |
| 7 | Files and uploads | [07-files.md](07-files.md) | Ф1–Ф4 | no uploads |
| 8 | Limits and bots | [08-limits.md](08-limits.md) | Л1–Л3 | never |
| 9 | Exposed addresses and service files | [09-exposed.md](09-exposed.md) | А1–А11 | never |
| 10 | HTTPS, headers, cookies, CORS, cache, TLS | [10-headers.md](10-headers.md) | З1–З10 | never |
| 11 | Dependencies and build | [11-deps.md](11-deps.md) | Д1–Д18 | never |
| 12 | Server (your own VPS) | [12-server.md](12-server.md) | С1–С17 | no VPS of your own |
| 13 | Backups, monitoring, response | [13-monitoring.md](13-monitoring.md) | М1–М20 | never |
| 14 | Checking by attacking yourself | [14-self-attack.md](14-self-attack.md) | Т1–Т5 | never |
| 15 | If your product is a Telegram bot / Mini App (optional) | [15-telegram.md](15-telegram.md) | ТГ1–ТГ16 | no bot |
| 16 | Domain and mail: forged emails, lookalikes, losing the domain | [16-domain-mail.md](16-domain-mail.md) | ДП1–ДП7 | no domain of your own |
| 17 | Abuse: account takeover, bonuses, stolen cards | [17-abuse.md](17-abuse.md) | ЗЛ1–ЗЛ8 | no sign-up, limits, trial period, payments or bonuses |
| 18 | Decoys: learn about a breach first (optional) | [18-decoys.md](18-decoys.md) | ЛВ1–ЛВ5 | optional |
| 19 | You yourself: phishing, session theft, mail | [19-owner.md](19-owner.md) | ВЛ1–ВЛ5 | never |
| 20 | Docker (optional) | [20-docker.md](20-docker.md) | Н1–Н6 | no `Dockerfile` and compose, or the hosting handles containers |
| 21 | Mobile app (optional) | [21-mobile.md](21-mobile.md) | МОБ1–МОБ3 | no mobile app |

## All items

### 1. Database

| ID | Item | Severity | By |
|---|---|---|---|
| Б1 | RLS on every table, policies make sense; Supabase emails are not in spam | критично | человек, агент |
| Б2 | A database request without login does not return other people's data | критично | агент, staging |
| Б3 | The user does not change money and permission columns themselves | критично | агент, staging |
| Б4 | File storage is private, links are signed with an expiry | высоко | человек, агент |
| Б5 | Firebase has no `if true` rules and no test mode | критично | агент, человек |
| Б6 | No database master key in the frontend | критично | агент |
| Б7 | `anon` permissions are granted only together with RLS, without `GRANT ALL` | высоко | агент |
| Б8 | Production database is separate from the test one, the AI agent has no production keys | высоко | человек |
| Б9 | Managed database: the connection is encrypted, network access is narrow (if the database is Supabase, Neon, Railway, Render, RDS) | средне | агент, человек |

### 2. Keys and secrets

| ID | Item | Severity | By |
|---|---|---|---|
| К1 | No keys in repository files | критично | скрипт |
| К2 | No keys and no `.env` in git history | критично | скрипт |
| К3 | The leaked key is first reissued, then history is cleaned | критично | человек |
| К4 | No secret keys in the browser | критично | скрипт, агент |
| К5 | Keys in environment variables, `.env*` in `.gitignore`; no other files with passwords in git | высоко | скрипт, агент |
| К6 | A key guard runs before every commit | средне | агент |
| К7 | GitHub does not let a push with a key through (where available) | средне | агент (`gh`), человек |
| К8 | On the hosting, secrets are marked as secret | средне | человек |
| К9 | A spending cap and an alert on every paid API | критично | человек |
| К10 | No passwords, tokens, keys or card numbers in logs | высоко | агент, человек |
| К11 | Tokens and keys are not passed in the URL | средне | агент |
| К12 | Dangerous keys are replaced on schedule once a quarter | низко | человек |
| К13 | Cloud account: root has no keys, the app has minimum rights (if there is an AWS, Google Cloud, Yandex Cloud etc. account) | высоко | человек |
| К14 | Service tokens are scoped down, have an expiry and are listed with their reissue address | высоко | агент, человек |
| К15 | Tokens, codes and keys come from a cryptographically secure generator | высоко | агент |
| К16 | Other people's keys and tokens in the database are encrypted (if the product stores other people's keys) | высоко | агент |

### 3. Login, sessions, permissions

| ID | Item | Severity | By |
|---|---|---|---|
| П1 | Every route, Server Action and function checks login itself | критично | агент |
| П2 | A request by ID checks the owner (IDOR) | критично | агент, staging |
| П3 | Lists and exports do not return other people's data; restricted content is not left in the open | критично | агент |
| П4 | The server decides permissions, not a button or `localStorage` | критично | агент |
| П5 | Sign-up and profile accept only allowed fields | критично | агент, staging |
| П6 | The admin panel is closed by login and a server-side role; admins have a second factor | критично | агент, staging |
| П7 | Passwords are stored as a hash (n/a when login is through Telegram) | критично | агент |
| П8 | Weak and leaked passwords are not accepted (n/a when login is through Telegram) | средне | агент |
| П9 | Email is confirmed (n/a when login is through Telegram) | средне | staging |
| П10 | Public forms are protected from bots, the captcha is single-use | средне | агент |
| П11 | Sessions expire, logout ends the session on the server | высоко | агент, staging |
| П12 | The login token is not in `localStorage` [спорно] | средне | агент |
| П13 | Password reset links are single-use (n/a when login is through Telegram) | средне | staging |
| П14 | — merged into Л1 | — | — |
| П15 | No test accounts with simple passwords | высоко | агент |
| П16 | The login token (JWT) is verified, not just read (n/a if there is no JWT) | критично | агент, staging |
| П17 | Login through Google, GitHub etc. does not let anyone hijack someone else's account (if there is login through OAuth) | критично | агент, staging, человек |
| П18 | Links in emails are built from your site's own address, not from a request header | высоко | агент, staging |
| П19 | Responses do not reveal whether an email is registered (n/a when login is through Telegram) | средне | агент, staging |
| П20 | Your own two-factor check cannot be bypassed (if 2FA is built into the project) | высоко | агент, staging |
| П21 | Changing email, password and 2FA — with re-verification and an email | высоко | агент, staging, человек |
| П22 | Teams and organizations: no way into someone else's (if there are teams or workspaces) | критично | агент, staging |
| П23 | The API returns only the fields the screen needs | высоко | агент, staging |
| П24 | API keys the product issues to users are stored like passwords and have a spending cap (if there is an API for clients) | высоко | агент |
| П25 | The user sees their sign-ins and can log out on all devices | средне | агент |
| П26 | Users have a passkey or an authenticator app (n/a when login is through Telegram) | средне | агент, человек |
| П27 | Company login through SAML is verified by a library (n/a without SAML) | критично | агент |
| П28 | WebSocket and realtime: login and permissions on every message (if there is a chat or live updates) | высоко | агент, staging |
| П29 | A restriction really restricts: it has refused at least once in a test | высоко | агент |

### 4. Payments and business logic

| ID | Item | Severity | By |
|---|---|---|---|
| О1 | The server calculates the price and the amount from its own catalog | критично | агент, staging |
| О2 | Quantity, amount and discount are checked against bounds | высоко | агент, staging |
| О3 | Only the server sets "paid" after verifying the payment | критично | агент, staging |
| О4 | The payment webhook verifies the signature against the raw body | критично | агент, staging |
| О5 | A repeat of the same event does not credit a second time | высоко | агент, staging |
| О6 | A promo code and a trial period cannot be applied twice | высоко | агент, staging |
| О7 | Payments in the app match the provider's dashboard, both ways | средне | человек |
| О8 | Balance, credits and limits are deducted in one operation | высоко | агент, staging |
| О9 | A refund, dispute and cancellation take away access and bonuses; what was spent becomes a debt | высоко | агент, staging |
| О10 | The payment confirmation is checked against the order: amount, currency, status | высоко | агент, staging |
| О11 | The payment ID from an unsigned webhook is verified by format and by the API response (ЮKassa) | критично | агент, staging |
| О12 | A test payment does not grant real goods | критично | агент, человек |
| О13 | Payment and crediting — one transaction, a failure is not lost | высоко | агент, staging |
| О14 | The order on the server decides what to grant and to whom, not a label from the browser | критично | агент, staging |
| О15 | Underpayment, a top-up payment and a different coin do not give the full goods (crypto, transfers) | высоко | агент |
| О16 | The payment journal survives deletion, migration and rollback | высоко | агент, staging |
| О17 | Refunds, payouts and manual credits — only the owner can make them | критично | агент, staging |
| О18 | A subscription lives by an end date on the server, event order does not matter (if there is a subscription) | высоко | агент, staging |
| О19 | A payment failure is visible to the owner right away | высоко | агент |
| О20 | The payment webhook withstands garbage and floods | средне | агент, staging |
| О21 | A double click and a repeated request do not charge twice — in your own API too | высоко | агент, staging |
| О22 | The server counts usage from what it actually did (if payment is by volume) | высоко | агент, staging |
| О23 | Card data does not pass through your server | критично | агент |

### 5. Input and injections

| ID | Item | Severity | By |
|---|---|---|---|
| В1 | SQL only with parameters or through an ORM | критично | агент, staging |
| В2 | All input is validated on the server with a schema | высоко | агент |
| В3 | User text is not output as raw HTML | высоко | агент, staging |
| В4 | The server does not follow a user's link into the internal network (SSRF) | высоко | агент |
| В5 | Errors go out without stack traces, debugging is off | средне | скрипт, агент |
| В6 | No open redirects | средне (во входе через OAuth — высоко) | агент, staging |
| В7 | No injections into MongoDB queries, Supabase filters and regexes | критично | агент, staging |
| В8 | Input does not get into commands or `eval` | критично | агент, staging |
| В9 | User text does not become a template (SSTI) | критично | агент, staging |
| В10 | Untrusted (outside) data is not unpacked with pickle or unsafe YAML | критично | агент |
| В11 | XML is parsed without external entities (XXE) (if you accept XML, SVG, DOCX, XLSX or SAML) | высоко | агент |
| В12 | `../` cannot get out of the folder | критично | агент, staging |
| В13 | Forms that send emails do not send spam and phishing in your name | высоко | агент, staging |
| В14 | No prototype pollution in JavaScript (n/a without JavaScript on the server) | высоко | агент |
| В15 | GraphQL is closed to brute force and heavy queries (if there is GraphQL) | высоко | скрипт, агент, staging |

### 6. AI features

| ID | Item | Severity | By |
|---|---|---|---|
| И1 | The model has no tools that write, delete or pay without confirmation | критично | агент |
| И2 | User input is separated from instructions | высоко | агент, staging |
| И3 | Files and pages for the model are untrusted input | высоко | агент, staging |
| И4 | The model's answer is sanitized before output | высоко | агент |
| И5 | Token and request limit per user | высоко | агент, человек |
| И6 | No secrets in the system prompt | высоко | агент |
| И7 | Personal data does not go to a foreign AI API without a legal basis | высоко | агент |
| И8 | The server sets the model, the answer limit and the system instructions | высоко | агент |
| И9 | The agent loop is limited in steps | высоко | агент |
| И10 | The model's answer does not carry data out through images and links (if the model reads someone else's text or someone else's data) | высоко | агент, staging |
| И11 | The model's answer is not executed as code, SQL or an address | высоко | агент |
| И12 | Tools take «who am I» from the session, arguments — by allowlist (if the tools read or change data) | критично | агент, staging |
| И13 | Document search (RAG) returns only the user's own documents (if users have their own documents) | критично | агент, staging |
| И14 | Someone else's text does not get into the shared knowledge base (if the knowledge base is shared) | высоко | агент |
| И15 | Before launch the AI feature was attacked with a tool | средне | staging |
| И16 | You can see AI spending and refusals | средне | агент, человек |
| И17 | Classifier on input and output (optional) | низко | агент |
| И18 | The product's MCP server is closed behind login (if the product exposes an MCP server) | высоко | агент, человек |

### 7. Files and uploads

| ID | Item | Severity | By |
|---|---|---|---|
| Ф1 | File type is checked by content | высоко | агент, staging |
| Ф2 | Size is limited on the server and in storage | средне | агент |
| Ф3 | The server picks the name, serving from a separate domain or as an attachment | средне | агент |
| Ф4 | An uploaded file is processed safely | высоко | агент |

### 8. Limits and bots

| ID | Item | Severity | By |
|---|---|---|---|
| Л1 | Rate limit on sign-in, sign-up, reset and emails; failed sign-ins are visible (formerly П14) | высоко | агент, staging |
| Л2 | Limit on expensive features, the counter is not in the memory of a single process | высоко | агент |
| Л3 | A slow or heavy client does not stall everyone else (if the server downloads from links, processes files or waits for someone else's service) | высоко | агент, staging |

### 9. Exposed addresses and service files

| ID | Item | Severity | By |
|---|---|---|---|
| А1 | `/.env` and its variants are not served | критично | скрипт |
| А2 | `/.git/*` and `/.gitmodules` are not served | критично | скрипт |
| А3 | No archives or dumps in the site root | критично | скрипт |
| А4 | The proxy cuts off dot addresses, except `/.well-known/` | средне | скрипт |
| А5 | API documentation is closed in production | средне | скрипт |
| А6 | Source maps are not lying in the open | низко | скрипт |
| А7 | Preview and staging copies are closed | средне | человек |
| А8 | There is a `security.txt` with `Contact:` and `Expires:` | низко | скрипт |
| А9 | No forgotten subdomains or dangling CNAMEs | высоко | скрипт, человек |
| А10 | The site does not respond to other domain names or the bare IP | средне | скрипт, человек |
| А11 | A server behind Cloudflare cannot be reached directly (if the site is behind Cloudflare) | высоко | человек |

### 10. HTTPS, headers, cookies, CORS, cache, TLS

| ID | Item | Severity | By |
|---|---|---|---|
| З1 | HTTPS enforced, HSTS | высоко | скрипт |
| З2 | Security headers; for a Mini App — its own frame rule | средне | скрипт |
| З3 | CSP with `script-src` | средне | скрипт |
| З4 | Login cookie `Secure`, `SameSite` (with caveats about HttpOnly) | средне | скрипт, агент |
| З5 | CSRF protection on forms that change data | средне | агент |
| З6 | CORS does not reflect an arbitrary `Origin` together with credentials | высоко | скрипт, агент |
| З7 | (optional) The server does not name itself | низко | скрипт |
| З8 | The CDN does not cache personal pages and the API | высоко | скрипт, агент |
| З9 | TLS: the certificate renews itself, old versions are off | средне | скрипт, человек |
| З10 | Third-party scripts under control | высоко | скрипт, агент |

### 11. Dependencies and build

| ID | Item | Severity | By |
|---|---|---|---|
| Д1 | No known critical and high; Dependabot alerts enabled | высоко | скрипт, агент (`gh`) |
| Д2 | Next.js and React — the latest patch of their branch | критично | агент |
| Д3 | (optional) Unneeded dependencies removed | низко | агент |
| Д4 | Packages suggested by AI exist and have no typos | высоко | агент, человек |
| Д5 | Lock file in git | средне | агент |
| Д6 | GitHub Actions pinned to the full SHA, without a dangerous `pull_request_target` | средне | агент |
| Д7 | — merged into Д1 | — | — |
| Д8 | Fresh package versions are installed with a delay | средне | агент |
| Д9 | Third-party skills, plugins and MCP read before installing | высоко | человек, агент |
| Д10 | The runtime still gets fixes | средне | агент, человек |
| Д11 | GITHUB_TOKEN has read-only permissions | высоко | агент |
| Д12 | Text from PRs and issues is not substituted into workflow commands | высоко | агент |
| Д13 | Your own runner (self-hosted) does not serve a public repository | критично | агент |
| Д14 | Production CI secrets — behind an environment, to the cloud — without permanent keys (if CI deploys) | средне | агент, человек |
| Д15 | SSH deploy from CI recognizes the server by its host key (if CI deploys over SSH) | высоко | агент |
| Д16 | The main branch cannot be rewritten | низко | агент (`gh`), человек |
| Д17 | Packages do not run their own code on install | высоко | агент |
| Д18 | Internal packages cannot be substituted from npm (if a monorepo or your own packages) | средне | агент |

### 12. Server (your own VPS)

| ID | Item | Severity | By |
|---|---|---|---|
| С1 | You know whether SSH is under attack: how many IPs tried to log in | средне | человек |
| С2 | App services do not run as root | критично | человек, агент |
| С3 | SSH by key only, root login by password is closed | критично | человек |
| С4 | Only the needed ports are open to the outside — over IPv4 and over IPv6 | высоко | человек |
| С5 | The hosting panel firewall matches the server firewall | средне | человек |
| С6 | Fail2Ban with the sshd rule, your IP in `ignoreip` | средне | человек |
| С7 | CrowdSec with a firewall bouncer | средне | человек |
| С8 | — removed from the checklist: Endlessh is «optional» in [server.md](../server.md) | — | — |
| С9 | Backup copies are made before changes and there is a rollback command | высоко | человек |
| С10 | Security updates install themselves, for third-party packages too | высоко | человек |
| С11 | A Lynis audit once a month | низко | человек |
| С12 | The server is not already hacked | высоко | человек |
| С13 | Only known keys in authorized_keys, the deploy key is restricted | высоко | человек |
| С14 | No quiet paths to root | высоко | человек |
| С15 | Databases, Redis and panels are not exposed to the outside and require a password | критично | человек, агент |
| С16 | (optional) Admin panels and SSH — only through a private network | средне | человек |
| С17 | Changes to important files are visible | низко | человек |

### 13. Backups, monitoring, response

| ID | Item | Severity | By |
|---|---|---|---|
| М1 | Automatic database backups enabled, restore tested | высоко | человек |
| М2 | Alerts on errors and spikes of 401, 403, 429 | средне | человек |
| М3 | — merged into Б1 | — | — |
| М4 | Checked: no bots among sign-ups in the first week | средне | человек |
| М5 | People's access is under control, 2FA everywhere via an app or a key, not SMS | высоко | человек |
| М6 | There is a plan for a leak and a breach ([incident.md](../incident.md)) | высоко | человек |
| М7 | Security bulletins for your stack are read once a month | средне | человек |
| М8 | The app writes a security event log | высоко | агент |
| М9 | Alarming events reach you right away | высоко | агент, человек |
| М10 | External monitoring: the site is alive, disk and CPU are watched | средне | человек |
| М11 | Logs are kept longer than the hosting keeps them | средне | агент, человек |
| М12 | Id enumeration, password guessing and mass reading are visible | средне | агент, staging |
| М13 | You find out about leaks of your emails and keys | низко | человек |
| М14 | A copy of the database, files and configs is stored outside the server and the hosting account | высоко | агент, человек |
| М15 | The backup cannot be deleted with the key that writes it | высоко | человек |
| М16 | Copies are encrypted, the password is stored separately, there are restore points from 1–3 months back | высоко | человек |
| М17 | A missed backup is visible, restore is tested | средне | человек |
| М18 | The service can be rebuilt from scratch | средне | человек |
| М19 | There are kill switches in case of an attack | высоко | агент, человек |
| М20 | A fire drill every six months | низко | человек |

### 14. Checking by attacking yourself

| ID | Item | Severity | By |
|---|---|---|---|
| Т1 | Full code audit, twice, with a report | высоко | агент |
| Т2 | Every fix is verified by a repeat check | высоко | агент |
| Т3 | Manual 12-point attack on staging | высоко | staging |
| Т4 | Passive check of the live site after every deploy | средне | скрипт |
| Т5 | Once a quarter — an AI pentester on staging | средне | staging |

### 15. If your product is a Telegram bot / Mini App (optional)

| ID | Item | Severity | By |
|---|---|---|---|
| ТГ1 | The server checks the `hash` from `initData`, `initDataUnsafe` decides nothing | критично | агент, staging |
| ТГ2 | `auth_date` is fresh, then your own short session | высоко | агент, staging |
| ТГ3 | The server checks the channel subscription via `getChatMember` | критично | агент, staging |
| ТГ4 | Content is served only by the API after the checks, files — via signed links | критично | агент, staging |
| ТГ5 | The webhook checks `secret_token`, is idempotent, the token is not in the URL | высоко | агент, staging |
| ТГ6 | The bot token is only on the server, there is a replacement plan | критично | скрипт, агент |
| ТГ7 | `frame-ancestors https://web.telegram.org`, without `X-Frame-Options` | средне | скрипт |
| ТГ8 | The Mini App session does not depend on cookies | средне | агент, человек |
| ТГ9 | Request limit per `user.id`, broadcasts are spread over time | средне | агент |
| ТГ10 | `initData` and tokens are not written to logs | высоко | агент |
| ТГ11 | The bot has a privacy policy | средне | человек |
| ТГ12 | Sign-in to the site via the bot with a `/start <токен>` link: single-use, short-lived, bound to the browser, with confirmation in the bot | высоко | агент, staging |
| ТГ13 | The `start` and `startapp` parameters do nothing by themselves | высоко | агент, staging |
| ТГ14 | Your Telegram account is protected: all your bots are managed through it | критично | человек |
| ТГ15 | The bot is monitored: alive and not hijacked | средне | агент, человек |
| ТГ16 | Look-alikes of the bot and the channel | средне | человек |

### 16. Domain and mail

| ID | Item | Severity | By |
|---|---|---|---|
| ДП1 | The domain has SPF and DMARC | высоко | скрипт, человек |
| ДП2 | Domains without mail explicitly forbid forging it (if the domain has no mail) | средне | скрипт |
| ДП3 | Emails are signed with your domain's DKIM | средне | человек |
| ДП4 | Lookalike domains and certificates in your name are watched | средне | человек |
| ДП5 | The CAA record lets in only your own certificate authorities | низко | скрипт |
| ДП6 | The domain is protected at the registrar and will not expire | высоко | скрипт, человек |
| ДП7 | You find out that the site was cloned for phishing | низко | агент, человек |

### 17. Abuse: account takeover, bonuses, stolen cards

| ID | Item | Severity | By |
|---|---|---|---|
| ЗЛ1 | Takeover of users' accounts is noticed and slowed down | высоко | агент, staging |
| ЗЛ2 | Disposable emails and «same person — new account» (if the free limit is given per account) | средне | агент, staging |
| ЗЛ3 | One trial period per person (if there is a trial period) | средне | агент, staging, человек |
| ЗЛ4 | Payments are not used to test stolen cards (if you accept cards) | высоко | агент, человек |
| ЗЛ5 | SMS do not pump up the bill (if you send SMS) | высоко | агент, человек |
| ЗЛ6 | Invitation bonuses are not gamed (if there is a referral program or bonuses) | средне | агент, staging |
| ЗЛ7 | Paid content is not downloaded in full (if you sell access to content or data) | средне | агент |
| ЗЛ8 | One paid account is not shared with everyone (if a subscription is for one person) | низко | агент |

### 18. Decoys (optional)

| ID | Item | Severity | By |
|---|---|---|---|
| ЛВ1 | A decoy key among the real secrets | средне | человек |
| ЛВ2 | A decoy row in the users database | средне | агент, человек |
| ЛВ3 | A decoy key inside the product | низко | агент, человек |
| ЛВ4 | A decoy document with the owner | низко | человек |
| ЛВ5 | A trap field in public forms | низко | агент, человек |

### 19. You yourself: phishing, session theft, mail

| ID | Item | Severity | By |
|---|---|---|---|
| ВЛ1 | Into dashboards — only from a bookmark and through a password manager | высоко | человек |
| ВЛ2 | For the main dashboards — a passkey or a physical key | высоко | человек |
| ВЛ3 | You do not enter other people's device codes and do not give rights to unknown apps | высоко | человек |
| ВЛ4 | There is no stealer on your computer | высоко | человек |
| ВЛ5 | Your email has no forwarding rules set by someone else | высоко | человек |

### 20. Docker (optional)

| ID | Item | Severity | By |
|---|---|---|---|
| Н1 | The container gets no keys to the server | критично | агент, человек |
| Н2 | The container's rights are cut down | средне | агент, человек |
| Н3 | Docker and runc without known container escapes | высоко | человек |
| Н4 | The Docker daemon is configured safely | высоко | человек |
| Н5 | No secrets in the image | критично | агент, человек |
| Н6 | The image is scanned, the base is fresh and has a version | средне | агент |

### 21. Mobile app (optional)

| ID | Item | Severity | By |
|---|---|---|---|
| МОБ1 | Tokens in secure storage, no secrets in the build | высоко | агент |
| МОБ2 | Links into the app (deep links) validate their parameters | средне | агент, человек |
| МОБ3 | Before a release — analyse the build in MobSF | низко | человек |

## Rhythm: what and when

| When | Items |
|---|---|
| Before launch | all that apply to your stack. Without your own VPS group 12 is not needed, without payments — 4, without AI — 6, without a bot — 15, without your own domain — 16, without containers — 20, without a mobile app — 21; group 18 is optional |
| After changes to payments, a new payment provider or a new plan | the `besecurity-payments` skill and its test attacks |
| First 7 days | Т4, М1, М2, М4, О7, Б1, С1, М9, М10, М14, ДП1, ДП6, ВЛ5 |
| Once a month | Т1, Д1, Д2, Б1, К2, М5, М7, С11, О7, М17 (backup made), Д10, ВЛ5 |
| Once a quarter | К12 (planned replacement of dangerous keys: database, payment provider, AI), Т5, М17 (restore from a copy), К14 (token list), С13 |
| Every six months | М20 (fire drill) |
| After every deploy | Т4, К1 (the hook does it), Д1 with new packages |
