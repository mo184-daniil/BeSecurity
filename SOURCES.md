# Источники

Пункты чек-листа, помеченные кодом рилса (например `Dga1zquI8H3`), взяты отсюда. Ссылка ведёт на сам рилс; описание — наш пересказ темы, не слова автора, расшифровок здесь нет. Цифры и обещания авторов перепроверены на 02.12.2026: что не подтвердилось, исправлено или помечено [не проверено]. Какие пункты из какого рилса — [coverage.md](knowledge/checklist/coverage.md).

## Рилсы

| Код | О чём | Автор | Рилс |
|---|---|---|---|
| `Dbbe7ZGx78w` | Девять вопросов: безопасно ли твоё вайбкод-приложение | Елисей Вайб-Кодит | [открыть](https://www.instagram.com/p/Dbbe7ZGx78w/) |
| `DcOvfg-qmzj` | 20 типовых дыр вайбкод-сайта и промпт «проверь, ничего не меняя» | Jamal Bagaev (@jamalozh) | [открыть](https://www.instagram.com/reels/DcOvfg-qmzj/) |
| `DeMh8MwM2c_` | SSH ломают боты: Fail2Ban, CrowdSec, Endlessh и промпт, который ставит их, не закрыв тебе доступ | codil.ya | [открыть](https://www.instagram.com/p/DeMh8MwM2c_/) |
| `DeuKBlMImL7` | /.env, /.git и архив с базой в корне сайта отдаются любому | advanceservice2 | [открыть](https://www.instagram.com/p/DeuKBlMImL7/) |
| `Df4CPo4sQCc` | 27 пунктов защиты вайбкод-приложения (повтор, плюс 4 новых) | Дмитрий Ледовских (mcdenil) | [открыть](https://www.instagram.com/reels/Df4CPo4sQCc/) |
| `DfCSD2ODGu9` | Навык аудита безопасности Cloudflare (MIT): разведка → охота → проверка | Стенд / лаборатория нейросетей | [открыть](https://www.instagram.com/p/DfCSD2ODGu9/) |
| `DfMtHt2IwmC` | Плагины для Claude Code, среди них ИИ-пентестер Strix | Артем Максименко | [открыть](https://www.instagram.com/p/DfMtHt2IwmC/) |
| `DfWhApnRzYh` | 27 проверок безопасности вайбкод-приложения одним промптом | Artem Bushkin | [открыть](https://www.instagram.com/p/DfWhApnRzYh/) |
| `Df_4ZSjhgI8` | Claude-BugHunter: скиллы bug bounty для Claude Code и связка с Burp Suite | movtobase | [открыть](https://www.instagram.com/p/Df_4ZSjhgI8/) |
| `DfkVuuEzHFV` | Боты ищут /.env и /.git: закрой точка-файлы в nginx | Артём Чиканов (@zkshark0x_) | [открыть](https://www.instagram.com/reel/DfkVuuEzHFV/) |
| `DgCDVyAKtuc` | Shannon: открытый ИИ-пентестер, в отчёте только подтверждённые дыры | neuro_pocket | [открыть](https://www.instagram.com/p/DgCDVyAKtuc/) |
| `DgFlIFHiJab` | Ключ в GitHub, персональные данные в ChatGPT, нет уведомления РКН | sakharov_tech | [открыть](https://www.instagram.com/p/DgFlIFHiJab/) |
| `Dga1zquI8H3` | 12 атак на вайбкод-приложение: /admin, чужой ID, ключи в коде, цена −1, промпт-инъекция | artmaksai | [открыть](https://www.instagram.com/reels/Dga1zquI8H3/) |
| `Dge1Ojds9qQ` | Учебные проекты по кибербезопасности: ханипот, Wireshark, свой генератор кодов 2FA; код из приложения надёжнее SMS | max_cpa1 | [открыть](https://www.instagram.com/p/Dge1Ojds9qQ/) |
| `DZmTu7Kgr0W` | Репозиторий на 818 навыков по кибербезопасности для ИИ-агентов (mukul975/Anthropic-Cybersecurity-Skills); идеи забраны своими словами, см. [THIRD_PARTY.md](THIRD_PARTY.md) | artemiy.miller | [открыть](https://www.instagram.com/reel/DZmTu7Kgr0W/) |

## Репозитории

Скиллы и агенты: [THIRD_PARTY.md](THIRD_PARTY.md). Инструменты со звёздами, лицензиями и версиями: [tools.md](knowledge/tools.md). Связки агентов: [bundles.md](knowledge/bundles.md).

## Документация и бюллетени

Ссылки — в самих пунктах чек-листа и в конце [law.md](knowledge/law.md), [server.md](knowledge/server.md). Главные:

- Supabase: [Database Advisors](https://supabase.com/docs/guides/database/database-advisors), [линты splinter](https://github.com/supabase/splinter/tree/main/lints), [CLI db advisors](https://supabase.com/docs/reference/cli/supabase-db-advisors), [сессии](https://supabase.com/docs/guides/auth/sessions), [защита паролей](https://supabase.com/docs/guides/auth/password-security), [таблицы не открываются в API автоматически](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically), [пентест](https://supabase.com/docs/guides/security/security-testing).
- Next.js и React: [бюллетени Next.js](https://github.com/vercel/next.js/security/advisories), [GitHub Advisory Database](https://github.com/advisories).
- GitHub: [secret scanning](https://docs.github.com/en/code-security/concepts/secret-security/about-secret-scanning), [что входит в планы](https://docs.github.com/en/get-started/learning-about-github/about-github-advanced-security).
- Telegram: [проверка данных Mini App](https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app), [Bot API: getChatMember, setWebhook](https://core.telegram.org/bots/api), [вебхуки](https://core.telegram.org/bots/webhooks), [лимиты](https://core.telegram.org/bots/faq#my-bot-is-hitting-limits-how-do-i-avoid-this), [условия для разработчиков](https://telegram.org/tos/bot-developers), багрепорты о фрейме Telegram Web: [37071](https://bugs.telegram.org/c/37071), [62244](https://bugs.telegram.org/c/62244).
- Оплата: ссылки на документацию ЮKassa, CloudPayments, Robokassa, Stripe, Paddle, Lemon Squeezy, Telegram Stars, NOWPayments и TON — в разделах [payments.md](knowledge/payments.md); OWASP — [подключение платёжного шлюза](https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html) и [проверка оплаты](https://wstg.owasp.org/latest/14-Business_Logic/10-Payment_Functionality); повтор запроса к своему API — [черновик IETF Idempotency-Key](https://datatracker.ietf.org/doc/html/draft-ietf-httpapi-idempotency-key-header).
- Свои замеры 15.12.2026 (Л3, В4, Ф4): скачивание по байту при `timeout=1`, адреса `64:ff9b::/96` в Python `ipaddress`, 300 МБ нулей в brotli; [Requests: таймауты](https://requests.readthedocs.io/en/latest/user/quickstart/#timeouts), [brotli 1.2.0](https://github.com/google/brotli/releases/tag/v1.2.0).
- Хостинги о пентесте: [Vercel](https://vercel.com/kb/guide/penetration-testing-on-vercel), [AWS](https://aws.amazon.com/security/penetration-testing/), [Cloudflare](https://developers.cloudflare.com/fundamentals/reference/scans-penetration/).
- Исследования: [Snyk ToxicSkills (02.2026)](https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/), [бенчмарк ИИ-пентестеров Escape (04.2026)](https://escape.tech/blog/benchmarking-agentic-ai-pentesting-tools/), [взлом Trivy (03.2026)](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23).
