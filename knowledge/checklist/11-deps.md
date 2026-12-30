# 11. Dependencies and build (Д1–Д18)

> Always needed. Д11–Д16 — only if you have GitHub Actions. Current as of 04.12.2026. Table of contents — [INDEX.md](INDEX.md). Tools and install commands — [tools.md](../tools.md).

### Д1 · No known critical and high; Dependabot enabled · высоко
- **Must be:** the dependencies have no known vulnerabilities of critical and high level; Dependabot alerts are enabled (former Д7) — they are free on all GitHub plans.
- **How to check:** `npm audit --omit=dev`; if OSV-Scanner is already installed — `osv-scanner scan source -r .`; for Python — `pip-audit -r requirements.txt` (if installed). Dependabot alerts: the agent, if `gh` is already installed and logged in, — `gh api repos/<владелец>/<репо>/vulnerability-alerts` (response 204 — enabled, 404 — disabled or no admin rights); otherwise the person: GitHub → Settings → Code security → Dependabot alerts.
- **How to fix:** update just that package to the fixed version; do not run `npm audit fix --force` blindly — it silently bumps major versions and breaks the build. A major update — only with the person's consent. Order: first the vulnerabilities from the CISA KEV catalog (they are already used in attacks; the list — `https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json`), then the other critical and high.
- **Own server behind a proxy** (nginx, Cloudflare, load balancer; on Vercel and Netlify — n/a): request smuggling («контрабанда запросов») is prevented by the app server versions — gunicorn ≥ 22.0 (CVE-2024-1135, CVE-2024-6827), h11 ≥ 0.16.0 (CVE-2025-43859, uvicorn runs on it), Node — a supported LTS (Д10). The agent looks at the versions in lock files and the Dockerfile. Do not run an active smuggling test, even on staging behind a shared proxy: it corrupts other people's requests.
- **Source:** 20·18, 27·21, Р; ACS: performing-cve-prioritization-with-kev-catalog, exploiting-http-request-smuggling; https://www.cisa.gov/known-exploited-vulnerabilities-catalog

### Д2 · Next.js and React — the latest patch of their branch · критично
- **Must be:** the latest patch of your branch is installed, and the branch has no open advisories. The rule matters more than the CVE list: the list goes stale. What is known as of 02.12.2026:
  - **22.10.2026 — two critical RCEs in Next.js without login:** GHSA-2464-fhr4-w9xw (Image Optimization + SVG; vulnerable 10.0.0–15.5.27 and 16.0.0–16.4.0, fixed in 15.5.28 and 16.4.1) and GHSA-673q-mjm6-r5xr (`use cache`; 16.0.0–16.4.0, fixed in 16.4.1). In November 2026 — 7 more medium ones.
  - **React2Shell (CVE-2025-55182, 12.2025):** the first patches 19.0.1 / 19.1.2 / 19.2.1 are not final — on 11–12.12.2025 three more CVEs came out. You need at least 19.0.3 / 19.1.4 / 19.2.3.
  - **Middleware bypass (CVE-2025-29927):** fixed in 12.3.5, 13.5.9, 14.2.25, 15.2.3; only self-hosted is vulnerable (`next start`, standalone), on Vercel and Netlify there is no vulnerability.
- **How to check:** `npm ls next react` and compare with https://github.com/vercel/next.js/security/advisories and the GitHub Advisory Database. `npm audit` catches what is already in the database.
- **How to fix:** update to the latest patch of your branch (`npm install next@<версия> react@<версия> react-dom@<версия>`), build and check the site. Moving to a new major branch — a separate plan item with the person's consent.
- **Source:** Р.

### Д3 · (optional) Unneeded dependencies removed · низко
- **Must be:** no packages that are not imported anywhere. It gives little for protection — less code that may turn out to be vulnerable.
- **How to check:** agent: which packages from `package.json` are not imported anywhere.
- **How to fix:** `npm uninstall <пакет>` after checking that the build passes.
- **Source:** 27·22.

