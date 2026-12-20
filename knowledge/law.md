# Law and security checks: only your own

> You may check only what belongs to you, or what the owner has allowed in writing. This also covers «I just looked at an open database».
> **Not legal advice.** Current as of 03.12.2026. The legal minimum for launching a site (personal data, offer; for the Russian internet — РКН) is in the separate BeRKN repository.

## 1. The main rule

- **Your own** means your own repository, your own domain and your own staging (a copy of the site for checks, with disposable data). If the project is shared, you need a written «yes» from all owners for the check.
- **A written permission, even to yourself.** The file `SECURITY_TESTING_AUTHORIZATION.md` (template — [templates/authorization.md](templates/authorization.md)) records what is checked, when and how. It keeps the agent within bounds and will help if the hosting asks what this attack is.
- **Your app has third parties in it:** hosting, database provider, payment provider, AI API, mail service. Their rules apply even when you check your own thing. The target of the check is your code, not their infrastructure.
- **Do not export real users' data** even from your own database as proof. It is their personal data: it is protected by the personal data law — of your country and your users' country (GDPR in the EU, 152-ФЗ in Russia, etc.).
- The excuses «I wanted to help», «I just looked» and «the endpoint was open» are not a defense.

## 2. The law: one rule almost everywhere

Access to someone else's system without the owner's permission is a crime in almost any country: in the USA — the Computer Fraud and Abuse Act (CFAA), in the UK — the Computer Misuse Act 1990, in the EU — Directive 2013/40/EU and the laws of member states, in Russia — articles 272–274.1 УК РФ (below). It matters where you are, where the server is and where the users are: the law of each of these countries applies. Hence the simple rule of the set — you check only your own, and active checks only on your own localhost or staging, under the permission file.

### Russia and the Russian internet

If you, your server or your users are in Russia — here is what УК РФ says.

| Article | What it is about | What you risk | How it concerns you |
|---|---|---|---|
| **272 УК РФ** | Unlawful access to protected information, if it led to destruction, blocking, modification or **copying** | ч. 1 — up to 2 years; ч. 2 (large damage, gain) — up to 4; ч. 3 — up to 5; ч. 4 (grave consequences) — up to 7 years of imprisonment | «Downloaded a couple of rows from someone else's open Supabase as proof» — that is exactly the copying |
| **272.1 УК РФ** (421-ФЗ of 30.11.2024, in force since 11.12.2024) | Unlawful use, transfer, collection and storage of computer information containing personal data | ч. 1 — up to 4 years; the qualified parts — up to 10 years | You saved someone else's dump with personal data — a risk under this article |
| **273 УК РФ** | Creation, use and distribution of malware, including for bypassing protection | up to 4 years; ч. 2 — up to 5; ч. 3 — up to 7 | A scanner or exploit aimed at someone else's system without permission may fall here (an assessment, not court practice) |
| **274.1 УК РФ** | Attacks on critical information infrastructure | stricter than the others | Never touch government systems, banks, telecoms, energy |

**«White hackers» have not been legalized.** The Госдума rejected bill № 509708-8 on 08.07.2025. Reasons: state secrets and КИИ are not taken into account, amendments to УК are needed, there is a risk of leaking vulnerability data abroad. Whether it was submitted again by 02.12.2026 — [не проверено].

## 3. Hosting rules (even for your own app)

| Platform | May you check your own | Restrictions |
|---|---|---|
| **Vercel** | Only the **Pro and Enterprise** plans. **Not allowed on Hobby** | Do not target Vercel's infrastructure. Large-volume scans — Enterprise only, with a notice to the manager. You pay for the extra function and traffic costs. Rules dated 30.07.2026 |
| **Supabase** | Yes, your own project without approval: Auth, Database, Edge Functions, Storage, Realtime | No DoS (attacks that «take the service down»), request flooding or attacks on other projects. A hole in Supabase itself — report to security@supabase.com within 24 hours after the check ends |
| **AWS** | Yes, for the list of services (EC2, RDS, Lambda, CloudFront, API Gateway, etc.) | No DoS and flooding (including logins and API), no DNS zone brute force or subdomain takeover |
| **Cloudflare** | Yes, your own zones and IPs | Before a pentest they require turning on the WAF rule sets (attack filter); the rest — per their policy |
| **Netlify** | The policy is issued on request in the Trust Center | Details — [не проверено] |
| **Foreign VPS** (Hetzner, DigitalOcean, Contabo, etc.) | Depends on the provider: read the contract and the acceptable use policy (AUP): look for the words «penetration testing», «scanning» | Hetzner (Cloud contract): scanning other networks and other IP addresses is forbidden («scanning of foreign networks or foreign IP addresses»), I did not find a separate pentest policy — [не проверено]. DigitalOcean, Contabo — [не проверено]. DoS and flooding — not allowed anywhere. No rules — ask the support in writing before an active check |
| **Russian VPS / hosting** (Timeweb, Selectel, REG.RU, etc.) | Read the contract and the rules of your provider | If there are no rules — ask the support in writing before an active check |

