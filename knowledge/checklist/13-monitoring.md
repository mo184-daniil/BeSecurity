# 13. Backups, monitoring, response (М1–М20)

> Always needed. Barely visible in code: the agent marks «?» and writes what the person should open. The order of actions after a hack — [incident.md](../incident.md). Current as of 04.12.2026. Contents — [INDEX.md](INDEX.md).

### М1 · Automatic database backups, restore tested · высоко
- **Must be:** automatic backups are on, restore has been tested at least once.
- **How to check:** Supabase → Database → Backups or the hosting panel.
- **How to fix:** turn on backups; restore a copy into a separate project and make sure the data is there.
- **Source:** 9·9, Р.

### М2 · Alerts on errors and spikes of 401, 403, 429 · средне
- **Must be:** you learn about a spike of errors and denials before your users do.
- **How to check:** Sentry or hosting logs — there is an alert rule.
- **How to fix:** connect error collection and alerts to email or Telegram.
- **Source:** Р.

### М3 · — merged into Б1
Supabase emails about tables without RLS are now part of Б1.

### М4 · No bots among sign-ups in the first week · средне
- **Must be:** no batches of accounts with the same email pattern within minutes.
- **How to check:** the person: the users table.
- **How to fix:** captcha (П10), limits (Л1), delete the bots.
- **Source:** Р.

### М5 · People's access is under control · высоко
- **Must be:** it is known who has access to GitHub, hosting, the database, the payment provider, the domain registrar, email; everywhere two-factor protection via an authenticator app (TOTP codes) or a physical key / passkey, not SMS. The main accounts are written down as a list: registrar, DNS (for example, Cloudflare), hosting, GitHub, recovery email, password manager, cloud, npm and Docker Hub (if you publish), your Telegram if you have a bot (ТГ14). Each has 2FA on and recovery codes saved. The registrar and email are the master keys: whoever gets them will take over everything else (ДП6, ВЛ5).
- **How to check:** once a month — the list of people in each dashboard and which second factor each of them has on.
- **How to fix:** remove extra people, turn on 2FA via an app or a key. SMS — only as a backup method, if the dashboard offers nothing else: the number can be reissued to someone else's SIM card or ported to another carrier, and the codes will go to a scammer. NIST classifies SMS and calls as "restricted" second-factor methods.
- **Source:** Р, Dge1Ojds9qQ; NIST SP 800-63B-4, section 3.1.3.3: https://pages.nist.gov/800-63-4/sp800-63b.html; ACS: performing-service-account-audit.

### М6 · There is a plan for a leak · высоко
- **Must be:** one page with the order: reissue the keys, close the hole, notify the regulator if personal data is affected — under the law of your country and your users' countries. In the EU (GDPR, Art. 33) — the supervisory authority within 72 hours; in Russia — РКН: initial notification within 24 hours, results of the investigation within 72 hours (ч. 3.1 ст. 21 152-ФЗ). This is not legal advice, check it against the BeRKN repository.
- **How to check:** the page exists and everyone responsible for the service knows where it is.
- **How to fix:** write the page following the steps above. A ready order of actions for any incident, including a hack of your own VPS — [incident.md](../incident.md): copy it somewhere outside the product and add your contacts.
- **Source:** Р.

### М7 · Security bulletins for your stack · средне
- **Must be:** once a month the bulletins of your stack are read (Vercel, Supabase, Next.js, Telegram Bot API — whatever you use).
- **How to check:** —
- **How to fix:** subscribe to the mailing lists and to GitHub Advisories of your packages (Watch → Security alerts).
- **Source:** Р.

### М8 · The app writes a security event log · высоко
- **Must be:** a separate record for each important event: successful and failed login, logout, password reset request and completion, change of email or password, 2FA turned on or off, manual change of role, plan or balance, actions in the admin panel, creation and deletion of an API key, data export, payment webhook accepted or rejected, a 403 denial on someone else's object. Fields: UTC time, `user_id`, IP, browser, action, result, object id. No passwords, tokens or keys (К10). Records are only appended and kept for at least 90 days.
- **How to check:** the agent: looks for `audit`, `audit_log`, `security_event`, `logEvent` and the places where the events from the list happen (the list is in «Must be»: `items.py show М8`). A request log (`morgan`, hosting logs) does not count; the `auth.audit_log_entries` table in Supabase covers only login, not the admin panel and not payments.
- **How to fix:** an `audit_log` table: only the server inserts, only the admin reads, UPDATE and DELETE are forbidden (in Supabase — with RLS policies); one function `logEvent(action, userId, meta)` and a call to it in every place from the list.
- **Source:** ACS: detecting-anomalous-authentication-patterns, hunting-credential-stuffing-attacks, detecting-api-enumeration-attacks, implementing-log-integrity-with-blockchain; Р.