### Д4 · Packages suggested by AI exist · высоко
- **Must be:** every new package exists, is alive and has no typo in its name (slopsquatting — attackers register package names "invented" by AI). No suspicious `postinstall`. No packages from the database of known malicious ones.
- **How to check:** the agent lists recently added packages and `postinstall` scripts; the person opens each one on npmjs.com or pypi.org. The agent, for each new package: `https://registry.npmjs.org/<имя>` (404 — the name does not exist, it was invented) or `npm view <имя> time.created`; the package is less than a month old or has only a handful of downloads (`https://api.npmjs.org/downloads/point/last-week/<имя>`) — go through it with the person; PyPI — `https://pypi.org/pypi/<имя>/json`. OSV-Scanner (Д1) shows known malicious ones with ID `MAL-…`.
- **How to fix:** remove the suspicious package, replace it with a well-known alternative. If the malicious package was already installed — reissue the keys that were on the computer or in CI during the install (К3). Examine a suspicious package without installing it: `npm pack <имя>` downloads the archive without running its scripts.
- **Source:** Р; ACS: detecting-typosquatting-packages, detecting-malicious-npm-packages; https://osv.dev

### Д5 · Lock file in git · средне
- **Must be:** `package-lock.json`, `pnpm-lock.yaml`, `poetry.lock` or an equivalent is committed.
- **How to check:** `git ls-files` shows the lock file (same in PowerShell and bash).
- **How to fix:** commit the lock file, install dependencies with `npm ci`.
- **Source:** Р.

### Д6 · GitHub Actions pinned to the full SHA · средне
- **Must be:** after `@` — a 40-character hash, not a tag; no `pull_request_target` with a checkout of someone else's code; secrets are not printed to the log. A caveat from the Trivy advisory (GHSA-69fq-xp46-6x23): pinning `trivy-action` to a commit older than 09.04.2025 still pulled the infected `setup-trivy` — a pinned action can load unpinned ones.
- **How to check:**
  - bash: `grep -rn "uses:" .github/workflows`
  - PowerShell: `Select-String -Path .github\workflows\*.yml -Pattern "uses:"`
- **How to fix:** replace `@v4` with `@<полный SHA> # v4`; remove `pull_request_target` or do not check out code from the PR in it. So that pinned SHAs do not get stuck on old versions — add `package-ecosystem: "github-actions"` to `.github/dependabot.yml`: Dependabot will propose the new SHA itself. Its `cooldown` delay (3 days if not configured) applies to regular updates and does not delay security updates.
- **Source:** Р; ACS: securing-github-actions-workflows; https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference

### Д7 · — merged into Д1
Dependabot alerts are now part of Д1.

### Д8 · Fresh package versions are installed with a delay · средне
- **Must be:** a new version is not installed right after its release — protection from freshly infected packages. Watch the units:
  - npm 11.10+: `min-release-age` — **in days**, off by default (`min-release-age=7` in `.npmrc`).
  - pnpm 10.16+: `minimumReleaseAge` — **in minutes** (7 days = `10080` in `pnpm-workspace.yaml`). Without units it is easy to set "7 minutes" instead of "7 days".
- **How to check:** the agent looks at `.npmrc` and `pnpm-workspace.yaml`.
- **How to fix:** add the setting with the correct units.
- **Source:** Р.

### Д9 · Third-party skills, plugins and MCP read before installing · высоко
- **Must be:** every installed skill, plugin, MCP server has been read. In the Snyk study (02.2026), 13,4% of 3 984 skills had a critical issue, 76 turned out to be malicious. MCP servers run with a pinned version (`npx -y <пакет>@1.2.3`, `uvx <пакет>==1.2.3`): without a version, every run takes whatever was published today. If an MCP server holds a key to your service (Google Search Console, database, hosting), the key has read-only rights when reading is enough (К14), and the key file and the token the server saves are outside the project folder.
- **How to check:** agent: what is in `.claude/`, `.agents/`, `.mcp.json`; the person reads `SKILL.md` and the scripts before installing. A scanner for third-party skills — NVIDIA/SkillSpector ([bundles.md](../bundles.md)). Agent: in `.mcp.json`, `.cursor/mcp.json`, `.vscode/mcp.json`, in `args` after `-y` there is no package name without `@<версия>`, after `uvx` — without `==<версия>`; in `env` and `args` the paths to key files lead outside the project folder, and flags that allow writing or deleting are off if they are not needed. Do not open the key files themselves; a key written right in the config — К1. The person: what rights the key was issued with.
- **How to fix:** remove what is not needed, install only what is needed and has been read; add versions to MCP servers. Move the key file and the token out of the project folder and fix the path in the config; if they got into git — reissue the key (К3). Rights wider than needed — the person issues a new read-only key and deletes the old one.
- **Source:** Р, Df_4ZSjhgI8; ACS: auditing-mcp-servers-for-tool-poisoning.

