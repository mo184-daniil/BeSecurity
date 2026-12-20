---
name: besecurity-plan
description: BeSecurity stage 3: a fix plan from the report, then stop and «ок».
disable-model-invocation: true
---

# Stage 3: plan

`<набор>` is the folder two levels above this file (in the Claude Code plugin it is `${CLAUDE_PLUGIN_ROOT}`; if it was not substituted, find the path as described in section «Where the kit is» of the main skill `skills/besecurity/SKILL.md`). In terminal commands write the full path: Bash has no `CLAUDE_PLUGIN_ROOT` variable. You do **not change** code, configs or the database.

## Order

1. Read `.besecurity/state.md` and, in the report whose name is written in it (the «Отчёт» field; there may be several in one day: `report-<дата>.md`, `report-<дата>-2.md`), the summary and the findings sections (stages 0, 1, 2). Do not go through the whole report again. If `plan.md` already exists and its header names another report (a past audit), rename it to `plan-<дата прошлого>.md` and write the new plan from scratch.
2. Get «How to fix» of all ✗ with the script: `python <набор>/scripts/items.py fix <ID через пробел>` — up to 40 IDs per call, the calls in parallel in one step; do not cut the output (`head`, `cut`, `grep`): the fix text comes in the lines below the «How to fix» heading; do not print a second time items already printed in full in this conversation (no Python — the items are in the group files, [INDEX.md](../../knowledge/checklist/INDEX.md)). Do not invent a method that is not there; if you need a different one, write why.
3. Put them in order:
   - **First («Сначала») — stop findings, the person does them:** reissuing the leaked key at the provider (К3), the bot token via `/token` in @BotFather (ТГ6), closing an open database. Only then — cleaning the code and the history.
   - If there is no git — a line for the person in «Сначала»: `.gitignore`, a key check, `git init` and the first commit before the edits (К6; the order is in `besecurity-fix`, «Before the first edit»).
   - Then — «критично» → «высоко» → «средне» → «низко». Within that, whatever closes several items at once goes higher.
4. For each line:
   - If one finding needs both an agent edit and a person's action (a migration file → apply it to the production database; webhook code → `setWebhook` with a secret), make two lines in a row: first the agent, then the person.
   - **Who («Кто»):** `агент` — edits to code and configs in the repository; `человек` — dashboards and settings (Supabase Dashboard, Vercel, GitHub, the payment provider, @BotFather, hosting), reissuing keys, applying migrations to the production database.
   - **Edit risk («Риск правки»):** `обычная` or **`рискованная`** — a migration or permissions of the production database, login and sessions, a major package update, deleting files, rewriting git history, CI, server configs. A risky edit needs a separate «да» right before it, even after «ок» on the plan.
   - If the fix needs a command that installs or updates a package, write the exact command into the line: «ок» on the line will be consent to it.
   - Take the fixed version from the output of `npm audit` / `pip-audit` (the fix field / «Fix Versions»). If it is not there, do not invent a number: put «узнать версию с исправлением» and a read-only command (`npm view <пакет> versions`, the package page on PyPI or in the GitHub Advisory database) into the line; the line gets «человек» or the mark «версия — уточнить перед правкой».
   - If there is a ✗ in group 04, add an `агент` line: «тест-атаки на оплату (`besecurity-payments-attack`, способ А)» with the test file name; it goes first, then the edits: a red test proves the hole, a green one proves the edit. With live payments — a line for the person in «Сначала»: stop crediting until the edit and check whether the hole was used ([incident.md](../../knowledge/incident.md), «Credited without payment, or money came but no goods»).
5. «Чинить сегодня»: up to 5 lines. «?» items go to the «Чинить руками» section, with what to open.
6. Write `.besecurity/plan.md` by the template [plan.md](../../knowledge/templates/plan.md) (the report name goes in the header), all statuses «ждёт „ок“». Update `state.md`: stage 3 («этап 3»), waiting for «ок» («ждём «ок»»). If you are a subagent, you do not write files: return the plan and the lines for `state.md` as text.

## Stop

Show the person the plan briefly (a table of lines) and ask:

> «Что чиню? Напиши „ок“ — все мои строки (Кто: агент), „ок 1, 3, 5“ — только эти, или что поменять. Строки „человек“ — твои: сделаешь — напиши „сделал 2“, я проверю. Рискованные строки я ещё раз уточню перед правкой.»

If the person named the number of a «человек» line, do not do it; remind them that they do it themselves, and what exactly to do.

You go no further. Write the person's answer into the «Одобрено» field and into the line statuses («одобрено»). Fixes are stage 4 (`besecurity-fix`).