### Where you can attack: localhost and staging

This rule repeats the skill `besecurity-attack` word for word — keep them identical.

- **localhost** (the app runs on your computer) — allowed with an authorization file. Host rules are not needed: there is no host here. Cloud services the local app talks to stay someone else's: the database — only a test project and under the provider's rules (for Supabase — no DoS and no flooding); the payment provider, AI APIs and email are not targets.
- **staging at a host** (a copy of the site on Vercel, Netlify, your own VPS, etc.) — an authorization file **and** that host's pentest rules: find them, quote them, the plan qualifies (Vercel — only Pro and Enterprise; Cloudflare — WAF rulesets first). No rules, or they forbid it — attack localhost.
- **production domain** — never.

**Autotests are not an attack on a server.** Test attacks on payments (`besecurity-payments-attack`, method А) call your code directly, with a stub instead of the payment provider and a temporary database: nothing goes out to the network, no permission file is needed. If a request went outside, the rules above apply.

**For Vercel Hobby this means:** passive checks are allowed (headers, your own JS, MDN Observatory, `check_site.py`). Active scans and the AI pentester — on localhost, on staging at a hosting where it is allowed, or after moving to Pro.

## 4. AI providers' rules

Anthropic and OpenAI have cyber filters: an active pentest through the model may be interrupted, and some scenarios need a verification program (Cyber Verification Program). Do not try to bypass the filters. Work on your own staging and keep the permission file at hand.

## 5. How to check someone else's thing legally: bug bounty

- **Platforms.** International: [HackerOne](https://www.hackerone.com/), [Bugcrowd](https://www.bugcrowd.com/), [Intigriti](https://www.intigriti.com/). Russian: [Standoff Bug Bounty](https://bugbounty.standoff365.com/), [BI.ZONE Bug Bounty](https://bi.zone/bug-bounty). The program's rules on the platform are the written permission. You check only what is in its scope (the list of allowed targets).
- **If you accidentally stumbled on a hole in someone else's app:** download nothing and do not «prove» it with a dump, show it to no one. Find `/.well-known/security.txt` or a security contact and write briefly: what, where, when. Do not demand money: that is already extortion.
- **For yourself:** put `/.well-known/security.txt` (RFC 9116) with the fields `Contact:` and `Expires:` on your site (item А8). Then you will hear about a hole before it is exploited.

## 6. Safety of the check itself

- Scanners get hacked too: Trivy in March 2026, tj-actions in March 2025. Install only official releases, and pin GitHub Actions to the full SHA (Д6).
- Read skills and plugins for Claude Code before installing them (Д9). This applies to this set as well.
- Do not give the agent live keys and delete rights. In 2025 the Replit agent deleted a live database during a «code freeze».
- Do not run the AI pentester on someone else's or unchecked code: instructions hidden in the repository can control it (Shannon warns about this directly).

## What the agent checks before any active check

This is part of the skill `besecurity-attack` ([SKILL.md](../skills/besecurity-attack/SKILL.md)):

1. Whose domain it is — do not continue until the person confirms it is theirs.
2. Whether `SECURITY_TESTING_AUTHORIZATION.md` exists and whether the target is written in it.
3. Where the target is. localhost — hosting rules are not needed. Staging at a hosting — which hosting and plan, and what its rules say about pentests (the table in section 3).
4. For staging, the rules forbid it or there are none — do not run, and suggest localhost (or a plan where it is allowed). In detail — section «Where you can attack: localhost and staging» above.
5. Other people's domains and services in the code — do not touch, only mention in the report.

## Sources

- УК РФ, ст. 272 (КонсультантПлюс): https://www.consultant.ru/document/cons_doc_LAW_10699/5c337673c261a026c476d578035ce68a0ae86da0/
- УК РФ, ст. 273: https://legalacts.ru/kodeks/UK-RF/osobennaja-chast/razdel-ix/glava-28/statja-273/
- The Госдума rejected the bill on «white» hackers (08.07.2025): https://kod.ru/gosduma-no-white-hats
- Vercel, pentest: https://vercel.com/kb/guide/penetration-testing-on-vercel
- Supabase, pentest: https://supabase.com/docs/guides/security/security-testing
- AWS, pentest: https://aws.amazon.com/security/penetration-testing/
- Cloudflare, scans and pentest: https://developers.cloudflare.com/fundamentals/reference/scans-penetration/
- Netlify Trust Center: https://www.netlify.com/trust-center/
- Hetzner, Cloud terms: https://www.hetzner.com/legal/cloud-server/
- Anthropic, Claude Security (cyber filters, verification): https://claude.com/blog/claude-security-public-beta
- Shannon, run safety: https://github.com/KeygraphHQ/shannon/blob/main/docs/safety.md
- RFC 9116 (security.txt): https://www.rfc-editor.org/rfc/rfc9116
- Replit incident (07.2025): https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident
- Trivy compromise (03.2026): https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23