### Д10 · The runtime still gets fixes · средне
- **Must be:** the Node, Python and base image versions are not out of support. As of 04.12.2026, Node 18 and 20, Python 3.9 and 3.10 no longer get security fixes; Node 22 is supported until 30.04.2027 — time to plan Node 24.
- **How to check:** agent — `FROM` in the Dockerfile, `.nvmrc`, `.node-version`, `engines.node` in `package.json`, `.python-version`, `runtime.txt`; the person — the Node version in Vercel or Netlify settings; on your own server `node -v`, `python3 -V`. Dates — `https://endoflife.date/api/v1/products/<продукт>` (`nodejs`, `python`).
- **How to fix:** move to a supported LTS, first on staging, then in production. A major update — on a separate «да».
- **Source:** ACS: implementing-patch-management-workflow; https://endoflife.date/nodejs, https://endoflife.date/python

### Д11 · GITHUB_TOKEN has read-only permissions · высоко
- **Must be:** every workflow has `permissions:` at the top (`contents: read` or `{}`), write permission — only for the job that needs it. In the repository settings «Workflow permissions: Read», «Allow GitHub Actions to create and approve pull requests» turned off. `actions/checkout` has `persist-credentials: false` if there is no `git push` after it: otherwise the token stays in `.git/config` and can leave together with an artifact.
- **How to check:** agent — workflows without top-level `permissions:` or with `write-all`. If `gh` is installed and logged in — `gh api repos/<владелец>/<репо>/actions/permissions/workflow` → `"default_workflow_permissions": "read"`, `"can_approve_pull_request_reviews": false`.
- **How to fix:** add `permissions:`; the job that does a release or push gets `contents: write` for itself only. Run the workflow and make sure it passes.
- **Source:** ACS: securing-github-actions-workflows; https://docs.github.com/en/rest/actions/permissions

### Д12 · Text from PRs and issues is not substituted into workflow commands · высоко
- **Must be:** `run:` has no `${{ github.event.pull_request.title }}`, `….body`, `github.head_ref`, `github.event.issue.title` and `body`, `github.event.comment.body`, `github.event.review.body`, `github.event.head_commit.message`. Anyone can write this text: a PR title like `"; curl … | sh #` will run inside the workflow together with its secrets.
- **How to check:** agent — `${{ github.event.` and `github.head_ref` inside `run:` blocks in `.github/workflows`. If already installed — `actionlint` and `zizmor .` (works offline without a GitHub token).
- **How to fix:** pass the value through `env:` (`TITLE: ${{ github.event.pull_request.title }}`), and in the script write `"$TITLE"` in quotes.
- **Source:** ACS: securing-github-actions-workflows, detecting-supply-chain-attacks-in-ci-cd; https://docs.zizmor.sh/usage/

### Д13 · Your own runner (self-hosted) does not serve a public repository · критично
- **Must be:** `runs-on: self-hosted` — only in a private repository. In a public one, any PR from a fork runs its own code on your machine. A runner on the production VPS is dangerous in a private one too: the workflow sees the production keys and the server itself.
- **How to check:** agent — `runs-on:` with `self-hosted` in `.github/workflows` and the repository visibility; if `gh` is installed — `gh api repos/<владелец>/<репо>/actions/runners`.
- **How to fix:** move to GitHub runners (`runs-on: ubuntu-latest`); remove the runner from the server and reissue the secrets it saw (К3).
- **Source:** own addition based on ACS: securing-github-actions-workflows; https://docs.github.com/en/actions/reference/security/secure-use

