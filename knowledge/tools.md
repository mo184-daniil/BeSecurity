# Tools: what to take, how to run it, what not to take

> Levels: 0 — our scripts, 1 — AI auditors, 2 — scanners, 3 — AI pentesters (staging only), 4 — server. At the end — "What not to use and why".
> Stars, licenses and release dates — from the GitHub API on 02.12.2026. **What** to check — [checklist/INDEX.md](checklist/INDEX.md); the "Items" column shows which items the tool covers.
> Rule for the agent: whatever is not on the computer, it **does not install itself** — it shows the exact command and the official source and waits for «да». The commands below work the same in PowerShell and bash unless stated otherwise.

**"Diff." (difficulty):** 1 — open a website; 2 — built into the service or Claude Code; 3 — download an exe/zip or install a plugin with one command; 4 — needs Docker, Java or Python; 5 — Docker, WSL2, an AI key and staging.

## Level 0. Our scripts

`<набор>` — the folder where you put BeSecurity (when installed as a plugin, the agent knows the path itself).

| Tool | What it does | Needs | Diff. | Items | Run | Verdict |
|---|---|---|---|---|---|---|
| [check_secrets.mjs](../scripts/check_secrets.mjs) | Looks for keys — about 30 patterns by prefix (OpenAI and compatible, Anthropic, Hugging Face, Google OAuth `GOCSPX-`, Supabase old ones and `sb_secret_`, Stripe, GitHub, GitLab, npm, PyPI, ЮKassa, CloudPayments, Telegram bot token, and others) plus a long random value in variables named `*SECRET*`, `*TOKEN*`, `*API_KEY*` — and dangerous files: in working files, in the commit and in the whole git history (all branches, tags and stash). Without git it walks the files itself. Masks the output (type and first 4 characters). Installed as a pre-commit hook without overwriting your own | Node 18+ (git — optional) | 2 | К1, К2, К6, ТГ6 | `node <набор>/scripts/check_secrets.mjs --history` (`--staged` — commit only, `--help` — help) | **Always first**, then in the hook and once a month |
| [items.py](../scripts/items.py) | Prints checklist items without the extras, so the agent does not read the group files in full: `audit 01 03` — the "agent" items of the chosen groups: the heading and "How to check" (a third of the file size), `ids 04 14` — only the IDs of groups by the "By" column, `fix П1 Б1` — only "How to fix", `show П1` — the item without sources | Python 3.10+ | 1 | all | `python <набор>/scripts/items.py audit 01 02 03` | **Stages 1, 3, 4** — instead of reading the group files; exit code 2 — no such group or ID |
| [check_site.py](../scripts/check_site.py) | Passive check of a live site: up to ~60 requests to the site and usually 10–20 (no more than ~35) to DNS over HTTPS and RDAP for the domain, timeout 8 s per request (for DNS and RDAP — up to 6 s) and 150 s per domain, progress in 18 steps. For the agent — one domain per command, with a timeout of 600000 ms or in the background: the Claude Code terminal by default cuts a command off after 120 s. If the domain redirects to another one or is closed with a password (401) — it says so in one line instead of false ✗. Your own site on your computer — `http://localhost:<порт>` (before deploy; certificate, `Host`, DNS and domain expiry are not checked there). Exit code: 0 — no ✗, 1 — there are ✗, 3 — the check was interrupted. Certificate expiry (does not check TLS 1.0/1.1 — SSL Labs), http→https redirect and HSTS, nosniff, frame protection (with `--miniapp` — the Telegram Mini App rules), Referrer-Policy, CSP, cookie flags of the home page, CORS with a foreign `Origin`, `/.env*`, `/.git`, `/.gitmodules`, a dotted address, backups, `/docs`, `/openapi.json`, `/swagger`, `/api-docs`, debug in production (Django error page and others, `/console`, `/_ignition/health-check`, `/actuator/env`), GraphQL schema, `.js.map`, secret keys in the home page JS, foreign scripts (a domain that can be bought, polyfill.io, no SRI on shared CDNs), a cookie from the CDN cache and cache deception, a site answering to a foreign name in `Host` and a bare IP, `security.txt` with `Contact:` and `Expires:`, the www redirect; via DNS over HTTPS (Cloudflare, `--doh`) and RDAP (rdap.org, `--rdap`) — SPF, DMARC, CAA, domain expiry and transfer lock, dangling CNAMEs of www and subdomains from the home page. A DoH or RDAP failure — "?", it does not interrupt the site check; `--no-dns` — without them | Python 3.10+ | 2 | З1–З4, З6–З10, А1–А6, А8–А10, К4, В5, В15, ДП1, ДП2, ДП5, ДП6, ТГ7 | `python <набор>/scripts/check_site.py <домен> --short` (on Windows without `python` — `py`) | **After every deploy**, your own domains only |

