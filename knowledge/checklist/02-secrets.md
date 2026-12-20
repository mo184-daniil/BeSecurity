# 2. Keys and secrets (К1–К16)

> Always needed. The main rule of the group: **found a key — first reissue it at the provider**, then deal with the code and git history. Current as of 04.12.2026. Contents: [INDEX.md](INDEX.md).

### К1 · No keys in repository files · критично
- **Must be:** not a single secret key in project files that will get into git or already have. If there is no git yet — the script walks the files itself (without `node_modules`, `.git`, `.besecurity`, `.berkn`, `.beseo`) and prints «истории git нет — проверены только файлы».
- **How to check:** `node <набор>/scripts/check_secrets.mjs` → «✓ [К1] ключей в файлах репозитория нет». The script knows about 30 patterns by key prefix: AI providers (OpenAI and compatible `sk-…`, Anthropic, Groq, Perplexity, Hugging Face), AWS, GitHub, GitLab, Stripe, Supabase (`sb_secret_` and the old service_role), Google OAuth (`GOCSPX-`), npm, PyPI, DigitalOcean, Notion, Linear, Telegram bot token, ЮKassa and CloudPayments by variable name, and others. Plus a generic pattern: a long random value in a `*SECRET*`, `*TOKEN*`, `*API_KEY*` variable — «секрет по имени переменной»; the agent opens it and decides itself. An example in the line does not hide a key: only the placeholder value itself is skipped (`EXAMPLE`, `xxxx`, `<…>`, `your_…`).
- **How to fix:** move the value to an environment variable, read `process.env.X` / `os.environ["X"]` in the code. If the key was already in git — it is a leak, go on to К3.
- **Source:** 27·2, 20·1, Р.

### К2 · No keys and no `.env` in git history · критично
- **Must be:** no keys and no `.env` files in any commit, including branches on GitHub.
- **How to check:** `node <набор>/scripts/check_secrets.mjs --history`. Deeper — `betterleaks git .` or `gitleaks git .` (installation — [tools.md](../tools.md)).
- **How to fix:** first К3. Cleaning history (`git filter-repo`) rewrites all commits — only after a separate «да» from the person and after the key is reissued.
- **Source:** 27·24, 20·1, DgFlIFHiJab, Р.

### К3 · The leaked key is reissued, then history is cleaned · критично
- **Must be:** the old key is disabled at the provider; deleting the file is not enough — the key stays in history and copies.
- **How to check:** in the provider's account the old key is disabled, the replacement date is recorded.
- **How to fix:** the person does this: provider account → issue a new one → update the variable on the hosting → disable the old one. The agent does not touch keys or accounts.
- **Source:** 27·25, Р.

### К4 · No secret keys in the browser · критично
- **Must be:** the frontend has only keys meant to be public: Supabase anon and `sb_publishable_…`, Firebase `apiKey`, Stripe `pk_`, the analytics counter ID.
- **How to check:** the `check_site.py` script looks for secret keys in the home page code and five of the site's own scripts. Other pages — the agent from the code (below) or the person: site → DevTools (F12) → Sources → Ctrl+Shift+F, search for prefixes **in full**: `sk-proj-`, `sk-ant-`, `sk_live_`, `service_role`, `sb_secret_`, bot token (`:AA`). Short `sk-` and `secret` give dozens of false matches in minified JS. The agent checks `NEXT_PUBLIC_*`, `VITE_*`, `EXPO_PUBLIC_*` and tells public keys from secret ones (webhook secrets, AI keys, ЮKassa, CloudPayments, Robokassa, `DATABASE_URL` with a password).
- **How to fix:** remove the secret from client code and from public variables; call the provider through your own server route. If the key has already been in the browser — reissue it (К3).
- **Source:** 12·3, 20·2, DgFlIFHiJab, Р.

