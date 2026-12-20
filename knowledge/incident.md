# If something happened: a plan for one person

> The order of actions after a hack, a leaked key or database, a hijacked account. Prepare it in advance, read it when things are already bad, so the steps are short and in order. Checklist item: М6 ([13-monitoring.md](checklist/13-monitoring.md)). Copy this file somewhere outside the product (password manager, notes): if your hosting or GitHub is hacked, the repository may be unavailable.
> Legal notification duties (to whom and by when) depend on the country — yours and your users'; details are in the BeRKN repository. **Not legal advice.** Current as of 04.12.2026.

## In advance — once, 1–2 hours

- A list of your main accounts with 2FA and recovery codes — in a password manager (М5, ВЛ2).
- A note «how to bring it up from scratch» (М18) and backups outside the hosting account (М14–М17).
- Kill switches: close registration, turn off AI, maintenance mode, deploy rollback (М19).
- Where to look at the logs (М8, М11) and where the signals go (М9).
- Links to the support of hosting, database, payment provider, registrar — next to this file.

## Steps during an incident

0. **Write it down.** Open a note and write the time (UTC) and every action. It helps with finding the cause, notifications and support.
1. **10 minutes to assess.** What do you see: a leaked key, an open database, a foreign login, a changed site, money leaving, everything encrypted? Are user data and money affected? Find your scenario below.
2. **Stop the damage.** Kill switches (М19): registration, AI, bot. Block the suspicious account, close what is open (bucket, table, address). Do not delete traces.
3. **Preserve traces.** A server snapshot, an export of hosting and database logs (they live for hours or days, М11), screenshots, alert emails.
4. **Change the keys.** Everything that could have leaked: API keys, database keys, webhook secrets, bot token, SSH keys, passwords. For each, in this order: issue a new one → put it into the hosting → deploy → revoke the old one (К3).
5. **Throw out the intruders.** End all sessions of users and admins (change the session secret or «sign out everywhere»); delete unknown admins, OAuth apps, deploy keys, tokens (ВЛ3).
6. **Find the way in and what they left for later.** In the logs — how they got in. Persistence is usually this: new admins and API keys in the database; forwarding rules in the mail (ВЛ5); deploy keys and workflow changes in GitHub; new users and keys in the cloud; foreign webhook addresses at the payment provider and the bot (ТГ15); on the server — `authorized_keys`, cron, systemd services.
7. **Close the hole** and make sure it is closed: the checklist item and a recheck (`besecurity-recheck`).
8. **Restore the data** from a copy made before the hack (М14). Not from the latest one: it may already be corrupted.
9. **Tell people.** Users — what happened, which data is affected, what to do (change the password, do not believe emails «from us» asking to pay). The regulator — if personal data is affected, under the law of your country and your users' countries (М6, BeRKN): deadlines there range from one day to three. The payment provider and other providers — if their keys or card data leaked. Do not promise what you do not know yet.
10. **Review after a week.** What happened, why it was not noticed earlier, what to change: checklist items, signals (М9), this file.

## Scenarios

### A key leaked (in git, in a chat, in page code)
- Change it right away (step 4), then check whether it was used: the request log and the spending in the provider's dashboard. Clean the git history after the change, not instead of it (К3).
- Supabase: a new `sb_secret_…` key is issued and the old one is deleted in Settings → API Keys (deletion cannot be undone). If the old `service_role` leaked — turn off the legacy keys in the same place and revoke the legacy JWT secret: the keys are signed with it, and while it is trusted, the leaked key works.
- AI or SMS key — spending and the cap (К9). Payment key — the log of operations and webhooks in the payment provider's dashboard. Bot token — `/token` in @BotFather (ТГ6) and `getWebhookInfo`.

### A database or bucket is open
- Close it (Б1, Б4), then use the API logs to find out whether the data was read. In Supabase the logs are kept for 1 day on Free and 7 on Pro — export them right away.
- If outsiders read personal data, it is a leak: step 9.

### Your account was hijacked (mail, GitHub, hosting, registrar, Telegram)
- Get access back through recovery codes or support — from a clean device (ВЛ4).
- Change the password and check the second factor: has someone else's number, key or app been added.
- Mail — forwarding rules (ВЛ5); GitHub — tokens, keys, apps, Security log (ВЛ3); registrar — DNS records and contacts (ДП6); Telegram — ТГ14.
- Then — steps 4–6 for everything that was accessible from this account.

### The site was changed or the server is mining
- Your own VPS — the section below. Vercel and similar — roll the deploy back (Instant Rollback) and find out who deployed what: commits and workflows in GitHub, hosting tokens, environment variables.

### Money is leaving
- AI or SMS — turn the feature off (М19), change the key, set a cap (К9).
- Stolen-card testing or bonus farming — ЗЛ4, ЗЛ6; write to the payment provider's support before it closes your account.

### Credited without payment, or money came but no goods
- Stop crediting through this payment provider, not the whole site: the kill switch (М19); if there is none — close the webhook address on your side (nginx or Cloudflare, reply 503) and remove the pay button. Do not delete the address in the payment provider's dashboard: it will send the events again, and credit by hand what did not arrive.
- Do not erase anything: export the payment log, the webhook request log and the list of payments from the dashboard for the whole period.
- Reconcile both ways (О7). Credited more than in the dashboard — look for payment IDs with `#`, `?`, `/`, `%` or a space (О11), two credits for one order (О5), test payments (О12). More in the dashboard than credited — a failure while crediting (О13): give people what they bought by hand.
- Close the hole and prove it with a test attack (`besecurity-payments-attack`), only then turn crediting back on. Remove the extra credits from the list, one by one: honest buyers are among them.
- The webhook secret or the payment key could have leaked — change it (step 4). Refunds and disputes — through the payment provider's support.

### Everything is encrypted or deleted
- Do not pay the ransom; do not touch what is left — take a snapshot (step 3).
- Bring the service up from scratch using the note (М18) on a clean server or in a new account; data — from a copy outside the account (М14–М16).
- Change all keys (step 4): since they reached the data, they have the keys too.

## If the VPS was hacked

1. A server snapshot in the hosting panel before any action: it is both evidence and a copy.
2. The firewall in the hosting panel lets in only your IP; log in through the hosting's web console.
3. Do not «clean» the server, bring up a new one from a clean image following checklist 12 ([12-server.md](checklist/12-server.md), [server.md](server.md)).
4. Take the data from a backup made before the hack (М14).
5. Change everything that was on the server: `.env`, database passwords, API keys, payment keys, bot token, SSH keys from the server (К3).
6. Check: GitHub — new deploy keys, workflow changes, new tokens; other servers — `authorized_keys`; cloud — new users and keys.
7. Close the way they came in. Find it in the logs: an old package, an open panel, a weak password.

## Sources

- ACS (github.com/mukul975/Anthropic-Cybersecurity-Skills, Apache-2.0; paraphrased in own words): building-incident-response-playbook, containing-active-breach, eradicating-malware-from-infected-systems, performing-cloud-incident-containment-procedures, conducting-cloud-incident-response, collecting-volatile-evidence-from-compromised-host, recovering-from-ransomware-attack, conducting-post-incident-lessons-learned.
- Supabase: https://supabase.com/docs/guides/security/rotate-leaked-api-keys, https://supabase.com/docs/guides/telemetry/logs
- Р — the order of steps for one person.