### Д14 · Production CI secrets — behind an environment, to the cloud — without permanent keys · средне · if CI deploys
- **Must be:** deploy secrets are in `environment: production`, available only to the main branch. CI reaches AWS, Google Cloud and similar clouds via OIDC (`permissions: id-token: write` and a role in the cloud), not with a long-lived key in Secrets.
- **How to check:** the person — Settings → Environments; agent — `aws-access-key-id`, `AWS_SECRET_ACCESS_KEY` and other cloud keys in `.github/workflows`.
- **How to fix:** move the secrets into an environment and restrict the branches. On GitHub Free, environments exist only in public repositories, in private ones — with GitHub Pro (for a user) or Team (for an organization); a required reviewer on Free, Pro and Team — only in public ones. Without an environment — at least separate secrets for deploy and a deploy workflow only on `push` to main.
- **Source:** ACS: securing-github-actions-workflows; https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments

### Д15 · SSH deploy from CI recognizes the server by its host key · высоко · if CI deploys over SSH
- **Must be:** the server fingerprint is pinned (a `known_hosts` line in a secret), not disabled with `StrictHostKeyChecking=no`: otherwise a server substituted along the way gets everything the deploy sends there (code, `.env`). The deploy key on the server is restricted (С13), the deploy user is not in the docker group (С14).
- **How to check:** agent — `StrictHostKeyChecking=no` or `StrictHostKeyChecking no` in `.github/`; `appleboy/ssh-action` has `fingerprint` set.
- **How to fix:** once run `ssh-keyscan -t ed25519 <сервер>` and compare the fingerprint with `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` in the hosting web console; put the line into a secret and write it to `~/.ssh/known_hosts` before connecting.
- **Source:** ACS: securing-github-actions-workflows; https://man.openbsd.org/ssh_config#StrictHostKeyChecking, https://github.com/appleboy/ssh-action

### Д16 · The main branch cannot be rewritten · низко
- **Must be:** a rule on main (ruleset or branch protection) forbids force-push and deletion: a stolen token will not rewrite the history unnoticed.
- **How to check:** if `gh` is installed — `gh api repos/<владелец>/<репо>/rulesets` and `gh api repos/<владелец>/<репо>/branches/main/protection` (404 — no protection); otherwise Settings → Rules or Branches.
- **How to fix:** turn on «Restrict deletions» and «Block force pushes» for main. In private repositories on GitHub Free, branch protection is not available (it is a Pro feature) — then n/a.
- **Source:** ACS: securing-github-actions-workflows; https://docs.github.com/en/get-started/learning-about-github/githubs-plans

### Д17 · Packages do not run their own code on install · высоко
- **Must be:** dependency install scripts (`preinstall`, `postinstall`) are off by default and allowed only for known packages — this is how worms like Shai-Hulud spread. pnpm and Bun work this way on their own; npm — only with `ignore-scripts=true` in `.npmrc`.
- **How to check:** agent — `.npmrc`; packages with install scripts — in `package-lock.json` by the field `"hasInstallScript": true`.
- **How to fix:** npm — `ignore-scripts=true`, then check the build: rebuild packages with a native part (esbuild, sharp, bcrypt, prisma) explicitly with `npm rebuild <пакет> --ignore-scripts=false`; your own `prepare` (husky) will also stop running by itself. pnpm — allowed packages via `pnpm approve-builds` (the `allowBuilds` list in `pnpm-workspace.yaml`); Bun — `trustedDependencies` in `package.json` (replaces the built-in list). Check the build and the launch right away.
- **Source:** ACS: detecting-malicious-npm-packages, detecting-typosquatting-packages; https://pnpm.io/supply-chain-security, https://bun.sh/docs/install/lifecycle, https://docs.npmjs.com/cli/v11/commands/npm-rebuild

### Д18 · Internal packages cannot be substituted from npm · средне · if a monorepo or your own packages
- **Must be:** your own packages (`@myapp/db`, `utils`) are taken only locally — `workspace:*` in pnpm, Yarn, Bun — or their scope on npm is registered to you. Otherwise the build, not finding the package nearby (the Dockerfile copied one folder and ran `npm install`), takes someone else's package with the same name from npm.
- **How to check:** agent — internal names from `package.json` and `workspaces`; for each `https://registry.npmjs.org/<имя>`: 404 — the name is free, anyone can take it; `.npmrc` with `@scope:registry=` for your own registry.
- **How to fix:** `workspace:*`; in the Dockerfile copy all the needed packages; claim the scope on npmjs.com (the person creates the organization).
- **Source:** ACS: detecting-dependency-confusion.