### К5 · Keys in environment variables, `.env*` in `.gitignore` · высоко
- **Must be:** the repository has only `.env.example` without values. No other files with passwords and keys in git either: `*.tfstate` and `*.tfvars` (Terraform keeps passwords in them in plain text), `.git-credentials`, `.pgpass`, `.netrc`, `.htpasswd`, `.pypirc`, `.npmrc` with `_authToken`, `*.kdbx`, private keys (`id_rsa`, `id_ed25519`, `id_ecdsa`, `*.pem`, `*.ppk`, `*.p12`, `*.jks`), WireGuard configs with `PrivateKey`, `rclone.conf`, `.s3cfg`.
- **How to check:** `git check-ignore .env` prints `.env` — that means the file is ignored (the command is the same in bash and PowerShell). The other files are caught by name by the `check_secrets.mjs` script (the line «такой файл в репозиторий не кладут»; `.npmrc` with `_authToken` — by content); by hand:
  - bash: `git ls-files | grep -Ei '\.tfstate|\.tfvars|git-credentials|pgpass|netrc|htpasswd|pypirc|\.kdbx$|id_(rsa|ed25519|ecdsa|dsa)$|\.ppk$|\.jks$|rclone\.conf|\.s3cfg'` → empty
  - PowerShell: `git ls-files | Select-String -Pattern '\.tfstate|\.tfvars|git-credentials|pgpass|netrc|htpasswd|pypirc|\.kdbx$|id_(rsa|ed25519|ecdsa|dsa)$|\.ppk$|\.jks$|rclone\.conf|\.s3cfg'` → empty
- **How to fix:** add the lines `.env*` and `!.env.example` to `.gitignore`, and also the file names from the list above. If the file is already in git — `git rm --cached <файл>` and К3.
- **Source:** 27·11, Р; ACS: auditing-terraform-infrastructure-for-security.

### К6 · A key guard runs before every commit · средне
- **Must be:** a commit with a key does not go through.
- **How to check:** where the hooks are — `git config core.hooksPath` (empty — `.git/hooks`); also `.husky/`, `.pre-commit-config.yaml`, `lefthook.yml`. ✓ if **any** secret scanner runs before the commit: `check_secrets.mjs --staged`, Gitleaks, Betterleaks, TruffleHog, detect-secrets or the project's own script (for example `tools/net-klyuchey.mjs` — open it and make sure it looks at exactly what goes into the commit). Our script itself is not required.
- **How to fix:** copy `<набор>/scripts/check_secrets.mjs` to `.githooks/check_secrets.mjs` and **append** a line to the hook. If the hook already exists — do not overwrite it: the commands below create the file only if it does not exist, and add the line at the end. If the hook ends with `exec …` or `exit 0` — move the line above it: nothing runs after them. If `core.hooksPath` already points to another folder (`.husky`) — write into it and do not change `git config`.
  - bash: `mkdir -p .githooks && { [ -f .githooks/pre-commit ] || printf '#!/bin/sh\n' > .githooks/pre-commit; } && { grep -q check_secrets .githooks/pre-commit || printf '\nnode .githooks/check_secrets.mjs --staged || exit 1\n' >> .githooks/pre-commit; } && chmod +x .githooks/pre-commit && git config core.hooksPath .githooks`
  - PowerShell: ``New-Item -ItemType Directory -Force .githooks | Out-Null; $h = Join-Path $PWD '.githooks/pre-commit'; if (-not (Test-Path $h)) { [IO.File]::WriteAllText($h, "#!/bin/sh`n") }; if (-not (Select-String -Quiet check_secrets $h)) { [IO.File]::AppendAllText($h, "`nnode .githooks/check_secrets.mjs --staged || exit 1`n") }; git config core.hooksPath .githooks``
  - A hook on the computer can be bypassed (`git commit --no-verify`, another computer). If there are GitHub Actions, it is worth running the same script as a workflow step on `push` and `pull_request` too: `node .githooks/check_secrets.mjs` — a key in a commit will fail the check.
- **Source:** Р; ACS: implementing-secrets-scanning-in-ci-cd.

### К7 · GitHub does not let a push with a key through · средне
- **Must be:** Secret scanning and Push protection are on where they are available.
- **How to check:** the agent, if `gh` is already installed and logged in — `gh api repos/<владелец>/<репо> --jq .security_and_analysis` (fields `secret_scanning` and `secret_scanning_push_protection`; no field — the feature is not available); otherwise the person: GitHub → Settings → Code security. What is available as of 02.12.2026: public repositories — free; **private repositories of a personal account (Free and Pro) — not available at all, cannot be bought**; organization repositories — paid GitHub Secret Protection on Team or Enterprise Cloud.
- **How to fix:** turn it on if available. For a private personal repository, protection comes from the hook (К6) and history scanners (К2).
- **Source:** Р.

