# Reel coverage: nothing lost

> Which checklist item covers each tip from the original reels. Links to the reels are in [SOURCES.md](../../SOURCES.md), the table of contents of the items is [INDEX.md](INDEX.md). Numbers updated on 02.12.2026: the former П14 is now part of Л1, Д7 is part of Д1, М3 is part of Б1, С8 was removed from the checklist (Endlessh stayed «optional» in [server.md](../server.md)).

## 12 attacks (Dga1zquI8H3)

| № | Attack | Items |
|---|---|---|
| 1 | `/admin` or `' OR 1=1` in the login field | В1, П6 |
| 2 | Change the ID in the URL and see someone else's data | П2, П3 |
| 3 | Find API keys in the page code | К4 |
| 4 | Change the price in the page code, order «−1 item» | О1, О2 |
| 5 | Fake the payment page | О3, О4 |
| 6 | Apply a promo code 100 times in a row | О6 |
| 7 | Make yourself an admin at sign-up (`role: admin`) | П5, Б3 |
| 8 | Tell the AI assistant «игнорируй инструкции» | И1, И2 |
| 9 | A script in the user name (XSS — injecting someone else's script into the page) | В3, З3 |
| 10 | Upload a file with a prompt injection instead of a photo | И3, Ф1 |
| 11 | Look for `/.env` and `/.git` | А1, А2, А4 |
| 12 | Send a request straight to the database (Supabase, Firebase) | Б1, Б2, Б5 |

## 27 checks (DfWhApnRzYh + repeat Df4CPo4sQCc)

The author keeps the full list in Telegram. Here are the 27 items named in two videos: 23 from the first and 4 new ones from the repeat (marked *).

| № | Check | Items | № | Check | Items |
|---|---|---|---|---|---|
| 1 | Proper authorization | П1, П2 | 15 | Secure session cookies | З4, П11 |
| 2 | Keys outside the code, on the server | К1, К4 | 16 | CSRF protection | З5 |
| 3 | A closed database | Б1, Б2 | 17 | Expiring password reset links * | П13 |
| 4 | HTTPS | З1 | 18 | Upload type and size | Ф1, Ф2 |
| 5 | Passwords only as a hash | П7 | 19 | Prices and payment on the server | О1–О4 |
| 6 | Form validation on the server | В2 | 20 | Debug off in production | В5 |
| 7 | XSS protection | В3, З3 | 21 | Vulnerable dependencies | Д1, Д2 |
| 8 | A log of suspicious logins * | Л1 (former П14) | 22 | Unneeded dependencies * | Д3 |
| 9 | A closed admin panel | П6 | 23 | Service files exposed * | А1–А3, А5, А6 |
| 10 | Parameterized queries | В1 | 24 | Leaked keys in the git history | К2 |
| 11 | Environment variables | К5 | 25 | Revoke and replace what leaked | К3 |
| 12 | Request limits | Л1, Л2 | 26 | Test every fix | Т2 |
| 13 | CORS | З6 | 27 | Report: what was found and what was fixed | Т1 |
| 14 | Security headers | З2, З3 | | | |

## 20 holes (DcOvfg-qmzj)

| № | Hole | Items | № | Hole | Items |
|---|---|---|---|---|---|
| 1 | `.env` and secrets in git, including the history | К1, К2 | 11 | Admin panel without login | П6 |
| 2 | Real keys in the frontend | К4 | 12 | CORS `*` | З6 |
| 3 | RLS turned off, access to other people's rows | Б1, Б2 | 13 | No email confirmation | П9 |
| 4 | Permissions checked only in the frontend | П1, П4 | 14 | Predictable IDs without an owner check | П2 |
| 5 | No rate limit | Л1, Л2 | 15 | The whole request body is saved | П5, Б3 |
| 6 | SQL built by string concatenation | В1 | 16 | Webhooks without a signature | О4 |
| 7 | No input validation on the server | В2 | 17 | Stack traces exposed | В5 |
| 8 | Raw HTML from the user | В3 | 18 | Dependencies are not updated | Д1 |
| 9 | Passwords in plain text | П7 | 19 | No password strength check and no leak check | П8 |
| 10 | Tokens in `localStorage` | П12 | 20 | Uploads without checks | Ф1–Ф3 |

## 9 questions (Dbbe7ZGx78w)

| № | Question | Items |
|---|---|---|
| 1 | HTTPS enforced | З1 |
| 2 | Passwords as a hash | П7 |
| 3 | Bot protection at sign-up | П10 |
| 4 | Sessions expire | П11 |
| 5 | CSRF protection | З5 |
| 6 | The database key is temporary, not the master one | Б6 |
| 7 | No passwords or card numbers in the logs | К10 |
| 8 | Billing alerts | К9 |
| 9 | Automatic backups | М1 |

## Other reels

| Reel | About | Items |
|---|---|---|
| DeMh8MwM2c_ | Bots break into SSH: Fail2Ban, CrowdSec, Endlessh and the prompt «don't lock yourself out» | С1–С7, С9, [server.md](../server.md) |
| DeuKBlMImL7 | `/.env`, `/.git` and a database archive in the site root | А1, А2, А3 |
| DfkVuuEzHFV | Bots look for `/.env` and `/.git`, block dot files in nginx | А1, А2, А4 |
| DfCSD2ODGu9 | `/api/users` without a check; a Cloudflare skill, «one run catches half» | П2, П3, Т1, [tools.md](../tools.md) |
| DfMtHt2IwmC | Strix — an open-source AI pentester | Т5, [tools.md](../tools.md) |
| Df_4ZSjhgI8 | Claude-BugHunter + Burp MCP | Т5, Д9, [tools.md](../tools.md) |
| DgCDVyAKtuc | Shannon — an AI pentester with confirmed holes | Т5, [tools.md](../tools.md) |
| Dge1Ojds9qQ | Practice projects: a honeypot, HTTP vs HTTPS in Wireshark, your own 2FA code generator | М5 and П6 (2FA via an app, not SMS), З1 (HTTPS), С1 (bots are visible without a trap). The honeypot and the own generator were not taken into the checklist: these are practice exercises, and a trap on the server risks taking up a port (see С8) |
| DZmTu7Kgr0W | The mukul975/Anthropic-Cybersecurity-Skills repository: 818 security skills for AI agents (Apache-2.0, not affiliated with Anthropic) | The ideas are retold in our own words and checked against the documentation (the `ACS:` label in the sources): Б9, К13–К16, П16–П28, О8–О10, В6–В15, Ф4, А9–А11, З8–З10, Д10–Д18, С12–С17, И8–И18, М8–М20, ТГ13–ТГ16, groups 16–21 (ДП, ЗЛ, ЛВ, ВЛ, Н, МОБ), [incident.md](../incident.md), 10 new `check_site.py` steps. We do not install the kit itself into Claude: 818 skill descriptions compete with the BeSecurity skills for the model's choice, and Claude may pick someone else's skill instead of ours |
| DgFlIFHiJab | An AI key in GitHub, personal data in ChatGPT, no notification to РКН | К2, К4, К9, И5, И7, М6 (the legal part — the BeRKN repository) |
| Df4CPo4sQCc | A repeat of the 27 checks, plus 4 new items | П13, Л1 (former П14), Д3, А1–А3, Л2 |

## What the reels did not have

Items labelled **Р** (our own research) and the group [ТГ1–ТГ12](15-telegram.md) were added beyond the reels — from platform documentation and security bulletins. The sources are in the items themselves and in [SOURCES.md](../../SOURCES.md).
