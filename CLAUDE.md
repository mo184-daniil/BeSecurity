@AGENTS.md

## Только для Claude Code

- **Агенты** (`agents/`): `security-auditor` — этапы 1 и 5; `security-pentester` — этап 2; `security-fixer` — этап 4; `server-hardening` — VPS. Они тонкие: роль, права, модель и ссылка на SKILL.md этапа. Знания лежат в `knowledge/`, процедуры — в `skills/`.
- **Модели:** у всех агентов `model: inherit`. Этап 5 — механическая сверка по отпечаткам: главный скилл вызывает `security-auditor` с моделью `sonnet`.
- **Разговорные агенты** удобнее запускать отдельной сессией: `claude --agent security-pentester`, `claude --agent server-hardening` (у них есть `initialPrompt`).
- **Плагин:** корень репозитория — корень плагина (`.claude-plugin/plugin.json`, `marketplace.json` с `"source": "./"`). Скиллы и агенты плагина получают префикс: главный скилл — `/besecurity:besecurity`, агент — `besecurity:security-auditor`. В текстах скиллов и агентов `${CLAUDE_PLUGIN_ROOT}` подставляется путём плагина; в командах терминала этой переменной нет — бери путь из текста.
- **Ручная установка** (`.claude/` или `~/.claude/`): скилл вызывается как `/besecurity`, агенты — без префикса.
- Этот файл нужен, когда Claude Code открыт в папке самого репозитория. Как контекст плагина он не загружается (проверка `claude plugin validate` об этом предупреждает) — всё нужное для работы лежит в скиллах.
