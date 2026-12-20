# Third-party parts and their licenses

> The BeSecurity skills and agents were written from scratch in Russian for our pipeline and checklist. Ideas and individual rules were taken from open bundles — only from repositories under MIT and Apache-2.0. Text from repositories under AGPL, CC-BY-SA and without a license was not copied: they are only linked. Each agent file starts with a comment saying what was taken from where.
> Licenses were checked on 02.12.2026 against the LICENSE file in the root of each repository. The `scripts/` scripts and the checklist are our own work, under the [LICENSE](LICENSE) of this repository.

## What was taken from where (MIT)

| Source | Files | Copyright holder | Where to | What was taken |
|---|---|---|---|---|
| [msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) | `security/security-ai-generated-code-auditor.md` | (c) 2025 AgentLand Contributors | `skills/besecurity-audit`, `agents/security-auditor.md` | Public and secret keys; Supabase `user_metadata` versus `app_metadata`; «first reissue the key»; severity of prompt injection by context; no «percent of protection»; repeat by fingerprint |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | `skills/security-audit/SKILL.md` | (c) 2025-2026 Cloudflare, Inc. | `skills/besecurity-audit` | Finding = trust boundary + consequence; an attempt to disprove it; one run is not a full audit |
| [affaan-m/ECC](https://github.com/affaan-m/ECC) | `agents/security-reviewer.md` | (c) 2026 Affaan Mustafa | `skills/besecurity-audit` | Common false positives |
| [0xSteph/pentest-ai-agents](https://github.com/0xSteph/pentest-ai-agents) | `agents/_scope-guard.md` | (c) 2026 0xSteph | `skills/besecurity-attack`, `agents/security-pentester.md` | Explanation before running; quiet steps first; rate limit; evidence in files; loudness labels; hard refusals |
| [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) | `commands/scope.md`, `commands/validate.md`, `skills/hunt-idor`, `skills/hunt-nextjs`, `skills/triage-validation` | (c) 2026 Sachin Sharma | `skills/besecurity-attack` | Scope «everything not allowed is forbidden»; prove the harm; the check-order trap; Next.js checks |
| [kulchankas/paranoid](https://github.com/kulchankas/paranoid) | `README.md` | (c) 2026 kulchankas | `skills/besecurity-attack`, `skills/besecurity-recheck` | The cycle «found → proved → fixed → checked again» |
| [GoldenWing-360/claude-security-skills](https://github.com/GoldenWing-360/claude-security-skills) | `vps-hardening/SKILL.md` | (c) 2026 GoldenWing-360 | `skills/besecurity-server`, `agents/server-hardening.md` | Snapshot before changes; `sshd -t`; a second window; Docker bypasses ufw; no NOPASSWD ALL; `ss -tlnp` audit |

## Ideas from a repository under Apache-2.0

Text and scripts were not copied: the checklist items and the `check_site.py` steps were written from scratch, in our own words and in our format. For an item where the idea came from here, the sources line says `ACS: <skill name>`.

| Source | License | Copyright holder | Where to | What was taken |
|---|---|---|---|---|
| [mukul975/Anthropic-Cybersecurity-Skills](https://github.com/mukul975/Anthropic-Cybersecurity-Skills) (a community project, not affiliated with Anthropic) | [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | the repository authors (the repository has no copyright lines and no NOTICE file) | `knowledge/checklist/` (groups 01–21), `knowledge/incident.md`, `knowledge/server.md`, `scripts/check_site.py` | Check topics from 818 skills: login and sessions, API and GraphQL, payment and abuse, server and Docker, domain and mail, traps, monitoring and incident plan, AI features, mobile apps. Checked 04.12.2026 |

## Links only, no text borrowed

| Source | License | Where mentioned |
|---|---|---|
| Reel DeMh8MwM2c_ ([SOURCES.md](SOURCES.md)) | no license | `skills/besecurity-server`, `knowledge/server.md`: the idea of the order was retold, the text was not copied |
| [KeygraphHQ/shannon](https://github.com/KeygraphHQ/shannon) | AGPL-3.0 | `skills/besecurity-attack`, `knowledge/tools.md`: only the launch command |
| [usestrix/strix](https://github.com/usestrix/strix) | Apache-2.0 | same |
| [zaproxy/zaproxy](https://github.com/zaproxy/zaproxy) | Apache-2.0 | same |
| [trailofbits/skills](https://github.com/trailofbits/skills) | CC-BY-SA-4.0 | `knowledge/tools.md`, `knowledge/bundles.md`: only a link |

## MIT license text

The same for all sources from the first table, only the copyright holder line differs:

```
Copyright (c) 2025 AgentLand Contributors
Copyright (c) 2025-2026 Cloudflare, Inc.
Copyright (c) 2026 Affaan Mustafa
Copyright (c) 2026 0xSteph
Copyright (c) 2026 Sachin Sharma
Copyright (c) 2026 kulchankas
Copyright (c) 2026 GoldenWing-360
```

```
MIT License

Copyright (c) <year> <copyright holder — see the list above>

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
