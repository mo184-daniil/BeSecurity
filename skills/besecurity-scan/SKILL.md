---
name: besecurity-scan
description: Stage 0 of BeSecurity: scripts without AI — keys in files and in git history, vulnerable packages, passive check of your own site.
disable-model-invocation: true
---

# Stage 0: scripts

`<набор>` is the folder two levels above this file (in the Claude Code plugin — `${CLAUDE_PLUGIN_ROOT}`; if it was not substituted — the path is found as in the section «Where the kit is» of the main skill `skills/besecurity/SKILL.md`). In terminal commands write the path in full: Bash has no `CLAUDE_PLUGIN_ROOT` variable.

Commands are run from the root of the project's current working copy (in a git worktree — from the worktree root). On Windows without `python` — `py`. The scripts turn on UTF-8 encoding and unbuffered output themselves: `PYTHONIOENCODING` and `python -u` are not needed.

## What to run

| What | Command | When | Items |
|---|---|---|---|
| Keys in working files | `node <набор>/scripts/check_secrets.mjs` | always (needs Node 18+; without git the script walks the files itself) | К1 |
| Keys in the whole git history | `node <набор>/scripts/check_secrets.mjs --history` | always; if there is no git — it checks only the files and says so | К2, ТГ6 |
| Vulnerable Node packages | `npm audit --omit=dev` **in every folder that has a `package-lock.json`** | see «Dependencies» below; report only, no `fix` | Д1, Д2 |
| Same for Python | `pip-audit -r <файл> --no-deps --disable-pip` | Python backend **and** pip-audit is already installed; see «Dependencies» | Д1 |
| Supabase Advisors | `supabase db advisors --remote --type security` | Supabase CLI is already installed and linked to the project; without `--remote` the local database is checked | Б1, Б3, Б4, Б7 |
| Live site, passive | `python <набор>/scripts/check_site.py <домен> --short` (+ `--miniapp` if it is a Telegram Mini App; + `--api /api/<роут>` — up to three of the project's own API addresses for CORS, if they are visible in the code) | **only** if the person named the domain and confirmed it is theirs. The domain name also goes to DNS over HTTPS (Cloudflare) and RDAP (rdap.org) — these are public records; if the person objects — add `--no-dns` | З1–З4, З6–З10, А1–А6, А8–А10, В5, В15, ДП1, ДП2, ДП5, ДП6, К4 (on the home page), ТГ7 |

If there is no Node, Python or the tool — you do not install it yourself: you write what to install and where ([tools.md](../../knowledge/tools.md)), and move on.

If you check the live site — first read [scan-details.md](../../knowledge/scan-details.md), section «check_site.py»: the run is long, and it also tells how to turn «!» into the count.

## Dependencies

- **Node.** The lock file is not always in the root: in a monorepo it lies in subfolders (`render/`, `web/`, `apps/*`). Find all `package-lock.json` files (Glob `**/package-lock.json`, without `node_modules`) and run `npm audit --omit=dev` in each such folder; in the report — one line per folder. In a folder without a lock file, `npm audit` fails with `ENOLOCK` and suggests `npm i --package-lock-only` — this is a change to the repository, only with «да». If there is no lock file anywhere — do not run `npm audit`: Д1 — «вероятно ✗» by the versions in `package.json` (check them against Д2 etc.), in the plan — «закоммить lock-файл». `pnpm-lock.yaml` and `yarn.lock` — the built-in `audit` of that manager (`pnpm audit --prod`) if it is already installed, or OSV-Scanner ([tools.md](../../knowledge/tools.md)).
- **Python** — `pip-audit` without downloading packages, as in [scan-details.md](../../knowledge/scan-details.md), section «Python»: a plain `pip-audit -r requirements.txt` downloads all packages from PyPI, and that is only with «да».

## How to read the output

- `check_secrets.mjs`: exit code 1 means "found matches", not "the script broke"; 2 — an unknown flag. The line «истории git нет — проверены только файлы» means: К1 was checked by walking the files, К2 is «?» until the first commit (write it into the report that way). The output is already masked (type and first 4 characters) and tagged with IDs (`[К1]`, `[К2]`, `[К6]`). «Секрет по имени переменной» is a long random value of a variable `*SECRET*`, `*TOKEN*`, `*API_KEY*`: open the line and decide whether it is a key. An obvious test key (`sk_test_`, sandbox, a value with the word test) — a note, not ✗.
- A live secret key was found — a **stop finding**: tell the person at once that first it must be reissued at the provider (К3), and only then the code and history get cleaned.

## Where to write

The report of the current run is `.besecurity/report-<ГГГГ-ММ-ДД>.md`; its name is recorded in `state.md` (the «Отчёт» field). If this is a new audit and a file for today already exists — take the next free name: `report-<дата>-2.md`, `-3.md`; do not overwrite the old one. Create the report from the template [report.md](../../knowledge/templates/report.md) and fill in the section «Этап 0»: command → result in one line → findings with IDs. Secrets — only type and first 4 characters. Update `.besecurity/state.md` ([state.md](../../knowledge/templates/state.md)): stage 0 done, the report name, next — stage 1. If you are a subagent — you do not write files, you return the section as text.

You do not edit the scripts and do not write your own scanners. There are no manual `curl` requests to the site at this stage or at stage 1: everything needed on the live site is done by `check_site.py`.
