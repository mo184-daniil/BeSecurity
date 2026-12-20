# BeSecurity

[![Русский](https://img.shields.io/badge/%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-555555?style=for-the-badge)](README.md) [![English](https://img.shields.io/badge/English-FB5E01?style=for-the-badge)](README.en.md)

A security check of **your own** website, SaaS or Telegram bot with an AI agent: first recon and an attack on yourself, then a plan, then fixes for known issues and a re-check of every fixed item.

For people who build services with AI and don't consider themselves programmers. Works in Claude Code, Codex and Cursor. The kit itself — skills, checklists, report templates — is written in Russian. Facts, versions and star counts are as of 2 December 2026; the payments part is as of 15 December 2026.

## How it works

| Stage | What happens | Who does it | What you get |
|---|---|---|---|
| 0. Scripts | Keys in files and git history, exposed `.env`, `.git`, backups, headers, CSP, CORS, keys in page code — free, no AI tokens | `scripts/` | a report section |
| 1. Audit | All the code, read-only: **quick** — the 48 most common holes, the report lists only what was found, misses some; **full** — a 245-item checklist | auditor agent | `.besecurity/report-<date>.md` (a second audit on the same day — `report-<date>-2.md`) |
| 2. Attack | Optional: 12 manual attacks and AI pentesters — **only on your staging** (a copy of the site with test data) and with an authorization file | pentester agent | a report addendum |
| 3. Plan | What to fix first, what the agent does, what you do yourself | main skill | `.besecurity/plan.md` |
| 4. Fix | Only after your «ок» ("ok"), item by item | fixer agent | code changes + marks in the plan |
| 5. Re-check | The same checks for what was fixed: closed or not | auditor | updated report |
| Payments | If you take money: a map of every path that gives a person something paid, 23 items, the rules of your payment provider, 24 attack tests with a stubbed provider | auditor agent | a report section and tests in your project |
| Server | If you have your own VPS: SSH hardening without the risk of locking yourself out, only after «делай» ("go") | server agent | `.besecurity/server-<date>.md` |

Before any change the agent **always stops** and waits for "ok". Reports live in the `.besecurity/` folder at the root of the working copy (if the agent runs in a git worktree — in the worktree, not in the main copy). The agent puts a `.gitignore` with a single `*` line inside it so reports never end up in git; alternatively, add `.besecurity/` to `.git/info/exclude` (local, just for you) or to `.gitignore` (for everyone).

## Installation

**1. Claude Code, one command (plugin):**

```
/plugin marketplace add mo184-daniil/BeSecurity
/plugin install besecurity@besecurity
```

**2. Manually** — copy four folders into your project's `.claude/` (or into `~/.claude/` — then for all projects). From the folder where the repository was downloaded:

bash:
```
mkdir -p ../my-project/.claude && cp -r agents skills knowledge scripts ../my-project/.claude/
```

PowerShell:
```
New-Item -ItemType Directory -Force ..\my-project\.claude | Out-Null
Copy-Item -Recurse -Force agents, skills, knowledge, scripts ..\my-project\.claude\
```

The skills need the `knowledge/` and `scripts/` folders: they look for them next to themselves.

**3. Codex / Cursor** — copy `skills/`, `knowledge/`, `scripts/` into your project's `.agents/` and put `AGENTS.md` in the project root:

bash:
```
mkdir -p ../my-project/.agents && cp -r skills knowledge scripts ../my-project/.agents/ && cp AGENTS.md ../my-project/
```

PowerShell:
```
New-Item -ItemType Directory -Force ..\my-project\.agents | Out-Null
Copy-Item -Recurse -Force skills, knowledge, scripts ..\my-project\.agents\
Copy-Item AGENTS.md ..\my-project\
```

Read what you install before installing it — that's the rule for any third-party skills (checklist item Д9), and for this kit too.

## How to use

Open the AI in your project folder and say:

| What to say | What happens |
|---|---|
| `/besecurity` (in the plugin — `/besecurity:besecurity`) or "check my project's security before launch" | The whole pipeline: stages 0–3 and a stop before any changes |
| "ok" or "ok 1, 3, 5" | Fixes the approved plan rows, then re-checks |
| "quick security check" | The pipeline with a quick audit: 48 common holes instead of 245 items, fewer tokens, but misses some |
| "continue the security check" | Picks up where it stopped, using `.besecurity/state.md` |
| "check my payments" or `/besecurity-payments` (in the plugin — `/besecurity:besecurity-payments`) | Money only: can someone get the product for free, get one payment credited twice, or take a refund and keep the product. YooKassa, CloudPayments, Robokassa, T-Bank, Stripe, Paddle, Telegram Stars, crypto |
| "check for keys in git" | Stage 0 only |
| "attack my staging" | Stage 2 — first you'll need an authorization file ([template](knowledge/templates/authorization.md)) |
| "is my server being attacked" | VPS track: recon and a plan, nothing changes without "go" |

In Claude Code, the staging attack and the server track are easier to run as a separate session: `claude --agent security-pentester`, `claude --agent server-hardening`.

### If you have 30 minutes

From your project root (`<kit>` is the folder BeSecurity was copied into, e.g. `.claude`):

```
node <kit>/scripts/check_secrets.mjs --history     # keys in the whole git history
python <kit>/scripts/check_site.py your-domain.com # exposed .env, .git, backups, Swagger, headers, CORS
npm audit --omit=dev                               # vulnerable packages — in every folder with a package-lock.json
```

On Windows without the `python` command — use `py`. The scripts set UTF-8 and unbuffered output themselves — no need for `PYTHONIOENCODING` or `python -u`. The site check takes up to 2.5 minutes per domain, prints progress and gives up on a hanging site by itself. Several domains — one command per domain; an agent in Claude Code should run it with a 600000 ms timeout or in the background (by default the terminal cuts a command off after 2 minutes). For Python: `pip-audit -r requirements.txt --no-deps --disable-pip` — no package downloads, but only if every version is pinned (`package==version`). Exit code 1 means "problems found", not "the script crashed". Then: Supabase → Advisors → Security (or Firebase → Rules) — there should be no errors. Found a key? **Rotate it with the provider first**, then deal with the code and the git history.

## What's inside

```
skills/besecurity/          main skill: walks you through the pipeline
skills/besecurity-*/        stages: scan, audit, attack, plan, fix, recheck, server
skills/besecurity-payments/ payments check; besecurity-payments-attack — attack tests for it
agents/                     Claude Code agents: security-auditor, security-pentester, security-fixer, server-hardening
knowledge/checklist/        INDEX.md (one line per item) + 21 groups, coverage of the reels
knowledge/payments.md       payment providers: signatures, statuses, retries, refunds, pitfalls of each
knowledge/tools.md          tools: install and run commands, verdict, "what not to use"
knowledge/law.md            what you may test, the Russian Criminal Code, hosting rules
knowledge/server.md         VPS hardening step by step, with rollback
knowledge/incident.md       what to do if you've been hacked: steps and scenarios
knowledge/bundles.md        other people's agent bundles: what to take, what not
knowledge/templates/        report, plan, state, authorization file
scripts/                    check_secrets.mjs (Node 18+), check_site.py and items.py (Python 3.10+, no libraries)
```

Checklist: database and RLS, keys, sign-in and permissions, payments, input, AI features, files, rate limits, exposed endpoints, headers, dependencies, server, backups and incident response, attacking yourself, domain and email, abuse (account takeover, bonus farming, stolen cards), decoys, protecting yourself (phishing, session theft, email), optional Docker and mobile app groups, and an optional group **"If your product is a Telegram bot / Mini App"** (`initData` validation, subscription check via `getChatMember`, webhook with `secret_token`, bot token, framing in Telegram Web). Index — [knowledge/checklist/INDEX.md](knowledge/checklist/INDEX.md).

## What the kit doesn't do

- Doesn't check or attack other people's sites. Attacks target only your localhost (with an authorization file) or your staging (with an authorization file and your host's pentest rules) — [law.md](knowledge/law.md#where-you-can-attack-localhost-and-staging). Pentesting is not allowed on Vercel Hobby — localhost only.
- Doesn't change code without your "ok" and installs nothing without "yes".
- Doesn't read `.env` and doesn't check whether keys are "live" with providers.
- Doesn't replace a professional pentest: one AI audit run doesn't find everything — repeat the audit in a new chat.
- Doesn't give legal advice. The law about the site itself (personal data, RKN, terms of service) is in a separate repository, BeRKN.

## Sources and license

Reels, documentation and bulletins — [SOURCES.md](SOURCES.md). Third-party parts and their licenses — [THIRD_PARTY.md](THIRD_PARTY.md). License — [MIT](LICENSE).

## About the author

Hi! I'm a motion designer and a team lead in performance advertising. I'm not a programmer: I build products with AI agents — just like the people this kit is for.

On my Telegram channel [беЦк](https://t.me/danil_betsk) (in Russian) I share how I build products with AI and post free resources.

[![Telegram: беЦк](https://img.shields.io/badge/Telegram-%D0%B1%D0%B5%D0%A6%D0%BA-26A5E4?logo=telegram&logoColor=white)](https://t.me/danil_betsk)

This kit is one of the steps before launch: security — [BeSecurity](https://github.com/mo184-daniil/BeSecurity), Russian law — [BeRKN](https://github.com/mo184-daniil/BeRKN), SEO and promotion — [BeSEO](https://github.com/mo184-daniil/BeSEO).
