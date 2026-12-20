# 1. Database (Б1–Б9)

> n/a if the project has no database of its own. Supabase, Firebase and your own Postgres all go here. Current as of 04.12.2026.
> Item format: must be → how to check → how to fix → source. Contents: [INDEX.md](INDEX.md).
> **Database only behind your own server** (SQLAlchemy, Django ORM, Prisma on the server, SQLite, your own Postgres or MySQL without Supabase; the browser does not go to the database, the frontend has no keys to it). Then:
> - Б1, Б2, Б5, Б7 — n/a: RLS, Firebase rules and `anon` grants are needed when the browser talks to the database itself. Here the API protects other people's data: П1, П2;
> - Б3 — check it through the API, like П5: can a user send `role`, `credits`, `is_admin` in a request and write them;
> - Б4 — only if files are stored in cloud storage (S3, R2, Supabase Storage); your own files on the server — group 07;
> - check Б6 and Б8 as usual: the connection string does not get into the frontend, the production database is separate from the test one;
> - Б9 — for a managed database (Supabase, Neon, Railway, Render, RDS); your own Postgres on a VPS — С15.

### Б1 · RLS on every table, policies make sense · критично
- **Must be:** every table in an exposed schema has RLS (row-level access rules) enabled, and each has policies that make sense: who reads, who writes. Supabase emails about tables without RLS do not go to spam (former М3).
- **How to check:** Supabase → Advisors → Security — zero errors `rls_disabled_in_public`, `rls_enabled_no_policy`, `rls_policy_always_true` (lint 0024), `policy_exists_rls_disabled`. Also look at `rls_references_user_metadata` (0015, see Б3), `sensitive_columns_exposed` (0023), `security_definer_view` (0010), `auth_users_exposed` (0002). If the Supabase CLI is already installed and the project is linked: `supabase db advisors --remote --type security` — without `--remote` the command looks at the **local** database and will honestly say there are no errors. Agent: a table «таблица → кто читает → кто пишет» from the migrations (`supabase/migrations`, `*.sql`).
- **How to fix:** with a migration, not by hand in the production database: `alter table <таблица> enable row level security;` and separate policies for select / insert / update / delete with a condition like `auth.uid() = user_id`. `using (true)` — only for reading what is meant to be public. Recheck — Advisors.
- **Source:** 20·3, 27·3, 12·12, Р.

### Б2 · A database request without login does not return other people's data · критично
- **Must be:** with the public key from the browser you cannot read other people's rows.
- **How to check:** stage 1 — from the code: every table has RLS and policies (Б1); the `supabase db advisors` output from stage 0. Live — stage 2 on staging (attack 12): with the public anon/publishable key, one read request `limit=1` to each table. The response is empty or 401. Supabase allows testing your own project without flooding ([law.md](../law.md)). Do not write or delete anything.
- **How to fix:** close the table with RLS (Б1). Leave public only what is meant to be public.
- **Source:** 12·12, 20·3, Р.

### Б3 · The user does not change money and permission columns themselves · критично
- **Must be:** `plan`, `is_premium`, `credits`, `balance`, `role`, `is_admin` cannot be changed from the user's own account. Plan and role are not read from Supabase `user_metadata` — the user changes it themselves (lint 0015 `rls_references_user_metadata`).
- **How to check:** agent: «who can write to these columns», whether there is `auth.jwt() -> 'user_metadata'` in policies and permission code. Staging: as a test user, update your own row with `plan: 'pro'` → error.
- **How to fix:** payment and role fields go in a separate table that only the server writes to (payment webhook, server function). Permissions come from `app_metadata` or your own table. The update policy on the profile does not include these columns.
- **Source:** 12·7, 20·15, Р.