### М9 · Alarming events reach you right away · высоко
- **Must be:** a message in Telegram or by email when: a login to the admin panel from a new country or device; a new admin appeared or a role changed; a decoy fired ([18-decoys.md](18-decoys.md)); a payment webhook came with a wrong signature; a spike of failed logins, sign-ups or 403 denials from one user (М12); AI spend per hour is above the threshold (И16); a backup was not made (М17); the bot does not respond or its webhook changed (ТГ15). No stream of trivia: if there are more than a few alerts a day, people stop reading them. A client error (a malformed request, a broken file, a 400–422 response) does not wake the owner: it goes to the log, and a signal goes only on a spike. Exception — payment webhook rejections: a signal is always needed for them (О19).
- **How to check:** the person: which events from the list (`items.py show М9`) send a message. The agent: is there an alert call next to the М8 records. Separately open the global error handler (`exception_handler(Exception)`, `app.use((err, …`, `onError`) and the background job wrappers: a signal to the owner on **any** exception, including a client error (`ValueError`, a broken file, a bad link), — ✗: one person with broken files will drown the real alarms. And the other way round: a background job failure reached neither the log nor the signal — also ✗.
- **How to fix:** a function `notifyOwner(text)` — via a separate service bot (not the one clients use) or by email; call it from `logEvent` for the events in the list; merge repeats of one event within 10 minutes into one message. For client errors — a separate exception class: a log entry without a signal.
- **Source:** ACS: implementing-alert-fatigue-reduction, detecting-anomalous-authentication-patterns, implementing-security-monitoring-with-datadog; Р.

### М10 · External monitoring: the site is alive, disk and CPU are watched · средне
- **Must be:** availability is checked from outside, not from the same server. On your own VPS — a signal when the disk is more than 85% full (a full disk crashes the database and stops the logs) and when the CPU stays at 100% for a long time (a frequent sign of a miner after a hack). Certificate expiry — З9, domain expiry — ДП6.
- **How to check:** the person: is there an external monitor and where it sends the signal. On the VPS: `df -h`, `journalctl --disk-usage`.
- **How to fix:** UptimeRobot (free — 50 monitors, a check every 5 minutes), Better Stack or Uptime Kuma on another machine; CPU and disk signals — in the hosting panel; on the VPS — `SystemMaxUse=500M` in `/etc/systemd/journald.conf` and a size limit for Docker logs (Н4).
- **Source:** ACS: performing-ssl-certificate-lifecycle-management, implementing-attack-surface-management, detecting-cryptomining-in-cloud; https://uptimerobot.com/pricing/

### М11 · Logs are kept longer than the hosting keeps them · средне
- **Must be:** request logs and М8 events are stored outside the server and kept for at least 30 days. Hostings keep little: Vercel — 1 hour on Hobby and 1 day on Pro; Supabase (API and database logs) — 1 day on Free and 7 on Pro. Hacks are often discovered weeks later — by then the traces are already gone.
- **How to check:** the person: the hosting plan and where the logs go. The agent: is there log shipping outside (drain, logger transport).
- **How to fix:** Vercel — Drains (only Pro and Enterprise) to Better Stack, Axiom or Grafana Cloud; on Hobby — write important events to your own М8 table. Your own VPS — forward journald or rsyslog to another machine or to the same service.
- **Source:** ACS: implementing-syslog-centralization-with-rsyslog, implementing-log-integrity-with-blockchain; https://vercel.com/docs/logs/runtime, https://vercel.com/docs/drains, https://supabase.com/docs/guides/telemetry/logs

### М12 · Id enumeration, password guessing and mass reading are visible · средне
- **Must be:** the app notices: many failed logins to one account from different IPs (guessing with leaked password databases); many 403 or 404 denials on other people's ids from one user (enumeration); one user reads hundreds of records within minutes. A trigger means a record in М8 and a signal (М9).
- **How to check:** the agent: are there such counters. Staging: 30 requests in a row to other people's ids → the signal arrived.
- **How to fix:** counters in Redis or a table over 10 minutes: `fail:acct:<почта>`, `deny:user:<id>`, `read:user:<id>`; above the threshold — a signal and a temporary pause (Л1, ЗЛ1).
- **Source:** ACS: detecting-api-enumeration-attacks, hunting-credential-stuffing-attacks, detecting-anomalous-authentication-patterns, performing-user-behavior-analytics.

### М13 · You find out about leaks of your emails and keys · низко
- **Must be:** work emails are subscribed to leak alerts; once a month — a search for your domain and your key prefixes in public code.
- **How to check:** the person.
- **How to fix:** Have I Been Pwned → Notify me for each of your emails; a search across the whole domain — in the HIBP dashboard after domain verification (terms — on the site). `gh search code "<домен>"` and a GitHub search by the project name. Found your key — К3 and [incident.md](../incident.md).
- **Source:** ACS: performing-paste-site-monitoring-for-credentials, monitoring-darkweb-sources, detecting-aws-credential-exposure-with-trufflehog.

