# Sources

Checklist items marked with a reel code (for example `Dga1zquI8H3`) come from here. The link leads to the reel itself; the description is our retelling of the topic, not the author's words, and there are no transcripts here. The authors' numbers and promises were rechecked on 02.12.2026: what was not confirmed is fixed or marked [не проверено]. Which items come from which reel: [coverage.md](knowledge/checklist/coverage.md).

## Reels

| Code | About | Author | Reel |
|---|---|---|---|
| `Dbbe7ZGx78w` | Nine questions: is your vibe-coded app safe | Елисей Вайб-Кодит | [open](https://www.instagram.com/p/Dbbe7ZGx78w/) |
| `DcOvfg-qmzj` | 20 typical holes of a vibe-coded site and the prompt «проверь, ничего не меняя» | Jamal Bagaev (@jamalozh) | [open](https://www.instagram.com/reels/DcOvfg-qmzj/) |
| `DeMh8MwM2c_` | Bots brute-force SSH: Fail2Ban, CrowdSec, Endlessh and a prompt that installs them without locking you out | codil.ya | [open](https://www.instagram.com/p/DeMh8MwM2c_/) |
| `DeuKBlMImL7` | /.env, /.git and a database archive in the site root are served to anyone | advanceservice2 | [open](https://www.instagram.com/p/DeuKBlMImL7/) |
| `Df4CPo4sQCc` | 27 protection items for a vibe-coded app (a repeat, plus 4 new) | Дмитрий Ледовских (mcdenil) | [open](https://www.instagram.com/reels/Df4CPo4sQCc/) |
| `DfCSD2ODGu9` | Cloudflare security audit skill (MIT): recon → hunt → verification | Стенд / лаборатория нейросетей | [open](https://www.instagram.com/p/DfCSD2ODGu9/) |
| `DfMtHt2IwmC` | Plugins for Claude Code, among them the AI pentester Strix | Артем Максименко | [open](https://www.instagram.com/p/DfMtHt2IwmC/) |
| `DfWhApnRzYh` | 27 security checks of a vibe-coded app in one prompt | Artem Bushkin | [open](https://www.instagram.com/p/DfWhApnRzYh/) |
| `Df_4ZSjhgI8` | Claude-BugHunter: bug bounty skills for Claude Code and the link to Burp Suite | movtobase | [open](https://www.instagram.com/p/Df_4ZSjhgI8/) |
| `DfkVuuEzHFV` | Bots look for /.env and /.git: close dot-files in nginx | Артём Чиканов (@zkshark0x_) | [open](https://www.instagram.com/reel/DfkVuuEzHFV/) |
| `DgCDVyAKtuc` | Shannon: an open-source AI pentester, only confirmed holes in the report | neuro_pocket | [open](https://www.instagram.com/p/DgCDVyAKtuc/) |
| `DgFlIFHiJab` | A key on GitHub, personal data in ChatGPT, no notification to РКН | sakharov_tech | [open](https://www.instagram.com/p/DgFlIFHiJab/) |
| `Dga1zquI8H3` | 12 attacks on a vibe-coded app: /admin, someone else's ID, keys in code, price −1, prompt injection | artmaksai | [open](https://www.instagram.com/reels/Dga1zquI8H3/) |
| `Dge1Ojds9qQ` | Cybersecurity study projects: honeypot, Wireshark, your own 2FA code generator; a code from an app is more reliable than SMS | max_cpa1 | [open](https://www.instagram.com/p/Dge1Ojds9qQ/) |
| `DZmTu7Kgr0W` | A repository of 818 cybersecurity skills for AI agents (mukul975/Anthropic-Cybersecurity-Skills); the ideas were taken in our own words, see [THIRD_PARTY.md](THIRD_PARTY.md) | artemiy.miller | [open](https://www.instagram.com/reel/DZmTu7Kgr0W/) |

## Repositories

Skills and agents: [THIRD_PARTY.md](THIRD_PARTY.md). Tools with stars, licenses and versions: [tools.md](knowledge/tools.md). Agent bundles: [bundles.md](knowledge/bundles.md).

## Documentation and advisories

The links are in the checklist items themselves and at the end of [law.md](knowledge/law.md) and [server.md](knowledge/server.md). The main ones:

- Supabase: [Database Advisors](https://supabase.com/docs/guides/database/database-advisors), [splinter lints](https://github.com/supabase/splinter/tree/main/lints), [CLI db advisors](https://supabase.com/docs/reference/cli/supabase-db-advisors), [sessions](https://supabase.com/docs/guides/auth/sessions), [password protection](https://supabase.com/docs/guides/auth/password-security), [tables are no longer exposed in the API automatically](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically), [pentest](https://supabase.com/docs/guides/security/security-testing).
- Next.js and React: [Next.js advisories](https://github.com/vercel/next.js/security/advisories), [GitHub Advisory Database](https://github.com/advisories).
- GitHub: [secret scanning](https://docs.github.com/en/code-security/concepts/secret-security/about-secret-scanning), [what is included in the plans](https://docs.github.com/en/get-started/learning-about-github/about-github-advanced-security).
- Telegram: [Mini App data validation](https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app), [Bot API: getChatMember, setWebhook](https://core.telegram.org/bots/api), [webhooks](https://core.telegram.org/bots/webhooks), [limits](https://core.telegram.org/bots/faq#my-bot-is-hitting-limits-how-do-i-avoid-this), [terms for developers](https://telegram.org/tos/bot-developers), bug reports about the Telegram Web frame: [37071](https://bugs.telegram.org/c/37071), [62244](https://bugs.telegram.org/c/62244).
- Payments: links to the documentation of ЮKassa, CloudPayments, Robokassa, Stripe, Paddle, Lemon Squeezy, Telegram Stars, NOWPayments and TON are in the sections of [payments.md](knowledge/payments.md); OWASP — [third-party payment gateway integration](https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html) and [payment verification](https://wstg.owasp.org/latest/14-Business_Logic/10-Payment_Functionality); repeating a request to your own API — [IETF Idempotency-Key draft](https://datatracker.ietf.org/doc/html/draft-ietf-httpapi-idempotency-key-header).
- Our own measurements of 15.12.2026 (Л3, В4, Ф4): byte-by-byte download with `timeout=1`, `64:ff9b::/96` addresses in Python `ipaddress`, 300 MB of zeros in brotli; [Requests: timeouts](https://requests.readthedocs.io/en/latest/user/quickstart/#timeouts), [brotli 1.2.0](https://github.com/google/brotli/releases/tag/v1.2.0).
- Hosting providers on pentesting: [Vercel](https://vercel.com/kb/guide/penetration-testing-on-vercel), [AWS](https://aws.amazon.com/security/penetration-testing/), [Cloudflare](https://developers.cloudflare.com/fundamentals/reference/scans-penetration/).
- Research: [Snyk ToxicSkills (02.2026)](https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/), [Escape benchmark of AI pentesters (04.2026)](https://escape.tech/blog/benchmarking-agentic-ai-pentesting-tools/), [Trivy compromise (03.2026)](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23).