### К8 · On the hosting, secrets are marked as secret · средне
- **Must be:** key values cannot be read in the dashboard after saving. The Preview environment has its own test values: production payment, AI and database keys do not get into preview builds (А7).
- **How to check:** Vercel → Settings → Environment Variables — keys are marked Sensitive; `vercel env ls` — which values are set for Preview. On other hosting — a similar setting.
- **How to fix:** recreate the variable marked Sensitive; set up separate test keys for Preview.
- **Source:** Р.

### К9 · A spending cap on every paid API · критично
- **Must be:** AI, email, SMS, cloud have a spending limit and a budget alert. The most important item before you bring traffic: a leaked key or a bot without a limit will eat the money overnight.
- **How to check:** each provider's account → Billing / Limits. Test the alert with a low test threshold.
- **How to fix:** the person sets a limit and an alert in each account.
- **Source:** 9·8, DgFlIFHiJab, Р.

### К10 · No passwords, tokens, keys or card numbers in logs · высоко
- **Must be:** the app does not log request bodies with passwords, `Authorization` headers, tokens, `initData`.
- **How to check:** the agent looks for logging of `req.body`, headers, tokens. On the server (Linux) search for **values**, not the word «password» — it shows up in harmless lines: `journalctl -u <служба> --since today | grep -Ec "Bearer |eyJ|sk-|:AA"` → 0.
- **How to fix:** remove logging of bodies and headers or mask the fields (`password`, `token`, `authorization`, `initData`) before writing.
- **Source:** 9·7, Р.

### К11 · Tokens and keys are not passed in the URL · средне
- **Must be:** no `?token=`, `?key=`, `?secret=` in links and requests: URLs settle in proxy logs and browser history.
- **How to check:** the agent looks for such parameters in code and links, including the bot token in the webhook URL (ТГ5).
- **How to tell apart** (not ✗):
  - `https://api.telegram.org/bot<токен>/<метод>` — this is how the Bot API works: ✓ if the call is made only from the server and the URL is not written to logs (ТГ10). But the file link `https://api.telegram.org/file/bot<токен>/<путь>` must not be given to the browser, HTML or API responses: it contains the bot token. The server downloads the file and serves it itself (ТГ4);
  - the notification sender cannot set its own headers (for example, AWS SNS posts to the webhook URL as is): a secret in the webhook URL — ✓ with a note if it is long and random, is not written to logs and, where possible, the signature of the message itself is verified (for SNS — per the docs «Verifying the signatures of Amazon SNS messages»).
- **How to fix:** pass it in a header (`Authorization`) or in the POST body.
- **Source:** Р.

### К12 · Dangerous keys are replaced on schedule · низко
- **Must be:** once a quarter the most dangerous keys are replaced — database, payments, AI — even without a leak. This is a separate scheduled task, not to be confused with the response to a leak (К3).
- **How to check:** the date of the last replacement of each dangerous key is recorded.
- **How to fix:** the person: a calendar reminder once a quarter, replacement following the К3 steps.
- **Source:** Р.

### К13 · Cloud account: root has no keys, the app has minimum rights · высоко · if there is an AWS, Google Cloud, Yandex Cloud etc. account
- **Must be:** the main account (root) has no access keys and has MFA on. Each app has its own account with rights only to its own resources, without `*`. Keys older than 90 days and unused ones are deleted. IMDSv2 is on on AWS servers, and the servers' user-data (the first-boot script, every cloud has it) has no passwords or keys: the metadata address `169.254.169.254` is the first thing an attacker requests through SSRF.
- **How to check:** the person, if `aws` is already installed: `aws iam get-account-summary` (`AccountAccessKeysPresent` = 0, `AccountMFAEnabled` = 1); `aws iam generate-credential-report`, then `aws iam get-credential-report --query Content --output text | base64 -d` — age and last use of the keys; `aws ec2 describe-instances --query "Reservations[].Instances[].MetadataOptions.HttpTokens"` → `required`. Full audit — Prowler or ScoutSuite, if already installed.
- **How to fix:** new key → replace in the app → check → delete the old one (К3); a key where it is unclear who uses it — first disable it, do not delete it. IMDSv2: `aws ec2 modify-instance-metadata-options --instance-id <id> --http-tokens required --http-endpoint enabled` — before that, make sure programs on the server do not use the old IMDSv1 (metric `MetadataNoToken`). Remove secrets from user-data and reissue them.
- **Source:** ACS: securing-aws-iam-permissions, auditing-cloud-with-cis-benchmarks, detecting-compromised-cloud-credentials, exploiting-server-side-request-forgery; https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-IMDS-existing-instances.html

