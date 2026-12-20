# Stage 0: details for rare cases

> Read from `skills/besecurity-scan/SKILL.md` only when needed: you are checking a live site — section «check_site.py»; the backend is on Python — section «Python». Current as of 04.12.2026.

## check_site.py

**A live site takes a long time.** One domain — up to 150 seconds, and the Claude Code terminal by default cuts a command off after 120. So: **one domain — one command**, and run it with a timeout of 600000 ms (the `timeout` parameter of Bash) or in the background (`run_in_background`) and wait for it to finish. Several domains (production, www, staging) — several commands one after another, not one line. Without the summary line «итог: …» the output is incomplete: do not count such a run, rerun it.

**How to read the output.** ✓ — fine, ! — take a look, ✗ — a hole, ? — not checked; the item ID is in brackets. With `--short` there are no ✓ lines (fewer tokens), but the ✓ count is in the summary. The lines «· [N/9] …» — progress. Exit code: 0 — no ✗ and everything checked; 1 — there are ✗ (findings, not a breakdown); 3 — no ✗, but the check was interrupted («? проверка домена прервана» with a list of items — they go into the report as "?", not as ✓). A slow but live site — rerun with `--timeout 20 --max-time 300`. The script sends up to 4 requests at once; if the site throttles frequent requests (many «нет ответа» in a row) — add `--workers 1`.

**How to turn a script "!" into a ✓ / ✗ / n/a / ? count** (in the report the count has no "!"):

| Script line | In the count |
|---|---|
| "!", and the item's "Must be" is not met: no CSP with `script-src` (З3), no `security.txt` (А8), source maps are open (А6), dotted addresses reach the app (А4), HSTS shorter than half a year (З1), no `Referrer-Policy` (З2) | ✗, severity — as for the item |
| «! … закрыто частично: режим наблюдения» (З3 only in Report-Only) | ✗ with the note «частично»; at stage 5 — «закрыто частично» |
| "!", but the item is met and this is advice: a temporary 302 redirect instead of 301, port 80 closed on purpose (HSTS is there), (optional) the server names itself (З7), home page cookies without flags, if it is not a login cookie (З4) | ✓ with a remark in the «Коротко» column |
| «! главная → 301 …: домен перенаправляет на …» | this domain is not counted: look at the items on the main domain |
| «? главная → 401: сайт закрыт паролем» (staging) | the headers of this domain — n/a with the note «закрыт паролем»; А7 — ✓ |

## Python

The rule "download nothing without «да»" applies here too: a plain `pip-audit -r requirements.txt` creates a temporary environment and **downloads** all the packages from PyPI into it. Without downloading (only the vulnerability database is queried):
- find the `requirements*.txt` files across the folders (Glob, without `node_modules`, `.venv`, `venv`);
- all lines are pinned (`пакет==версия`) — `pip-audit -r <файл> --no-deps --disable-pip`;
- there are unpinned ones (`>=`, `~=`, no version) — pip-audit fails like that. Write the pinned lines into a temporary file in `.besecurity/` (bash: `grep -E '^[A-Za-z0-9._-]+(\[[^]]*\])?==' <файл> > .besecurity/req-pinned.txt`; PowerShell: `Select-String -Path <файл> -Pattern '^[A-Za-z0-9._-]+(\[[^]]*\])?==' | ForEach-Object Line | Set-Content -Encoding ascii .besecurity\req-pinned.txt`) and check it with the same command. List the unpinned ones in the report with the line «Д1: версия не закреплена, не проверено: пакет, пакет…».
- If the project already has an installed environment (`.venv`, `venv`) — check it, also without downloading: `pip-audit --path .venv/Lib/site-packages` (Linux and macOS — `.venv/lib/python3.<версия>/site-packages`). This also shows the versions of unpinned lines — the ones that are really installed.
- A whole file can be checked, without an environment, only with downloading: show the person the command `pip-audit -r <файл>` and say that it will download the packages into a temporary folder — run it after «да».
