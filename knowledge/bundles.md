# Чужие связки агентов безопасности: что внутри и что брать

> Агенты безопасности на GitHub есть — внутри больших связок на десятки и сотни агентов (wshobson/agents, agency-agents, VoltAgent, Claude-BugHunter и другие). В сыром виде большинство — общие слова без шагов и проверки, а некоторые учат агента писать выдуманные цифры в отчёте. **Агенты и скиллы BeSecurity уже собраны из лучших частей этих связок** (откуда что — [THIRD_PARTY.md](../THIRD_PARTY.md)) и сверены с чек-листом. Обычно ставить ничего больше не нужно.
> Актуально на 02.12.2026. Как поставить сам BeSecurity — [README.md](../README.md).

## Перед установкой чужой связки прочитай её файлы (Д9)

Агент или скилл с доступом к терминалу может сделать на твоём компьютере всё, что можешь ты. В феврале 2026 Snyk проверил 3 984 скилла (ClawHub и skills.sh): у 13,4% критичные проблемы, у 36,8% хотя бы одна, 76 оказались вредоносными ([ToxicSkills](https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/)).

- Не ставь связку на 100+ агентов целиком. Возьми один-два нужных файла и прочитай их.
- Не запускай `curl … | bash` вслепую: скачай файл, прочитай, потом решай.
- Ищи в файле: поле `tools` (если его нет, агент получает все инструменты), команды отправки данных наружу, установку пакетов, «игнорируй предыдущие инструкции».
- Чужие скиллы можно прогнать сканером [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) (Apache-2.0): `pip install skillspector`, запуск — по README.

## Лучшее в чужих связках

Оценка — 1–5 по шести признакам: конкретные шаги, проверка результата, свежесть советов, нет выдуманных цифр, минимум прав, нет опасных команд.

| Связка → файл | Оценка | Установка | Что делать |
|---|---|---|---|
| [Cloudflare security-audit](https://github.com/cloudflare/security-audit-skill) → `skills/security-audit` | 5 | `npx skills add https://github.com/cloudflare/security-audit-skill --skill security-audit` (без `--skill` CLI спросит интерактивно) | Второй аудит после этапа 1. Долго и дорого по токенам |
| [agency-agents](https://github.com/msitarzewski/agency-agents) → `security/security-ai-generated-code-auditor.md` | 4 | скопировать один файл в `.claude/agents/` | Уже внутри нашего `security-auditor` и скилла `besecurity-audit` |
| [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) → `commands/scope.md`, `validate.md`, `skills/hunt-nextjs` | 4 | `/plugin marketplace add elementalsouls/Claude-BugHunter` | Идеи уже внутри скилла `besecurity-attack`. Целиком — только на своём staging и по файлу разрешения ([law.md](law.md)) |
| [pentest-ai-agents](https://github.com/0xSteph/pentest-ai-agents) → `agents/_scope-guard.md` | 4 | `/plugin marketplace add 0xSteph/pentest-ai-agents` | Уже внутри скилла `besecurity-attack` |
| [claude-security-skills](https://github.com/GoldenWing-360/claude-security-skills) → `vps-hardening` | 4 | скопировать папку скилла | Идеи уже внутри скилла `besecurity-server`; репозиторий маленький |

## Что не брать и почему

| Связка | Что внутри | Почему не брать в сыром виде |
|---|---|---|
| [wshobson/agents](https://github.com/wshobson/agents) | `security-auditor`, плагин `security-scanning` | Короткие общие промпты, результат не проверяют |
| [VoltAgent](https://github.com/VoltAgent/awesome-claude-code-subagents) | `security-auditor`, `security-engineer`, `penetration-tester` | В шаблонах отчёта — готовые цифры («95% reduction in critical vulnerabilities», «Compliance score: 87%… reducing risk exposure by 75%»). Агент будет их повторять |
| lst97, rshah515, 0xfurai, davepoon, ruflo, SuperClaude | `security-auditor` | Списки тем без шагов; у части аудитор с правом менять код |
| [trailofbits/skills](https://github.com/trailofbits/skills) | `insecure-defaults` и др. | Хорошие, но CC-BY-SA-4.0: пользоваться можно, переносить текст в свой набор без той же лицензии нельзя. Ставь как плагин ([tools.md](tools.md)) |
