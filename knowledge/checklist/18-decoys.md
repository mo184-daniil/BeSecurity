# 18. Decoys: be the first to know about a breach (ЛВ1–ЛВ5)

> Optional, but cheap. A decoy is a fake key, record or file that no honest party uses: if it is touched, someone is already inside, and there are almost no false alarms. The person creates the decoys on canarytokens.org (free, an email for alerts is needed). Check each decoy once after setting it up. Keep the list of which decoy lies where with you (in a password manager), not in the repository. Do not put decoys into a public repository: GitHub scanners will trigger them every day. If a decoy fires — [incident.md](../incident.md). Current as of 04.12.2026. Table of contents — [INDEX.md](INDEX.md).

### ЛВ1 · A decoy key among the real secrets · средне
- **Must be:** a fake AWS key from canarytokens.org (the AWS keys type) lies where the real secrets are: on the server — in `~/.aws/credentials` under a profile like `[backup-admin]` or in `.env` as `AWS_BACKUP_KEY`; in the hosting variables; in the CI secrets; in the local `.env`. Each place gets its own token: from the alert you can see where it leaked from. If someone pulls out the files and tries the key, an email arrives.
- **How to check:** the person: a test call with this key (for example, `aws sts get-caller-identity --profile backup-admin`) → the email from canarytokens has arrived.
- **How to fix:** create the tokens and place them. Do not put them into the repository: the key looks like a real `AKIA…`, and the secret scanner (К1, К6) will rightly raise an alarm.
- **Source:** ACS: deploying-honeytokens-and-canarytokens, implementing-honeytokens-for-breach-detection, implementing-deception-based-detection-with-canarytoken, deploying-cloud-deception-with-decoy-resources.

### ЛВ2 · A decoy row in the users database · средне
- **Must be:** the users table has a fake user with a unique alias email that appears nowhere else. An email to this address means the database has leaked: through a dump, a backup, an export or a contractor.
- **How to check:** the person: an email to the alias reaches you. Agent: newsletters and analytics exclude this user.
- **How to fix:** the alias — via Cloudflare Email Routing, SimpleLogin or a similar forwarding service; the user has an `is_canary` flag that excludes them from newsletters, emails and reports, otherwise the decoy will fire from your own emails.
- **Source:** ACS: implementing-honeytokens-for-breach-detection, deploying-honeytokens-and-canarytokens.

### ЛВ3 · A decoy key inside the product · низко
- **Must be:** the server config holds a fake «admin API» key. A request with it is written to the log (М8) and sends an alert (М9), and gets an ordinary 401 in response.
- **How to check:** agent: whether the middleware checks the decoy key. The person: a request with it → the alert has arrived.
- **How to fix:** a constant `DECOY_ADMIN_KEY` in the server variables; middleware: a header with this key → `logEvent('decoy', …)` and `notifyOwner`. Do not put it into code that goes to the browser — otherwise it will fire from curious visitors.
- **Source:** ACS: implementing-deception-based-detection-with-canarytoken, deploying-cloud-deception-with-decoy-resources; Р.

### ЛВ4 · A decoy document with the owner · низко
- **Must be:** the owner's mail and cloud drive hold a document with a tempting name («доступы к серверу.docx», «пароли.pdf») that reports when it is opened. If the mail or the drive is hijacked, you will know.
- **How to check:** the person: open the document on another device → the email has arrived.
- **How to fix:** canarytokens.org → the MS Word or Acrobat PDF type; put it in the mail (as an email to yourself), the cloud drive and the projects folder on the laptop. It fires when the document is opened in a program with internet access; without a network it does not.
- **Source:** ACS: deploying-honeytokens-and-canarytokens, implementing-deception-based-detection-with-canarytoken.

### ЛВ5 · A trap field in public forms · низко
- **Must be:** sign-up, feedback and subscription forms have a hidden field that a human does not see and does not fill in. If it is filled in, it is a bot: the request is quietly rejected and written to the log. An addition to the captcha (П10), not a replacement.
- **How to check:** agent: whether there is a hidden field and a check on the server.
- **How to fix:** a field with an ordinary name (`website`), hidden via CSS (not `type="hidden"`), with `tabindex="-1"`, `autocomplete="off"` and `aria-hidden="true"`; server: the field is not empty → reply «успешно», but do nothing.
- **Source:** Р.
