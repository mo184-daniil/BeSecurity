# 5. Input and injections (В1–В15)

> Always needed. Current as of 04.12.2026. Contents: [INDEX.md](INDEX.md).

### В1 · SQL only with parameters · критично
- **Must be:** queries use parameters or an ORM, no string concatenation. This includes data read from your own database (a saved name, a filter) — "second-order SQL". Sorting, column and table names from the request — only from an allowlist: they cannot be passed as a parameter.
- **How to check:** the agent looks for `${`, f-strings and `+` inside SQL; Knex `orderByRaw`/`whereRaw` with a variable, Sequelize `order` with a field from the request, Prisma `$queryRawUnsafe`, `ORDER BY ${…}`. Staging: `' OR 1=1 --` in login and search → an ordinary error without SQL text.
- **How to fix:** a parameterized query (`$1`, `?`) or ORM methods instead of a string; for sorting — `allowed.includes(sort) ? sort : 'created_at'`.
- **Source:** 12·1, 20·6, 27·10; ACS: performing-second-order-sql-injection, exploiting-sql-injection-vulnerabilities.

### В2 · All input is validated on the server · высоко
- **Must be:** a schema on the server (zod, pydantic, etc.) checks the type, length and format of every field. A check only in the browser does not count. The `start_param` parameter from a Telegram `startapp` link is user input too.
  - The schema also checks query and path parameters: an array instead of a string is rejected (Express turns `?id=1&id=2` into an array).
  - Secrets, signatures and tokens are compared with a constant-time function: `crypto.timingSafeEqual`, `hmac.compare_digest`, in PHP — `hash_equals`. In PHP the comparison is `===`, not `==`.
- **How to check:** agent: every endpoint has a schema; `req.query.x` and `searchParams.get()` without a schema; `===` or `==` when comparing a signature or token; PHP `==` and `in_array` without `true` on tokens.
- **How to fix:** a schema on the input of every handler, refuse with 400 on mismatch.
- **Source:** 20·7, 27·6, Р; ACS: performing-http-parameter-pollution-attack, exploiting-type-juggling-vulnerabilities.

### В3 · User text is not output as raw HTML · высоко
- **Must be:** no `dangerouslySetInnerHTML`, `v-html`, `innerHTML`, `|safe` with someone else's text without sanitizing.
- **How to check:** the agent looks for raw output (after a sanitizer it is not a finding). Staging: name `<img src=x onerror=alert(1)>` → shown as text, no window pops up.
- **How to fix:** the framework's normal output (it escapes) or sanitizing with DOMPurify before inserting HTML.
- **Source:** 12·9, 20·8, 27·7.

### В4 · The server does not follow a user's link into the internal network (SSRF) · высоко
- **Must be:** "upload from a link" and AI that open URLs cannot reach the internal network and `169.254.169.254`. This also covers webhook addresses that customers enter, and rendering PDFs or screenshots from user HTML: Puppeteer, Playwright and wkhtmltopdf can read `file://` and the cloud metadata address.
- **How to check:** agent: where the server opens a user's URL; whether private IPs are blocked **after** DNS resolution, an overall download time limit (Л3), a size limit. The connection goes to exactly the checked IP (otherwise DNS gets swapped between the check and the request); IPs in other notations (`2130706433`, `0x7f.1`, `[::ffff:127.0.0.1]`) are rejected too. Separately — `[64:ff9b::7f00:1]` and `[64:ff9b::a9fe:a9fe]`: these are `127.0.0.1` and `169.254.169.254` inside IPv6 (NAT64). Python considers them public, but on a network with NAT64 they lead inside. If only `https` is allowed and the certificate is checked against the name from the link, the internal service's response will not get out: this is a note, not ✗.
- **How to fix:** allow only `http(s)`, resolve the name to an IP and refuse private ranges and the cloud metadata address, a timeout and a size limit, no following redirects to internal addresses. Node — `request-filtering-agent` or `ssrf-req-filter`; Python — after `socket.getaddrinfo` let through only `ipaddress.ip_address(ip).is_global` (the trio `is_private`, `is_loopback`, `is_link_local` lets `100.64.0.0/10` through) and separately block `64:ff9b::/96` and `::/96`; send the request to that IP. In the PDF renderer — block `file://` and network requests.
- **Source:** Р; ACS: exploiting-server-side-request-forgery, performing-blind-ssrf-exploitation, performing-ssrf-vulnerability-exploitation.

