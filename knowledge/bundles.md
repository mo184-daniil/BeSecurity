# Other people's security agent bundles: what is inside and what to take

> Security agents exist on GitHub — inside big bundles of tens and hundreds of agents (wshobson/agents, agency-agents, VoltAgent, Claude-BugHunter and others). In raw form most of them are general words without steps and without checking, and some teach the agent to write made-up numbers in the report. **BeSecurity's agents and skills are already assembled from the best parts of these bundles** (where each came from — [THIRD_PARTY.md](../THIRD_PARTY.md)) and checked against the checklist. Usually nothing more needs to be installed.
> Current as of 02.12.2026. How to install BeSecurity itself — [README.md](../README.md).

## Before installing someone else's bundle, read its files (Д9)

An agent or a skill with terminal access can do on your computer everything you can. In February 2026 Snyk checked 3 984 skills (ClawHub and skills.sh): 13,4% have critical problems, 36,8% at least one, 76 turned out to be malicious ([ToxicSkills](https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/)).

- Do not install a bundle of 100+ agents whole. Take one or two files you need and read them.
- Do not run `curl … | bash` blindly: download the file, read it, then decide.
- Look in the file for: the `tools` field (if it is missing, the agent gets all tools), commands that send data outside, package installation, "ignore previous instructions".
- Other people's skills can be run through the scanner [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) (Apache-2.0): `pip install skillspector`, run — per its README.

## The best of other people's bundles

The score is 1–5 on six signs: concrete steps, checking of the result, fresh advice, no made-up numbers, minimum rights, no dangerous commands.

| Bundle → file | Score | Install | What to do |
|---|---|---|---|
| [Cloudflare security-audit](https://github.com/cloudflare/security-audit-skill) → `skills/security-audit` | 5 | `npx skills add https://github.com/cloudflare/security-audit-skill --skill security-audit` (without `--skill` the CLI asks interactively) | A second audit after stage 1. Long and expensive in tokens |
| [agency-agents](https://github.com/msitarzewski/agency-agents) → `security/security-ai-generated-code-auditor.md` | 4 | copy one file into `.claude/agents/` | Already inside our `security-auditor` and the skill `besecurity-audit` |
| [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) → `commands/scope.md`, `validate.md`, `skills/hunt-nextjs` | 4 | `/plugin marketplace add elementalsouls/Claude-BugHunter` | The ideas are already inside the skill `besecurity-attack`. Whole — only on your own staging and under the permission file ([law.md](law.md)) |
| [pentest-ai-agents](https://github.com/0xSteph/pentest-ai-agents) → `agents/_scope-guard.md` | 4 | `/plugin marketplace add 0xSteph/pentest-ai-agents` | Already inside the skill `besecurity-attack` |
| [claude-security-skills](https://github.com/GoldenWing-360/claude-security-skills) → `vps-hardening` | 4 | copy the skill folder | The ideas are already inside the skill `besecurity-server`; the repository is small |

## What not to take and why

| Bundle | What is inside | Why not to take it raw |
|---|---|---|
| [wshobson/agents](https://github.com/wshobson/agents) | `security-auditor`, plugin `security-scanning` | Short general prompts, the result is not checked |
| [VoltAgent](https://github.com/VoltAgent/awesome-claude-code-subagents) | `security-auditor`, `security-engineer`, `penetration-tester` | The report templates have ready numbers («95% reduction in critical vulnerabilities», «Compliance score: 87%… reducing risk exposure by 75%»). The agent will repeat them |
| lst97, rshah515, 0xfurai, davepoon, ruflo, SuperClaude | `security-auditor` | Lists of topics without steps; in some the auditor has the right to change code |
| [trailofbits/skills](https://github.com/trailofbits/skills) | `insecure-defaults` and others | Good, but CC-BY-SA-4.0: you may use it, but you may not move the text into your own set without the same license. Install as a plugin ([tools.md](tools.md)) |
