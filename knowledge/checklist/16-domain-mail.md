# 16. Domain and mail: forged emails, lookalikes, losing the domain (ДП1–ДП7)

> Needed if the product has its own domain, even if no emails are sent from it: without protective records, an email «from you» can be forged from any server. The script `check_site.py` checks ДП1, ДП2, ДП5 and ДП6 using public DNS records (via DNS over HTTPS) and RDAP for the second-level domain; these services see the domain name — if you don't want that, use `--no-dns`. Records are changed in the DNS hosting panel (Cloudflare or the registrar). A mistake in SPF or DMARC will send your own emails to spam, so change them step by step and check by sending an email to yourself. Current as of 04.12.2026. Table of contents — [INDEX.md](INDEX.md).

### ДП1 · The domain has SPF and DMARC · высоко
- **Must be:** one TXT record `v=spf1 … -all` (or `~all`) that lists all services sending emails from the domain; a TXT record at `_dmarc.<домен>` with `p=quarantine` or `p=reject` and a report address `rua=`. Without DMARC, an email «from support@<your domain>» sent from someone else's server reaches users — the classic «оплатите счёт» phishing.
- **How to check:** script — line `[ДП1]` (two `v=spf1` records or `+all` — ✗; `?all` or no `all` — «!»; there is MX but no SPF — «!»; no DMARC — ✗; `p=none` — «!»). The script does not look at the `rua=` address — check it by eye. The person: an email to yourself in Gmail → «Показать оригинал» → SPF and DMARC `PASS`; a step-by-step breakdown — learndmarc.com.
- **How to fix:** gather all senders into one SPF record (`include:` of the mail, newsletters, payment provider). Introduce DMARC step by step: `p=none` with `rua=` for 2–4 weeks → read the reports → `p=quarantine` → `p=reject`. Reports are convenient to read in Cloudflare DMARC Management (on all plans, if DNS is at Cloudflare) or Postmark DMARC Digests.
- **Source:** ACS: implementing-dmarc-dkim-spf-email-security, performing-dmarc-policy-enforcement-rollout, analyzing-email-headers-for-phishing-investigation; https://developers.cloudflare.com/dmarc-management/

### ДП2 · Domains without mail explicitly forbid forging it · средне · if the domain has no mail
- **Must be:** every domain of yours without mail (the main one, if no emails are sent from it, as well as spare ones, old ones, landing pages): `v=spf1 -all`, `_dmarc` with `p=reject` and a null MX — `MX 0 .` (RFC 7505). A domain with no records at all is the easiest to forge.
- **How to check:** script — line `[ДП2]` (the domain has no MX, and SPF and DMARC do not forbid emails — «!»). Your other domains — with the same script, one at a time.
- **How to fix:** three records in DNS: TXT `v=spf1 -all` at the domain root, TXT `v=DMARC1; p=reject` at `_dmarc`, MX with priority 0 and value `.`.
- **Source:** ACS: implementing-dmarc-dkim-spf-email-security; https://www.rfc-editor.org/rfc/rfc7505

### ДП3 · Emails are signed with your domain's DKIM · средне
- **Must be:** every service that sends emails from the domain (mail, newsletters, sign-in emails via your own SMTP) signs them with your domain's DKIM key. Then DMARC passes even for forwarded emails.
- **How to check:** the person: an email from each service to yourself → «Показать оригинал» → `dkim=pass header.d=<твой домен>`, not the service's domain.
- **How to fix:** in the service's dashboard — the domain verification section (Domain authentication) → add to DNS the issued records of the form `<селектор>._domainkey`.
- **Source:** ACS: implementing-dmarc-dkim-spf-email-security, analyzing-email-headers-for-phishing-investigation.

### ДП4 · Lookalike domains and certificates in your name are watched · средне
- **Must be:** once a month you check whether lookalike domains (`examp1e.com`, `example-pay.com`) with a site or mail have appeared and which certificates have been issued for your domain. Issued certificates are public: from them, within a minute, people find both phishing lookalikes and your staging subdomains (А7).
- **How to check:** the person: dnstwist — `dnstwist --registered --mxcheck <домен>` or the web version dnstwist.it; certificates — `https://crt.sh/?identity=%25.<домен>`. Alerts about new certificates for your domain — Certificate Transparency Monitoring in Cloudflare (SSL/TLS → Edge Certificates; does not catch lookalikes) or Cert Spotter (paid, has a trial period).
- **How to fix:** a lookalike with phishing — a complaint to the lookalike's registrar and hosting (the abuse address is in whois), to Google Safe Browsing (the Report Phishing form) and to Cloudflare, if the site is behind it. Someone else's certificate for your domain — check DNS and access (ДП6, М5) and go through [incident.md](../incident.md).
- **Source:** ACS: analyzing-typosquatting-domains-with-dnstwist, analyzing-certificate-transparency-for-phishing, auditing-tls-certificate-transparency-logs, analyzing-tls-certificate-transparency-logs, performing-brand-monitoring-for-impersonation; https://developers.cloudflare.com/ssl/edge-certificates/additional-options/certificate-transparency-monitoring/, https://sslmate.com/certspotter/pricing

### ДП5 · The CAA record lets in only your own certificate authorities · низко
- **Must be:** a CAA record in DNS lists the certificate authorities that may issue certificates for the domain; the rest will refuse an attacker.
- **How to check:** script — line `[ДП5]` (CAA present — ✓ with the list of authorities; absent — «·», optional).
- **How to fix:** find out in the hosting's help which authorities it issues certificates with, and list them all: `0 issue "letsencrypt.org"` and so on. A mistake breaks certificate renewal — the site will stop opening. Cloudflare with Universal SSL adds its own authorities itself as soon as any CAA record appears in the zone.
- **Source:** ACS: auditing-tls-certificate-transparency-logs; https://developers.cloudflare.com/ssl/edge-certificates/caa-records/

### ДП6 · The domain is protected at the registrar and will not expire · высоко
- **Must be:** auto-renewal is on and a working card is attached; 2FA at the registrar and the DNS hosting (М5); transfer lock is on; the recovery email at the registrar is not on this same domain. An expired domain gets bought up, and the new owner receives password reset emails, OAuth redirects and the bot's webhook.
- **How to check:** script — line `[ДП6]` (expiry from RDAP: 30 days or less — «!», 7 or less — ✗; the status has no «client transfer prohibited» — «!»). .ru and .рф have no RDAP (they are not in IANA's RDAP list), nor do some other zones — there it is «?», look in the registrar's dashboard.
- **How to fix:** turn on auto-renewal and transfer lock, 2FA via an app or a key, move the recovery email to another domain. DNSSEC — optional: turn it on both at the DNS hosting and at the registrar; before changing the DNS provider, turn it off first, otherwise the domain will stop opening.
- **Source:** ACS: hunting-for-dns-based-persistence, auditing-tls-certificate-transparency-logs; https://data.iana.org/rdap/dns.json

### ДП7 · You find out that the site was cloned for phishing · низко
- **Must be:** if someone copied your sign-in page to their own domain, you get an alert.
- **How to check:** agent: whether the sign-in page has a domain check or a decoy token.
- **How to fix:** without code — the Cloned Website token from canarytokens.org (a piece of JS on the sign-in page, fires on someone else's domain). On your own — a script compares `location.hostname` with your domain and, on a mismatch, sends `navigator.sendBeacon` to your own address, which writes to the log (М8) and sends an alert (М9). Another sign — someone else's `Referer` in the logs when the lookalike loads your images and scripts.
- **Source:** ACS: implementing-canary-tokens-for-network-intrusion, performing-adversary-in-the-middle-phishing-detection.