### В5 · Errors go out without stack traces · средне
- **Must be:** in production a short error message, debug mode off. No open debug pages. The Werkzeug debugger (`debug=True`) shows code and gives a console on the server protected only by a PIN — this is «критично» right away. There must also be no Django `DEBUG = True` page, Laravel Telescope and Ignition, `next dev` instead of `next start`, Adminer, phpMyAdmin, `/actuator`.
- **How to check:** open a non-existent address and send broken JSON → a short response. Script — the `[В5]` line (known debug pages and debug signatures on the error page). Agent: `DEBUG`, `NODE_ENV=production`, a common error handler; `debug=True`, `FLASK_DEBUG`, `APP_DEBUG=true`, `next dev` or `npm run dev` in Dockerfile, Procfile, pm2.
- **How to fix:** a common error handler returns the code and a short text, details go only to the log (without secrets, К10); turn debugging off with an environment variable, DB panels — remove them or put them behind a login.
- **Source:** 20·17, 27·20; ACS: testing-for-sensitive-data-exposure, performing-web-application-scanning-with-nikto.

### В6 · No open redirects · средне · in sign-in via OAuth and magic link — высоко
- **Must be:** the parameters `next`, `returnTo`, `redirect`, `redirect_to`, `callbackUrl`, `url`, `continue` lead only to your own pages. Otherwise the link «твой-сайт/login?next=фишинг» looks trusted, and with sign-in via OAuth or magic link it carries away the code or token.
- **How to check:**
  - Agent: `redirect(`, `res.redirect(`, `NextResponse.redirect(`, `RedirectResponse(` with a value from `searchParams` or `req.query`.
  - Concatenation `` `${origin}${next}` ``: the value `@evil.com` turns the address into `https://твой-сайт@evil.com`. A `startsWith('/')` check without blocking `//` and `/\`.
  - Staging: `?next=https://evil.example`, `?next=//evil.example`, `?next=/\evil.example` → after sign-in we stay on our own domain.
- **How to fix:** `const u = new URL(next, origin); if (u.origin !== origin) next = '/'`; better — a list of allowed paths.
- **Source:** ACS: testing-for-open-redirect-vulnerabilities.

### В7 · No injections into MongoDB queries, Supabase filters and regexes · критично
- **Must be:** a MongoDB query gets strings and numbers, not objects from the user. In Supabase, user text is not pasted into a filter string. A regular expression from input is escaped.
- **How to check:**
  - Agent: `find({ email: req.body.email, password: req.body.password })` without a type check — the body `{"password": {"$ne": ""}}` lets you in without a password; `$where`, `$regex` from input.
  - Supabase: `.or(` or `.filter(` with a template string — in `` .or(`name.ilike.%${q}%`) `` the user appends their own conditions after a comma.
  - `new RegExp(userInput)`, `re.compile(user_input)` — also a server hang (ReDoS).
  - Staging: sign-in with the body `{"email":"<тестовая почта>","password":{"$ne":""}}` → 400.
- **How to fix:** zod `z.string()` on every field; `mongoose.set('sanitizeFilter', true)`; in Supabase — `.ilike()`, `.eq()` with a single value instead of building an `.or()` string, and if `.or()` is needed — strip commas, dots and parentheses from the input; regexes — `escape-string-regexp` (Node), `re.escape` (Python).
- **Source:** ACS: exploiting-nosql-injection-vulnerabilities, exploiting-api-injection-vulnerabilities.