### Б4 · File storage is private · высоко
- **Must be:** buckets are private, listing is closed, files are served by a signed link with an expiry. Paid and private content is not stored in a public bucket — otherwise the subscription check is bypassed with a plain link. The root of an S3, Google Cloud Storage or Azure bucket does not return a file list; in AWS, Block Public Access is on for the whole account.
- **How to check:** Supabase Advisors — no `public_bucket_allows_listing` (0025). Firebase → Storage → Rules. Agent: where links to files are created, which bucket addresses are in the code. The person: open the bucket address from the code in a browser — a file list (`<ListBucketResult` or `<EnumerationResults`) = ✗; AWS, if `aws` is already installed — `aws s3control get-public-access-block --account-id <id>`: all four settings `true`.
- **How to fix:** make the bucket private; the server checks permissions and issues a signed link with a short expiry (minutes, not days). Block Public Access for the whole AWS account breaks buckets that are public on purpose (static files, site images) — first move them to a CDN or signed links, then turn it on.
- **Source:** Р; ACS: auditing-aws-s3-bucket-permissions, remediating-s3-bucket-misconfiguration, detecting-azure-storage-account-misconfigurations; https://docs.aws.amazon.com/AmazonS3/latest/userguide/configuring-block-public-access-account.html

### Б5 · Firebase has no `if true` rules and no test mode · критично
- **Must be:** not a single `allow read, write: if true` rule and no test-mode rules with a date.
- **How to check:** Firebase Console → Firestore, Realtime Database, Storage → Rules, plus Rules Playground. Agent: `firestore.rules`, `database.rules.json`, `storage.rules`.
- **How to fix:** rules based on `request.auth.uid` and the document owner; check each one in Rules Playground.
- **Source:** 12·12, Р.

### Б6 · No database master key in the frontend · критично
- **Must be:** only anon/publishable in the frontend. Supabase `service_role` or the new `sb_secret_…`, a connection string with a password — only on the server and only where they cannot be avoided. The app's database role has no superuser rights.
- **How to check:** agent: «where service_role, `sb_secret_`, a superuser connection string are used, and whether that place can be reached without login». Script К1 catches `sb_secret_` and the old service_role.
- **How to fix:** remove the key from client code and from `NEXT_PUBLIC_*` / `VITE_*`, call the database through a server route that checks login itself. If the key was already in the frontend — reissue it (К3).
- **Source:** 9·6, Р.

### Б7 · `anon` grants only together with RLS · высоко
- **Must be:** the `anon` and `authenticated` roles get grants only on tables with RLS and policies. Supabase no longer exposes new tables in the Data API automatically: for new projects — since 30.05.2026, for all existing ones — since 30.10.2026. Error `42501` hints at GRANT, but you must not «fix» it with `GRANT ALL`.
- **How to check:** no `GRANT ALL … TO anon` and `TO authenticated` without policies.
  - bash: `grep -rn "GRANT" supabase/migrations`
  - PowerShell: `Select-String -Path supabase\migrations\*.sql -Pattern "GRANT"`
- **How to fix:** grant only what is needed (`grant select on <таблица> to authenticated;`) and only on tables that already have RLS and policies (Б1).
- **Source:** Р.

### Б8 · Production database is separate from the test one · высоко
- **Must be:** local development, staging and preview builds (Vercel, Netlify) go to a separate database project. The AI agent has no production keys and no delete rights.
- **How to check:** the person: the development `.env` points to the dev project (the agent does not open the file itself — look at the project name in the dashboard). Claude Code's MCP settings have no production service key. `vercel env ls` — Preview has its own connection string (А7).
- **How to fix:** set up a separate dev/staging project, move the development and preview keys there; in MCP — only the dev key.
- **Source:** Р.

### Б9 · Managed database: the connection is encrypted, network access is narrow · средне · if the database is Supabase, Neon, Railway, Render, RDS
- **Must be:** connections to the database are SSL only (in Supabase — «Enforce SSL on incoming connections»). Where the plan allows — database access only from the needed addresses: Supabase Network Restrictions, Render access rules, an RDS security group that is not `0.0.0.0/0`. The database's public TCP address is off if nobody uses it (Railway).
- **How to check:** the person — database settings in the dashboard; the agent — the code asks for `sslmode=require` (the agent does not open the connection string itself, it is in a variable).
- **How to fix:** turn them on one at a time. Turning on SSL in Supabase immediately drops non-SSL connections — clients must reconnect. Before restricting by address, find out where you connect from yourself and where the app connects from: serverless (Vercel) addresses change — then a long password and SSL are what remains.
- **Source:** ACS: detecting-compromised-cloud-credentials; https://supabase.com/docs/guides/platform/ssl-enforcement, https://supabase.com/docs/guides/platform/network-restrictions
