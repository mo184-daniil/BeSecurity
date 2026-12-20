# 14. Checking by attacking yourself (Т1–Т5)

> Always needed. These items are about the testing process itself — the BeSecurity pipeline covers them stage by stage. Attacks — only on what is yours and only on staging ([law.md](../law.md)). Current as of 02.12.2026. Contents — [INDEX.md](INDEX.md).

### Т1 · Full code audit, twice · высоко
- **Must be:** a full audit of all the code (not only the diff) with a report «что нашёл, что исправил». The audit is run **twice**, the second time — in a new chat: according to Cloudflare, one run found about half of what all the repeated runs found together (half of what all the runs found, not of all the holes).
- **How to check:** stage 1 (skill `besecurity-audit`, agent `security-auditor`) or the Cloudflare skill `security-audit` as a second opinion ([tools.md](../tools.md)).
- **How to fix:** run a second pass, compare the fingerprints of the findings.
- **Source:** 27·27, DfCSD2ODGu9.

### Т2 · Every fix is verified by a repeat check · высоко
- **Must be:** after the fix, the same check method shows «закрыто».
- **How to check:** stage 5 (skill `besecurity-recheck`).
- **How to fix:** repeat the check of the item; not closed — return it to the plan.
- **Source:** 27·26.

### Т3 · Manual 12-point attack on staging · высоко
- **Must be:** with two test accounts on staging, 12 attacks have been run: `/admin` and `' OR 1=1`, someone else's ID, keys in the code, price and −1 quantity, fake payment, promo code 20 times, `role: admin` at sign-up, «игнорируй инструкции», a script in the name, a file with an injection, `/.env` and `/.git`, a request straight to the database.
- **How to check:** stage 2 (skill `besecurity-attack`, agent `security-pentester`), only with the authorization file.
- **How to fix:** findings go to the plan (stage 3).
- **Source:** Dga1zquI8H3.

### Т4 · Passive check after every deploy · средне
- **Must be:** after a deploy — the script against the live site, once a month — ZAP Baseline.
- **How to check:** the agent — only `python <набор>/scripts/check_site.py <домен>` (one domain — one command). MDN HTTP Observatory and ZAP Baseline against the production domain are run by **the person** themselves: ZAP makes hundreds of requests in a minute, check your hosting's rules first ([law.md](../law.md)). The agent runs ZAP only at stage 2, against staging and with `--pull never` ([tools.md](../tools.md)).
- **How to fix:** findings — to the plan.
- **Source:** Р.

### Т5 · Once a quarter — an AI pentester on staging · средне
- **Must be:** if there is staging — once a quarter Shannon, Strix or ZAP full scan.
- **How to check:** only with the authorization file and the hosting rules ([law.md](../law.md)), stage 2.
- **How to fix:** findings — to the plan.
- **Source:** DgCDVyAKtuc, DfMtHt2IwmC, Df_4ZSjhgI8.