## Level 1. AI auditors

They read code and attack nothing themselves. You pay only for the model.

| Tool | What it does | License · ★ | Install → run | Diff. | Verdict |
|---|---|---|---|---|---|
| BeSecurity: skill `besecurity-audit`, agent `security-auditor` | The whole checklist by groups, a report by item IDs, no edits | MIT | see [README](../README.md) | 2 | **First** |
| `/security-review` | Review of **only the branch changes** relative to `origin` (`git diff --merge-base origin/HEAD`). Does not work without a remote `origin`. Skips DoS, limits and outdated libraries by itself | included in Claude Code | `/security-review` | 2 | Before every PR, a supplement to the full audit |
| [Cloudflare security-audit](https://github.com/cloudflare/security-audit-skill) | The skill from reel DfCSD2ODGu9. Six phases: reconnaissance; search by each entry point; a "devil's advocate" tries to refute every finding; a report `confirmed` / `needs_validation` / `rejected`; independent recheck; summary. The checks need Node; it does not run code without a sandbox | MIT · 81 520 (no releases, last commit 14.09.2026) | `npx skills add https://github.com/cloudflare/security-audit-skill --skill security-audit` | 3 | **Second opinion** after stage 1. Run it twice: according to Cloudflare, one run found about half of what all the repeated runs found together (not half of all the holes) |
| [supabase/agent-skills](https://github.com/supabase/agent-skills) | With this skill the agent writes correct RLS policies and permissions | MIT · 3 179 | `npx skills add supabase/agent-skills --skill supabase-postgres-best-practices` | 2 | **If you have Supabase** — for stage 4 |
| [Trail of Bits skills](https://github.com/trailofbits/skills) | Plugins from an audit firm: `insecure-defaults`, `supply-chain-risk-auditor`, `static-analysis` (Semgrep, CodeQL) and others | CC-BY-SA-4.0 · 8 605 | `/plugin marketplace add trailofbits/skills`, then the plugins you need | 3 | For advanced users, only the plugins you need |
| [wshobson/agents](https://github.com/wshobson/agents), [VoltAgent subagents](https://github.com/VoltAgent/awesome-claude-code-subagents) | Generic subagents `security-auditor`, `penetration-tester` and others | MIT · 43 146 / 26 888 | per the README | 3 | Not required: generic prompts, invented numbers in the templates ([bundles.md](bundles.md)) |
| gstack `/cso` | OWASP and STRIDE audit | MIT | — | 2 | **Removed from gstack on 25.11.2026** (v1.104.0.0): in their test a plain prompt found no less (on Opus the difference is within the margin of error, on another model 13 of 52 against 7 of 52). Do not install anything for it |

## Level 2. Scanners

### Secrets (К1, К2, К7)

| Tool | What it does | License · ★ | Latest release | Install → run | Verdict |
|---|---|---|---|---|---|
| [Betterleaks](https://github.com/betterleaks/betterleaks) | From the authors of Gitleaks. Claimed to be about 30 times faster, can check whether a key is live | MIT · 3 185 | v1.10.1 (12.11.2026); v2 in candidates | zip from Releases → `betterleaks git .` | **Main** one for a deep history check. Note: in Betterleaks `-v` = `--validate` — the key goes to the provider for checking (in Gitleaks `-v` is just verbose output). Run the liveness check only on your own keys |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Keys in files and in the whole git history, more patterns than our script. Has a zip for Windows | MIT · 31 498 | v8.30.1 (21.03.2026) | zip from Releases → `gitleaks git -v .` | If you are used to it. The project is declared finished: only security fixes from now on |
| [TruffleHog](https://github.com/trufflesecurity/trufflehog) | Keys plus a check whether the key is live (sends it to the provider) | AGPL-3.0 · 29 847 | v3.100.1 (23.11.2026) | archive from Releases → `trufflehog git file://. --results=verified,unknown` | A second pass if the first one found something |
| [GitHub Secret scanning + Push protection](https://docs.github.com/en/code-security/concepts/secret-security/about-secret-scanning) | Finds keys in the repository and blocks a push with a key | — | — | Settings → Code security | **Turn it on in public repositories** (free). For a private repository of a personal account (Free/Pro) it is not available at all and cannot be bought; for organizations — GitHub Secret Protection on Team/Enterprise. Then your support is our hook (К6) |

### Dependencies (Д1, Д2, Д8)

| Tool | What it does | License · ★ | Latest release | Run | Verdict |
|---|---|---|---|---|---|
| `npm audit` | Known vulnerabilities in packages. Built into npm | — | together with npm | `npm audit --omit=dev` | **Always**. Do not run `npm audit fix --force` blindly |
| [OSV-Scanner](https://github.com/google/osv-scanner) (Google) | Vulnerabilities by lock files (npm, pnpm, pip, Go and others) from the osv.dev database. Has an .exe | Apache-2.0 · 11 687 | v2.7.1 (09.11.2026) | `osv-scanner scan source -r .` | **Always**, if installed. Do not run the `fix` command on projects that are not yours: it may run package scripts |
| [pip-audit](https://github.com/pypa/pip-audit) (PyPA) | The same for Python | Apache-2.0 · 1 420 | v2.10.1 (10.06.2026) | `pip install pip-audit` → `pip-audit -r requirements.txt --no-deps --disable-pip` | If the backend is on Python. This way it downloads nothing, but requires all lines to be pinned (`пакет==версия`); unpinned ones — separately ([besecurity-scan](../skills/besecurity-scan/SKILL.md), «Dependencies»). `pip-audit -r requirements.txt` without flags downloads all the packages into a temporary environment |
| GitHub Dependabot alerts | Vulnerable dependencies, an email on a new finding | — | — | Settings → Code security → Dependabot alerts | **Turn it on**. Free on all GitHub plans |
| [Trivy](https://github.com/aquasecurity/trivy) | Dependencies, secrets, Docker images, infrastructure configs | Apache-2.0 · 39 967 | v0.77.0 (01.12.2026) | official release → `trivy fs .` | Optional, if you have Docker. **Careful**, see "What not to use and why" |

Protection from freshly infected packages — a delay on new versions (Д8). The units differ: npm 11.10+ `min-release-age` — **in days** (`min-release-age=7` in `.npmrc`, off by default); pnpm 10.16+ `minimumReleaseAge` — **in minutes** (7 days = `10080`).

### Code

| Tool | What it does | License · ★ | Install → run | Verdict |
|---|---|---|---|---|
| [Semgrep CE](https://github.com/semgrep/semgrep) | Looks for vulnerability patterns in code, 30+ languages. On Windows it is installed via pip, support is in beta | LGPL-2.1 · 18 143 | `pip install semgrep` → `semgrep scan --config auto` | A supplement to the AI audit: finds what the AI misses through inattention, and the other way round |

### Live site (А1–А11, З1–З10, В5, В15, ДП1–ДП6, Т4)

| Tool | What it does | License · ★ | Latest release | Run | Verdict |
|---|---|---|---|---|---|
| [MDN HTTP Observatory](https://developer.mozilla.org/en-US/observatory) | Headers, CSP, HSTS, cookies; a grade from A+ to F | MPL-2.0 · 150 | — | website → enter the domain | **After deploy**, the goal is A |
| [securityheaders.com](https://securityheaders.com/) | Headers only | — | — | website | Optional, duplicates Observatory |
| [SSL Labs](https://www.ssllabs.com/ssltest/) | HTTPS settings | — | — | website | Optional, if you set up HTTPS yourself (own VPS) |
| [ZAP](https://github.com/zaproxy/zaproxy), **Baseline** mode | Crawls the site for a minute and analyzes the responses. Makes no attacks | Apache-2.0 · 16 350 | v2.17.1 (29.11.2026) | `docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t https://твой-домен` | **Once a month** for your own domain — the person runs it themselves, if the hosting rules do not object ([law.md](law.md)); the command without `--pull never` will download the image. The agent runs ZAP only at stage 2, against staging, with `--pull never`. Needs Docker or Java 17+ |
| ZAP, **Full scan** mode | Active attacks | same | — | `zap-full-scan.py` in the same image | Staging only and only by stage 2 |
| [Nuclei](https://github.com/projectdiscovery/nuclei) | Thousands of templates: open files, panels, known CVEs | MIT · 33 511 | v3.11.1 (08.08.2026) | `nuclei -u https://твой-домен -rl 2 -etags intrusive,dos,fuzz` | Optional, your own domain only, with a low request limit |

### Database and platform

| Tool | What it does | Where / run | Items | Verdict |
|---|---|---|---|---|
| [Supabase Security Advisor](https://supabase.com/docs/guides/database/database-advisors) | RLS, policies, exposed sensitive columns, public storage | Dashboard → Advisors → Security; CLI: `supabase db advisors --remote --type security` (without `--remote` the CLI checks the **local** database and will say "no errors") | Б1, Б3, Б4, Б7 | **Required** if you have Supabase |
| [Firebase Rules + Rules Playground](https://firebase.google.com/docs/rules/insecure-rules) | Insecure rules of Firestore, Realtime Database, Storage | Console → Rules | Б5 | **Required** if you have Firebase |
| [Vercel: Deployment Protection, Sensitive env](https://vercel.com/docs/production-checklist) | Closes preview copies, hides secrets, gives WAF and limits | Project → Settings (some features are paid) | А7, К8 | Turn on whatever your plan has |
| Lovable, Replit checks | A check on publishing on their own platform | in the platform | — | Useful, but not a full audit. See "What not to use and why" |

## Level 3. AI pentesters: staging only

They **really attack**: create users, change and delete data, send requests outward. Only your own code, staging with disposable data, the authorization file and the hosting rules ([law.md](law.md)) — stage 2, skill `besecurity-attack`. **The person** installs and runs them; the agent only prepares the command. The cyber filters of Anthropic and OpenAI may interrupt the check — do not try to bypass them. Items: Т3, Т5.

| Tool | What it does | License · ★ | Latest release | Diff. | Install → run | Verdict |
|---|---|---|---|---|---|---|
| [Shannon](https://github.com/KeygraphHQ/shannon) | Reads the source code and confirms holes with working attacks: injections, XSS, SSRF, login, permissions. Only the confirmed goes into the report. Has a GitHub Action | AGPL-3.0 · 52 587 | v3.7.0 (02.12.2026) | 5 | Needs Docker, Node 22+ and **WSL2** (Windows is not supported directly), your own AI key or a Claude Pro/Max, ChatGPT subscription. `npx @keygraph/shannon@<версия> setup`, then `npx @keygraph/shannon@<версия> start -u https://staging... -r ./` — pin the version (the number is from Releases), so that `npx` does not quietly pull a new one | **The best choice for staging.** Keygraph's own benchmark (not independent): DeepSeek v4 Flash for $6,10 gave 18 findings, all correct; but of 7 really fixed holes in the app it found 3 (Opus 5 for $115 — 6). A run in their tests — from 2 h 24 min to 5 h 26 min. There is a paid Pro |
| [Strix](https://github.com/usestrix/strix) | Several pentester agents: IDOR, business logic, payments, limits, JWT. The target is a folder, a repository or an address | Apache-2.0 · 78 698 | v1.8.0 (30.11.2026) | 5 | Needs Docker and an AI key. `pipx install strix-agent` → `strix --target https://staging...`. The main way in the README is the script `curl -sSL https://strix.ai/install \| bash`: download and read it before running | The second option. In the Escape benchmark (30.04.2026, one app, DeepSeek v3.2 for all; Escape itself sells a scanner) it found 1 hole of 20, Shannon — 6, PentAGI — 9. The result depends heavily on the model |
| [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) | Bug bounty skills for Claude Code, a link with Burp Suite via MCP | MIT · 32 736 | v2.1 (05.06.2026) | 4 | per the README | **Not for starting**: built for an external red team (corporate VPNs, Microsoft 365) |
| [PentAGI](https://github.com/vxcontrol/pentagi) | An autonomous team of agents with nmap, Metasploit, sqlmap in a Docker sandbox, needs PostgreSQL | MIT · 35 526 | v2.2.0 (05.10.2026) | 5 | per the README | **Not for starting**: heavy, built for pentesters |

## Level 4. Server (С1–С17, Н1–Н6)

Step by step, in a safe order — [server.md](server.md), the procedure — skill `besecurity-server`.

| Tool | What it does | License · ★ | Latest release | Install (Debian/Ubuntu) | Verdict |
|---|---|---|---|---|---|
| [Fail2Ban](https://github.com/fail2ban/fail2ban) | After N wrong attempts bans the IP | GPL-2.0+ · 19 161 | 1.1.1 (15.08.2026) | `sudo apt install fail2ban` | **Any VPS**. Your IP in `ignoreip`; on Debian 12 `backend = systemd` (on Debian 13 already the default) |
| [CrowdSec](https://github.com/crowdsecurity/crowdsec) | Bans attacking IPs in advance using data from other servers. The firewall bouncer does the blocking | MIT · 15 894 | v1.8.2 (26.10.2026) | download and read the install.crowdsec.net script, then `sudo apt install crowdsec crowdsec-firewall-bouncer-iptables` ([server.md](server.md), section 4) | **Any VPS**. Your IP in the allowlist |
| [Lynis](https://github.com/CISOfy/lynis) | Server hardening audit: warnings, tips, hardening index | GPL-3.0 · 16 864 | 3.1.7 (25.06.2026) | `sudo apt install lynis` → `sudo lynis audit system` | Once a month |
| unattended-upgrades | Installs security updates by itself | included in Debian/Ubuntu | — | `sudo apt install unattended-upgrades && sudo dpkg-reconfigure -plow unattended-upgrades` | **Any VPS** |
| [Endlessh](https://github.com/skeeto/endlessh) | A trap on port 22, the real SSH on another port | Unlicense · 8 605 | tag 1.1 (31.01.2020), last commit 30.04.2021 | `sudo apt install endlessh` | Optional, outside the checklist. Risk of taking the SSH port |
| [endlessh-go](https://github.com/shizunge/endlessh-go) | A living fork of Endlessh: Docker image, Prometheus metrics | GPL-3.0 · 1 472 | 2026.0730.0 | Docker per the README | If you still need the trap |

And the main rule without any utilities: **application services do not run as root** (С2).

## What not to use and why

| Tool | Why not |
|---|---|
| [CAI](https://github.com/aliasrobotics/cai) (Alias Robotics) | Archived on 22.08.2026: no fixes, no patches. The successor is commercial |
| [PentestGPT](https://github.com/GreyDGL/PentestGPT) | Built for CTF training machines (the default mode). A pentest mode for web targets now exists, but for checking your own SaaS levels 1–3 are better |
| [HexStrike AI](https://github.com/0x4m4/hexstrike-ai) | An MCP server through which AI controls a set of attack utilities. Dual-use: in 2025 it was discussed on attacker forums (Check Point, 09.2025) |
| [claude-code-security-review](https://github.com/anthropics/claude-code-security-review) (GitHub Action) | Last commit 11.02.2026, the default model is outdated, not protected from prompt injection, API calls are paid. For a solo project `/security-review` and stage 1 are enough |
| Claude-BugHunter, PentAGI at the start | Built for professional pentesters. Levels 0–2 first |
| gstack `/cso` | Removed from gstack on 25.11.2026. Stage 1 and the Cloudflare skill cover the same |
| **Trivy: not "do not take", but take carefully** | In March 2026 it was hacked (GHSA-69fq-xp46-6x23): on 19.03 a malicious release v0.69.4, 76 of 77 tags of `trivy-action` and all tags of `setup-trivy` were rewritten; on 22.03 — infected images 0.69.5 and 0.69.6 on Docker Hub. Install only the official release, check the version, pin GitHub Actions by full SHA (Д6). The same happened with tj-actions/changed-files in 2025 |
| `npm audit fix --force` | Silently updates major versions and breaks the build |
| Platform check (Lovable, Replit) instead of an audit | Checks whether a table has a policy, but not whether it is correct. According to the CVE-2025-48757 analysis, Lovable's built-in check missed open databases because of this |
| Other people's skills and MCP without reading | In a Snyk study (02.2026), 13,4% of 3 984 skills had a critical problem, 76 were malicious (Д9) |