### В8 · Input does not get into commands or `eval` · критично
- **Must be:** user text and AI responses never get into a command line, `eval` or its equivalents.
- **How to check:**
  - Agent: Node — `exec(`, `execSync(` with a template string, `spawn(..., { shell: true })`; Python — `os.system`, `os.popen`, `subprocess.run(..., shell=True)` with an f-string.
  - Wrappers around ffmpeg, ImageMagick, yt-dlp, pandoc, git. A file name or link starting with `-` — the command takes it for its own option.
  - `eval(`, `new Function(`, `vm.runInNewContext` (this is not a sandbox), Python `eval`/`exec`.
  - Staging: `; sleep 5` and `$(sleep 5)` in a file name or link → response without delay.
- **How to fix:** `execFile` or `spawn('ffmpeg', ['-i', path])` with an array, without a shell; `subprocess.run(['ffmpeg', '-i', path])`; `--` before user arguments; the server sets the file name (Ф3); instead of `eval` — `JSON.parse`, `ast.literal_eval`.
- **Source:** ACS: exploiting-api-injection-vulnerabilities, detecting-serverless-function-injection.

### В9 · User text does not become a template (SSTI) · критично
- **Must be:** user text is passed into a template as a value, not as the template itself. Otherwise `{{ … }}` runs on the server — up to reading `.env`.
- **How to check:**
  - Agent: Flask `render_template_string(` with an f-string or concatenation; Jinja2 `Template(text).render()`, `env.from_string(text)`.
  - Node: `nunjucks.renderString(`, `ejs.render(userInput)`, `Handlebars.compile(userInput)`, `pug.render(`; user templates for emails and pages.
  - Staging: name `{{7*7}}` and `${7*7}` → shown as is, not `49`.
- **How to fix:** `render_template('page.html', name=text)`. If users need their own templates — `jinja2.sandbox.SandboxedEnvironment` or a logic-less engine (Mustache, LiquidJS).
- **Source:** ACS: exploiting-template-injection-vulnerabilities.

### В10 · Untrusted (outside) data is not unpacked with pickle or unsafe YAML · критично
- **Must be:** data from the user (files, cookies, request body, a queue the client can write to) is read as JSON or with a safe loader.
- **How to check:** agent: `pickle.load`/`pickle.loads`, `joblib.load`, `jsonpickle.decode`, `yaml.load(` without `SafeLoader`, `torch.load(` on uploaded files; Node — the `node-serialize` package; PHP — `unserialize(`.
- **How to fix:** JSON; `yaml.safe_load`; `torch.load(path, weights_only=True)`; models — in the safetensors format.
- **Source:** ACS: exploiting-insecure-deserialization.

### В11 · XML is parsed without external entities (XXE) · высоко · if you accept XML, SVG, DOCX, XLSX or SAML
- **Must be:** the parser does not load external entities or the network, the size is limited. XML shows up more often than it seems: SVG is XML, DOCX and XLSX are archives with XML inside; also RSS, 1С exports (CommerceML), SAML and SOAP.
- **How to check:** agent: Python `xml.etree`, `xml.dom.minidom`, `lxml.etree.parse`/`fromstring` without `resolve_entities=False` on other people's files; Node `libxmljs` with `noent: true`.
- **How to fix:** Python — `defusedxml` instead of the standard modules; `lxml` — `etree.XMLParser(resolve_entities=False, no_network=True)`; in any parser do not enable external entity substitution and DTD.
- **Source:** ACS: testing-for-xxe-injection-vulnerabilities, testing-for-xml-injection-vulnerabilities, performing-soap-web-service-security-testing.

### В12 · `../` cannot get out of the folder · критично
- **Must be:** when the server reads or serves a file by a name from the request, the final path is checked: it is inside the allowed folder. The same when extracting archives (zip slip).
- **How to check:**
  - Agent: Express `res.sendFile(path.join(dir, req.query.file))`, `fs.readFile(` or `createReadStream(` with input; Python `open(f"uploads/{name}")`, Flask `send_file(`, FastAPI `FileResponse(`.
  - Next.js `[...path]` that reads the disk; `adm-zip`, `unzipper`, `zipfile.extractall`, `tarfile.extractall` without path checks.
  - Staging: `?file=../../.env`, `..%2f..%2f.env` → 400 or 404.