### М14 · A copy of the database, files and configs is stored outside the server and the hosting account · высоко
- **Must be:** once a day a copy of the database, uploaded files and configs (`/etc/nginx`, compose files) goes where neither the server nor the hosting account can reach. Secrets — in a password manager, not in the copy. Hosting snapshots are not enough: they are in the same account. Supabase has no automatic backups on Free, 7 days on Pro, and files from Storage are not included in the database backup.
- **How to check:** the person and the agent: where the copies are and what makes them (`crontab -l`, `systemctl list-timers`, scheduled GitHub Actions); the date of the last successful copy.
- **How to fix:** on a schedule `pg_dump` or `supabase db dump` plus a bucket export → restic to storage of another provider (Backblaze B2, S3, Cloudflare R2). The 3-2-1 rule: three copies, two media, one off-site.
- **Source:** ACS: implementing-ransomware-backup-strategy, implementing-immutable-backup-with-restic, recovering-from-ransomware-attack; https://supabase.com/docs/guides/platform/backups

### М15 · The backup cannot be deleted with the key that writes it · высоко
- **Must be:** an intruder or ransomware deletes everything it can reach from the server. The key the server uses to write copies cannot delete them.
- **How to check:** the person: the key's permissions in the storage panel — does it have the delete permission.
- **How to fix:** one of the options: a B2 or S3 key without the delete permission, and old copies are cleaned up from another computer with a separate key; rest-server with `--append-only`; Object Lock in compliance mode for 30+ days (restic does not manage the lock period — before turning it on, check how it works together with `forget --prune`).
- **Source:** ACS: implementing-immutable-backup-with-restic, implementing-ransomware-backup-strategy.

### М16 · Copies are encrypted, the password is stored separately, there are restore points from 1–3 months back · высоко
- **Must be:** copies are encrypted before sending; their password is in a password manager, not only on the server; several restore points are kept: ransomware or silent data corruption is not noticed right away.
- **How to check:** the person: where the restic password is; `restic snapshots` — is there a copy a month old.
- **How to fix:** restic encrypts by itself; cleanup — `restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 6 --prune` from a machine that has the delete permission (М15). Lose the restic password — lose the backups.
- **Source:** ACS: implementing-immutable-backup-with-restic, implementing-ransomware-backup-strategy.

### М17 · A missed backup is visible, restore is tested · средне
- **Must be:** if a copy was not made, a signal arrives; once a quarter a copy is restored on a separate machine and the time it took is measured.
- **How to check:** the person: is there a heartbeat service; the date of the last restore test.
- **How to fix:** after a successful backup — `curl -fsS https://hc-ping.com/<uuid>` (healthchecks.io: free up to 20 checks; no ping — an email). Once a week `restic check`, once a month `restic check --read-data-subset=10%`; a Postgres dump is checked with `pg_restore --list <файл>`. Once a quarter — restore into an empty project and open a couple of records.
- **Source:** ACS: validating-backup-integrity-for-recovery, testing-ransomware-recovery-procedures; https://healthchecks.io/pricing/

### М18 · The service can be rebuilt from scratch · средне
- **Must be:** if the hosting or the account is gone, the service is brought back up from a note: environment variable names (without values), DNS zone export, webhook addresses (payments, bot), @BotFather settings, cron schedules, where the backups are and how to decrypt them.
- **How to check:** the person: the note exists and is stored outside the hosting (in a password manager or on your own machine).
- **How to fix:** write the note; a copy of the repository on your own machine — `git clone --mirror`; once a year walk through the note on an empty project.
- **Source:** ACS: recovering-from-ransomware-attack, testing-ransomware-recovery-procedures.

### М19 · There are kill switches in case of an attack · высоко
- **Must be:** within a minute, without editing code, you can close sign-ups, turn off AI features, put the site into maintenance mode, roll back the last deploy and stop the bot.
- **How to check:** the agent: are there flags (`SIGNUPS_ENABLED`, `AI_ENABLED`, `MAINTENANCE`) and where they are read. The person: knows where the rollback is.
- **How to fix:** flags — in a settings table or Vercel Edge Config (environment variables on Vercel take effect only after a new deploy), the check — in middleware and expensive routes; Vercel — Instant Rollback in Deployments; bot — `deleteWebhook` or stopping the process; Cloudflare — Under Attack mode.
- **Source:** ACS: containing-active-breach, implementing-ddos-mitigation-with-cloudflare, building-incident-response-playbook.

### М20 · A fire drill every six months · низко
- **Must be:** every six months you go through one scenario from [incident.md](../incident.md) "on paper" — for example, "a payment key leaked" or "the server was encrypted" — and notice where you got stuck.
- **How to check:** the person: the date of the last drill and what was fixed after it.
- **How to fix:** 30 minutes: pick a scenario, go through the steps, make sure the access, recovery codes and backups are in place; update incident.md and the М18 note.
- **Source:** ACS: performing-soc-tabletop-exercise, performing-ransomware-tabletop-exercise, conducting-post-incident-lessons-learned.