### К14 · Service tokens are scoped down, have an expiry and are listed with their reissue address · высоко
- **Must be:** the person has a table (not in git): key or token → where it lives (hosting, CI, server, own computer) → reissue page → what breaks on replacement. Each one has minimum rights and an expiry: a Cloudflare API Token for one zone instead of the Global API Key; a GitHub fine-grained PAT for the needed repositories with an expiry; deploy keys — read only; hosting and DNS tokens — read only, where that is enough. Keys that cannot be revoked one at a time are marked separately: in Supabase the old `service_role` and `anon` are disabled only together, while the new `sb_secret_` are deleted one at a time — it is worth switching to them in advance.
- **How to check:** the table exists, К12 relies on it. The agent collects names from `process.env.`, `os.environ`, `.env.example` and `.github/workflows`, the person adds the accounts. If `gh` is installed and logged in — `gh api repos/<владелец>/<репо>/keys`: deploy keys have `"read_only": true`. GitHub → Settings → Applications — no unfamiliar OAuth and GitHub apps with access to repositories.
- **How to fix:** issue a new narrow token → replace → check → revoke the old one. Revoke unneeded apps and tokens.
- **Source:** ACS: performing-service-account-audit, performing-service-account-credential-rotation, conducting-cloud-incident-response, implementing-api-key-security-controls; https://supabase.com/docs/guides/security/rotate-leaked-api-keys

### К15 · Tokens, codes and keys come from a cryptographically secure generator · высоко
- **Must be:** session tokens, password reset links, confirmation codes, invites and API keys for your users are created with a cryptographically secure generator. `Math.random()` and Python's `random` module are predictable: from a few values you can guess the next ones.
- **How to check:** the agent looks for `Math.random(` and `random.` (Python) next to the words `token`, `code`, `otp`, `invite`, `reset`, `key`, `secret`, `password`, `referral`; `uuid1()`; time (`Date.now()`, `time.time()`) inside a token.
- **How to fix:** Node — `crypto.randomBytes(32).toString('base64url')`, `crypto.randomUUID()`, `crypto.randomInt(0, 1000000)`; browser — `crypto.getRandomValues`; Python — `secrets.token_urlsafe(32)`, `secrets.randbelow(10**6)`, `uuid.uuid4()`.
- **Source:** ACS: performing-cryptographic-audit-of-application, implementing-api-key-security-controls; https://nodejs.org/api/crypto.html, https://docs.python.org/3/library/secrets.html

### К16 · Other people's keys and tokens in the database are encrypted · высоко · if the product stores other people's keys
- **Must be:** AI service keys that users enter, Google and GitHub refresh tokens after OAuth login, TOTP secrets and bank details are stored encrypted, and the encryption key is not in the same database (environment variable or KMS). Then a leaked dump does not give away other people's accounts.
- **How to check:** the agent — columns like `openai_key`, `refresh_token`, `totp_secret` in plain text; home-made «encryption» (base64, XOR, `btoa`); the deprecated `crypto.createCipher(`, `ecb` mode, a constant IV or nonce in the code; a signature via `md5` or `sha1` of the secret and the data.
- **How to fix:** Python — `cryptography.fernet.Fernet` (simplest) or `AESGCM`; Node — `aes-256-gcm` via `createCipheriv` with a random 12-byte nonce for each record (store it next to the ciphertext) and `getAuthTag()`; Supabase — Vault (`vault.create_secret`, reading from `vault.decrypted_secrets` only on the server). Signature — HMAC-SHA256. Key from a password — argon2id or PBKDF2-SHA256 with at least 600 000 iterations.
- **Source:** ACS: performing-cryptographic-audit-of-application, implementing-aes-encryption-for-data-at-rest, implementing-envelope-encryption-with-aws-kms; https://cryptography.io/en/latest/fernet/, https://supabase.com/docs/guides/database/vault
