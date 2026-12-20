# 17. Abuse: account takeover, bonus farming, stolen cards (ЗЛ1–ЗЛ8)

> Needed if the product has sign-up, a free quota, a trial period, payments or bonuses. This is not about hacking the code but about honest features used for harm: money leaks through free periods, SMS, referrals and chargebacks. Related items: the IP limit and the real IP behind a proxy — Л1, direct access to the server bypassing the CDN — А11, refunds and chargebacks — О9, forms that send emails — В13, users' API keys — П24. Current as of 04.12.2026. Table of contents — [INDEX.md](INDEX.md).

### ЗЛ1 · Takeover of users' accounts is noticed and slowed down · высоко
- **Must be:** password guessing from leaked-password databases comes from thousands of IPs, and the IP limit (Л1) does not catch it. So there is a limit on failed sign-ins per account, and a spike of such sign-ins is visible to you (М12). The rest is in related items: changing the email, password and 2FA — with re-verification and an email (П21); an email about a new sign-in and «выйти на всех устройствах» (П25).
- **How to check:** agent: whether there is a counter of failed sign-ins per account, not only per IP; whether refresh tokens are single-use. Supabase: the Security notifications templates (emails about a password, email or 2FA change) are turned on. Staging: 10 wrong passwords for one account from different IPs → sign-in gets slowed down.
- **How to fix:** a counter `fail:acct:<почта>` over 15 minutes → captcha or a pause, not a permanent lock (otherwise anyone can lock out the owner); an email to the owner about a series of failed sign-ins; the refresh token is single-use — reusing an old one kills all sessions.
- **Source:** ACS: hunting-credential-stuffing-attacks, detecting-anomalous-authentication-patterns, hunting-saas-sso-token-abuse, detecting-oauth-token-theft; https://supabase.com/changelog/40349-notify-users-about-security-sensitive-actions-on-their-accounts

### ЗЛ2 · Disposable emails and «same person — new account» · средне · if the free quota is given per account
- **Must be:** free credits are drained with batches of accounts: disposable emails, `name+1@gmail.com`, `n.a.m.e@gmail.com`. Email uniqueness is checked on the normalized form; disposable domains do not get the free quota.
- **How to check:** agent: whether sign-up has normalization (lower case, no `+…`, no dots for Gmail) and a check against a list of disposable domains. Staging: sign-up with `test+2@gmail.com` when `test@gmail.com` exists → no free quota.
- **How to fix:** store the normalized form next to the email, with a unique index; the list of disposable domains — the `disposable-email-domains` repository on GitHub or the `mailchecker` package, update it once a month; the free quota — after the email is confirmed (П9).
- **Source:** Р.

### ЗЛ3 · One trial period per person · средне · if there is a trial period
- **Must be:** the trial period is tied not only to the account but also to a sign of the person: the card fingerprint, `user.id` in Telegram, the normalized email (ЗЛ2). A new account with the same card does not get a second trial period. Continuation of О6.
- **How to check:** agent: where «the trial period is due» is decided and by which fields. Staging: a second account with the same test card → no trial period.
- **How to fix:** Stripe — save `card.fingerprint` from PaymentMethod and check it before granting; Telegram — `user.id` from verified `initData` (ТГ1); a table «who has already had a trial period».
- **Source:** Р — https://docs.stripe.com/api/payment_methods/object

### ЗЛ4 · Payments are not used to test stolen cards · высоко · if you accept cards
- **Must be:** fraudsters test stolen cards with small payments through other people's payment forms: hundreds of attempts per hour, your fees and chargebacks grow, the payment provider may close the account. Only a signed-in user can create a payment, with an attempt limit and captcha; the payment provider's anti-fraud is turned on.
- **How to check:** agent: the route that creates a payment or subscription — whether sign-in is required, whether there is a limit (Л1, Л2) and captcha. The person: in the payment provider's dashboard — no spikes of declined payments.
- **How to fix:** sign-in + 3–5 payment attempts per hour per user and IP + Cloudflare Turnstile on the form; Stripe Radar with a rule on the number of attempts; for ЮKassa, CloudPayments and others — their anti-fraud in the settings (**[не проверено]**, сверь в их документации); an alert on a spike of declines (М9).
- **Source:** ACS: implementing-cloud-waf-rules, implementing-api-abuse-detection-with-rate-limiting; Р — https://docs.stripe.com/radar

### ЗЛ5 · SMS do not pump up the bill · высоко · if you send SMS
- **Must be:** bots order SMS codes to expensive numbers in other countries: the operator shares the revenue with the fraudster, and you pay the bill. SMS go only to the countries of your users, with a limit per number, IP and day.
- **How to check:** agent: the route that sends the code — limits and captcha. The person: in the SMS provider's dashboard — the list of allowed countries and a spending cap (К9).
- **How to fix:** Twilio — Geo Permissions (only the needed countries) and SMS Fraud Guard; other providers have the same country settings; captcha before sending; where possible — sign-in by email or via Telegram instead of SMS.
- **Source:** Р — https://www.twilio.com/docs/verify/preventing-toll-fraud

### ЗЛ6 · Invitation bonuses are not gamed · средне · if there is a referral program or bonuses
- **Must be:** the invitation bonus is credited for real value (the invitee's payment, a confirmed email and activity), not for sign-up; you cannot invite yourself; one bonus per «inviter — invitee» pair; parallel requests do not give a double bonus. After a refund (О9) the bonus is taken back. The partner's percentage comes only from payments **after** the linking, not from the whole past history.
- **How to check:** agent: where the bonus is credited and what is checked; whether the payment date is compared with the linking date; whether the partner can be changed retroactively. Staging: invite your own second account; 10 simultaneous requests to claim the bonus → one is credited (like О6).
- **How to fix:** crediting in a transaction with a unique index on the pair; the bonus is paid out after the invitee's first payment; a daily limit of bonuses per inviter; the link has a date, a partner is linked once.
- **Source:** ACS: testing-for-business-logic-vulnerabilities, exploiting-race-condition-vulnerabilities.

### ЗЛ7 · Paid content is not downloaded in full · средне · if you sell access to content or data
- **Must be:** one account downloads the whole base of articles, courses or data overnight. The API returns lists in pages of reasonable size, ids are not sequential, there is a daily read limit per user and an alert when it is exceeded (М12).
- **How to check:** agent: whether lists have a `limit` cap; whether a list returns the full text (П23); whether ids can be enumerated in sequence.
- **How to fix:** pagination with a maximum (for example, 50); in lists — only titles; UUID instead of sequential ids; a daily limit per user (Л2) and an alert.
- **Source:** ACS: exploiting-excessive-data-exposure-in-api, detecting-api-enumeration-attacks.

### ЗЛ8 · One paid account is not shared with everyone · низко · if the subscription is for one person
- **Must be:** you can see when one account is used at the same time from many devices and from different countries; the number of simultaneous sessions is limited.
- **How to check:** agent: whether the server counts active sessions per account.
- **How to fix:** a cap on active sessions (for example, 3), on a new sign-in the oldest one is signed out; an alert on sign-ins from several countries within an hour (М9); a list of their own sessions for the user (П25).
- **Source:** ACS: hunting-saas-sso-token-abuse, performing-user-behavior-analytics.
