---
name: besecurity-recheck
description: Stage 5 of BeSecurity: recheck of the fixed items.
disable-model-invocation: true
---

# Stage 5: recheck of what was fixed (Т2)

`<набор>` is the folder two levels above this file (in the Claude Code plugin — `${CLAUDE_PLUGIN_ROOT}`; if it was not substituted — find the path as in section «Where the kit is» of the main skill `skills/besecurity/SKILL.md`). In terminal commands write the path in full: Bash has no `CLAUDE_PLUGIN_ROOT` variable.

The stage is mechanical: you compare, you don't search anew. You don't change the code.

## Are the edits deployed

The `check_site.py` script looks at the **live site**. An edit of headers, CSP, `security.txt`, addresses is visible to it only after deployment. Look at the «Выложено на сайт» field in `state.md`. If it is not filled — ask in one line: «Ты уже выложил правки на сайт?»

## Order

1. From `.besecurity/plan.md` take the lines with the status «исправлено» and «ждёт выкладки». You don't touch the others.
2. For each one find the finding in the report by its **fingerprint** (`ID | файл | функция или роут`) and check it **the same way**:
   - **a site-script item** (З1–З4, З6–З10, А1–А6, А8–А10, В5, В15, ДП1, ДП2, ДП5, ДП6, К4, ТГ7):
     - if the edits are deployed — rerun the same script: `python <набор>/scripts/check_site.py <домен> --short`. The domain — only the one confirmed in `state.md`. One domain — one command, with a timeout of 600000 ms or in the background (up to 150 seconds per domain). The line «? проверка домена прервана» means the item is «проверить позже», not «закрыто»;
     - if the edits are not deployed yet — the live site will show the old version, this is not «не закрыто». Check against the code (where the header is set, what is in it) and, if the project runs locally, — with the same script against the local address: `python <набор>/scripts/check_site.py http://localhost:<порт> --short`. If it matches — status **«ждёт выкладки»**: after «выложил» you will check it with the script against the live domain;
   - **a keys-script item** — `node <набор>/scripts/check_secrets.mjs` (with `--history` for К2);
   - **a code item** — read the fixed files and the call chain; make sure the check is on the server and cannot be bypassed through a neighbouring route. If the project has tests — run them; compare with the «Тесты до правок» baseline in `plan.md`: a failure that was there before the edits too is not new;
   - **a staging item** — the same attack per `besecurity-attack`, **only** if the gate still passes (the authorization file, the time window). If it doesn't pass — status «проверить на staging» and what is needed for it;
   - **a «человек» item** (dashboard, setting) — «?» and what to open to make sure.
3. Status (the meaning of each — in the legend of [plan.md](../../knowledge/templates/plan.md)):
   - **закрыто** — the same check passes;
   - **закрыто частично** — part is done: what else. CSP only in observation mode (`Content-Security-Policy-Report-Only`; the script writes «закрыто частично: режим наблюдения») — this is З3 «закрыто частично», not «закрыто»: the browser does not enforce such a policy;
   - **ждёт выкладки** — fixed in the code and locally, not yet on the live site;
   - **не закрыто** — the check does not pass **after deployment** (or the item does not depend on deployment): what is left.
   The rights and rules are the same as at stage 1: you don't open `.env*`, you mask secrets.
4. If you noticed a new hole on the way — a separate list «новые находки», without a deep search.

## Where to write

- Section «Этап 5» in the report (its name — in the «Отчёт» field of `state.md`): `ID | было | стало | как проверено` («скрипт по сайту», «скрипт по localhost», «по коду», «тесты»).
- In `plan.md` — the line status. «Не закрыто» → «одобрено» again (back into stage 4 work) with a note on what is left. **Don't return** «Ждёт выкладки» to stage 4: everything is done in the code, we are waiting for deployment.
- In `state.md`: the count «исправлено / ждёт выкладки / закрыто», «Выложено на сайт», what is next. If there is «ждёт выкладки» — in «Ждём от человека»: «выкладка».

**If you are a subagent** — you don't write files (Claude Code may not let a subagent write the report). Return as text: the «Этап 5» section for the report, the new statuses of the plan lines and the lines for `state.md`. The main session will write them.

## At the end

- Count: закрыто / закрыто частично / ждёт выкладки / не закрыто, what went back into the plan.
- If there is «ждёт выкладки» — say: «Выложи правки и напиши „выложил“ — проверю эти пункты скриптом по живому сайту».
- Advice: after a series of fixes, start a **new audit** in a new chat («повтори аудит» → «новый аудит») and compare the fingerprints — the number of ✗ should go down, there should be no new ones (Т1).
