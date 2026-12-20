# 9. Exposed addresses and service files (А1–А11)

> Always needed. Most of it is checked by the script: `python <набор>/scripts/check_site.py <домен>` (on Windows without `python` in PATH — `py`). That is up to ~60 GET/HEAD requests per domain to your own site and 10–20 requests to DNS over HTTPS and RDAP (the domain's public records, the `--no-dns` flag turns them off); timeouts and progress — in the script's header. А11 is checked only by the person. Current as of 04.12.2026. Contents: [INDEX.md](INDEX.md).

### А1 · `/.env` and its variants are not served · критично
- **Must be:** `/.env`, `/.env.local`, `/.env.production`, `/config/.env`, `/web/.env`, `/backend/.env` respond 404 or 403.
- **How to check:** script (all six addresses). Only for the person, the agent does not run it: `curl.exe -sI https://<домен>/.env` (in bash — `curl -sI …`) → 404 or 403. Your own server: whether the file was served before — `sudo zgrep -hE '"(GET|HEAD) /(\.env|\.git/)' /var/log/nginx/access.log* | awk '$9==200'` (the ninth field is the response code in the standard nginx log). If there are lines, the keys have already leaked.
- **How to fix:** remove the file from the folder the web server serves; cut off dot addresses (А4). If the file was open now or before — **reissue all keys from it urgently** (К3).
- **Source:** 12·11, 27·23, DeuKBlMImL7, DfkVuuEzHFV; ACS: analyzing-web-server-logs-for-intrusion.

### А2 · `/.git/*` and `/.gitmodules` are not served · критично
- **Must be:** `/.git/config`, `/.git/HEAD`, `/.gitmodules` are closed: through the `.git` folder the whole source code with its history can be downloaded.
- **How to check:** script. Your own server: past downloads of `.git` — the same log command as in А1.
- **How to fix:** deploy the build, not the folder with the repository; cut off dot addresses (А4).
- **Source:** 12·11, 27·23, DeuKBlMImL7, DfkVuuEzHFV.

### А3 · No archives or dumps in the site root · критично
- **Must be:** no `/backup.zip`, `/backup.sql`, `/db.sql`, `/dump.sql`, `/site.zip`, etc. Backups are kept outside the site folder and not in a public bucket.
- **How to check:** script (HEAD requests, the archive is not downloaded). An open dump with personal data is already a leak (the law — the BeRKN repository).
- **How to fix:** delete the files from the server, keep backups in closed storage.
- **Source:** DeuKBlMImL7, 27·23.

### А4 · The proxy cuts off dot addresses · средне
- **Must be:** all addresses starting with a dot, except `/.well-known/` (the HTTPS certificate is renewed through it), are not served.
- **How to check:** script — a request to a random address with a dot (`/.besecurity-…`): the connection drops, 404 or 403 — ✓; 200 — dot addresses reach the application. The script checks `/.well-known/security.txt` separately (А8). The agent sees the rule in the nginx config from the code.
- **How to fix:** in nginx: `location ~ /\.(?!well-known) { return 444; }`. On Vercel and similar it is usually not needed — check with the command above.
- **Source:** DfkVuuEzHFV.

### А5 · API documentation is closed in production · средне
- **Must be:** `/docs`, `/openapi.json`, `/swagger`, `/swagger.json`, `/api-docs` are closed or behind a login.
- **How to check:** script. Agent: Swagger/OpenAPI enabled in the production build.
- **How to fix:** turn off the documentation in production (FastAPI: `docs_url=None, openapi_url=None`) or close it behind a login.
- **Source:** 27·23, Р.

### А6 · Source maps are not lying in the open · низко
- **Must be:** `.js.map` are not served: with them anyone reads the frontend source code with comments.
- **How to check:** script (up to 5 of the home page's own scripts). Agent: `productionBrowserSourceMaps` and equivalents.
- **How to fix:** turn off maps in the production build (`productionBrowserSourceMaps: false`, `build.sourcemap: false`) or send them only to the error service.
- **Source:** 27·23, Р.

### А7 · Preview and staging copies are closed · средне
- **Must be:** preview links and staging are behind a password or Deployment Protection. Preview builds work with a test database and test keys: otherwise any branch or PR writes into production data and spends live money (Б8, К8).
- **How to check:** open a preview link in an incognito window → a sign-in appears. `vercel env ls` — Preview environment variables have their own values; on Netlify — variables per build context.
- **How to fix:** turn on preview protection at the host (Vercel → Deployment Protection, where available on the plan); set up separate test key values for Preview.
- **Source:** Р.

### А8 · There is a `security.txt` · низко
- **Must be:** `/.well-known/security.txt` with the lines `Contact:` and `Expires:` (RFC 9116) — so that a hole gets reported to you rather than exploited.
- **How to check:** script: whether there is `Contact:`, whether there is `Expires:` and whether the date has passed.
- **How to fix:** put the file, for example: `Contact: mailto:security@<домен>` and `Expires: 2027-12-31T23:59:59Z`; update the date once a year.
- **Source:** Р.

### А9 · No forgotten subdomains or dangling CNAMEs · высоко
- **Must be:** every subdomain a certificate was issued for is needed by someone. No CNAMEs to deleted Vercel, Netlify, Heroku, GitHub Pages, S3, Azure projects: anyone can take such a name by creating a project with that address at the same service — and get your subdomain along with the trust in it (cookies on `.домен`, links in emails). No A records pointing to IPs of servers you no longer have.
- **How to check:** script — the `[А9]` line. Person: the list of names on crt.sh (`https://crt.sh/?q=%25.<домен>`); in the DNS panel open each CNAME in a browser. What an "unclaimed" address looks like at different services — the can-i-take-over-xyz repository.
- **How to fix:** delete the extra record in DNS, writing down its value first — that way the step can be undone. Needed staging and admin — behind a password (А7).
- **Source:** ACS: exploiting-broken-link-hijacking, performing-subdomain-enumeration-with-subfinder, auditing-tls-certificate-transparency-logs, implementing-attack-surface-management; https://github.com/EdOverflow/can-i-take-over-xyz

### А10 · The site does not respond to other domain names or the bare IP · средне
- **Must be:** the application does not build links (password reset, emails) from the `Host` and `X-Forwarded-Host` headers — otherwise a link in an email can be pointed to someone else's domain. Your own server: a request with an unknown name or just to the IP does not get the site — in nginx a separate `default_server` closes the connection; `server_tokens off`, `autoindex off`.
- **How to check:** script — the `[А10]` line. Agent — where the code gets the site address for links; from the nginx config — `default_server`, `server_tokens`, `autoindex`. The person from their own computer: `curl -sk -o /dev/null -w "%{http_code}\n" https://<IP сервера>/` → `000`.
- **How to fix:** the address for links — from settings (`APP_URL`), not from the request. nginx: a separate block `server { listen 80 default_server; listen 443 ssl default_server; ssl_reject_handshake on; return 444; }` (`ssl_reject_handshake` — since nginx 1.19.4), then `sudo nginx -t && sudo systemctl reload nginx`. First list all names in the site's `server_name`, including `www` — otherwise some visitors will land in the stub.
- **Source:** ACS: testing-for-host-header-injection; https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_reject_handshake

### А11 · A server behind Cloudflare cannot be reached directly · высоко · if the site is behind Cloudflare
- **Must be:** SSL mode Full (strict), not Flexible: in Flexible, Cloudflare goes to the server over plain HTTP. All site records are proxied; the server IP does not show in «DNS only» records (MX, `direct.`, old subdomains). The site does not respond directly by IP — otherwise bots go around the WAF, limits and DDoS protection. The Cloudflare API token is cut down (К14).
- **How to check:** the person from their own computer, only your own server: `curl -sk --resolve <домен>:443:<IP сервера> https://<домен>/ -o /dev/null -w "%{http_code}\n"` → `000`. Cloudflare panel: SSL/TLS → mode; DNS → «DNS only» records.
- **How to fix:** from simple to complex — Full (strict) and a certificate on the server; Authenticated Origin Pulls; the firewall lets 80 and 443 in only from Cloudflare addresses; Cloudflare Tunnel. Order and risks (Docker bypasses ufw, the address list changes, a firewall change — with a check that SSH is not closed) — [server.md](../server.md), section 12. Also there: the visitor's real IP — without it bans and limits break.
- **Source:** ACS: implementing-ddos-mitigation-with-cloudflare, implementing-mtls-for-zero-trust-services, implementing-cloud-waf-rules; https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/, https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/