- **How to fix:**
  - Node: `const p = path.resolve(base, name); if (!p.startsWith(base + path.sep))` → 400.
  - Python: `werkzeug.utils.safe_join` or Flask `send_from_directory`; `tarfile` — `extractall(dir, filter='data')`; in zip check the path of each file the same way.
  - Better to store files under an id from the database.
- **Source:** ACS: performing-directory-traversal-testing; [Python: tarfile filters](https://docs.python.org/3/library/tarfile.html#tarfile-extraction-filter).

### В13 · Forms that send emails do not send spam and phishing in your name · высоко
- **Must be:** in "feedback", "invite" and "share":
  - there is one recipient and a schema checks it (for a contact form — you yourself);
  - the text is your template, without arbitrary HTML and links from the user;
  - the name, subject and `Reply-To` contain no `\r\n`; there is a limit of emails per day.

  Otherwise phishing goes out with your SPF and DKIM, the domain lands on blocklists, password reset emails stop arriving.
- **How to check:** the agent looks for `sendMail`, `nodemailer`, `resend.emails.send`, `smtplib`, `EmailMessage` and where `to`, `from`, `subject`, `html`, `reply_to` come from. Staging: name `Тест\r\nBcc: <вторая тестовая почта>` → no extra recipient in the email.
- **How to fix:** zod or pydantic with a single email and a ban on `\r\n`; the sender and recipient of the contact form — from settings, the visitor's email — only in `Reply-To`; the name in the template is escaped; a limit (Л1).
- **Source:** ACS: testing-for-email-header-injection.

### В14 · No prototype pollution in JavaScript · высоко · n/a without JavaScript on the server
- **Must be:** JSON from the user is not deep-merged into objects without filtering the keys `__proto__`, `constructor`, `prototype`. Otherwise it changes the behavior of the whole application, up to bypassing permission checks.
- **How to check:** the agent looks for `_.merge`, `_.defaultsDeep`, `merge-deep`, `deepmerge`, custom `deepMerge` and `setByPath` on `req.body` and other data from the request.
- **How to fix:** a zod schema (`z.object` drops unknown keys); reject these three keys; dictionaries — `Map` or `Object.create(null)`; `lodash` — the latest version (Д1).
- **Source:** ACS: exploiting-prototype-pollution-in-javascript.

### В15 · GraphQL is closed to brute force and heavy queries · высоко · if you have GraphQL
- **Must be:**
  - In production the schema description (introspection) and the console (GraphiQL, Playground, Apollo Sandbox) are turned off.
  - There are limits on depth, complexity and the number of aliases. Otherwise one request carries hundreds of password or code attempts, and Л1 does not see them.
  - Permissions are checked in every resolver; lists have a bounded `limit`; «Did you mean …» hints are turned off.
- **How to check:**
  - Script — the `[В15]` line (open introspection and console on `/graphql` and `/api/graphql`).
  - Agent: Apollo Server without an explicit `introspection: false` in production; no `graphql-depth-limit`, `graphql-query-complexity` or `@escape.tech/graphql-armor`; in Strawberry no `QueryDepthLimiter`; resolvers without a `context.user` check.
  - Staging: 50 `login(...)` aliases in one request → refused; nesting of 15 levels → refused.
- **How to fix:** `@escape.tech/graphql-armor` (depth, aliases, cost and hints in one package); the `NoSchemaIntrospectionCustomRule` rule from the `graphql` package; Strawberry — `QueryDepthLimiter` and `MaxTokensLimiter`. Supabase `/graphql/v1` obeys RLS: an open schema there is normal, protection is Б1.
- **Source:** ACS: performing-graphql-security-assessment, performing-graphql-introspection-attack, performing-graphql-depth-limit-attack; [Strawberry: extensions](https://strawberry.rocks/docs/extensions).
