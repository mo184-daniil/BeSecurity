# 5. Ввод и инъекции (В1–В15)

> Нужна всегда. Актуально на 04.12.2026. Оглавление — [INDEX.md](INDEX.md).

### В1 · SQL только с параметрами · критично
- **Должно быть:** запросы через параметры или ORM, без склейки строк. В том числе для данных, прочитанных из своей же базы (сохранённое имя, фильтр) — «SQL второго порядка». Сортировка, имена колонок и таблиц из запроса — только из списка разрешённых: параметром их не передать.
- **Как проверить:** агент ищет `${`, f-строки и `+` внутри SQL; Knex `orderByRaw`/`whereRaw` с переменной, Sequelize `order` с полем из запроса, Prisma `$queryRawUnsafe`, `ORDER BY ${…}`. Staging: `' OR 1=1 --` в логин и поиск → обычная ошибка без текста SQL.
- **Как исправить:** параметризованный запрос (`$1`, `?`) или методы ORM вместо строки; для сортировки — `allowed.includes(sort) ? sort : 'created_at'`.
- **Источник:** 12·1, 20·6, 27·10; ACS: performing-second-order-sql-injection, exploiting-sql-injection-vulnerabilities.

### В2 · Всё входящее проверяется на сервере · высоко
- **Должно быть:** тип, длина, формат каждого поля проверяет схема на сервере (zod, pydantic и т. п.). Проверка только в браузере не считается. Параметр `start_param` из ссылки Telegram `startapp` — тоже ввод пользователя.
  - Схема проверяет и параметры адреса и пути: массив вместо строки отклоняется (Express превращает `?id=1&id=2` в массив).
  - Секреты, подписи и токены сравниваются функцией постоянного времени: `crypto.timingSafeEqual`, `hmac.compare_digest`, в PHP — `hash_equals`. В PHP сравнение — `===`, а не `==`.
- **Как проверить:** агент: у каждого эндпоинта есть схема; `req.query.x` и `searchParams.get()` без схемы; `===` или `==` при сравнении подписи или токена; PHP `==` и `in_array` без `true` на токенах.
- **Как исправить:** схема на вход каждого обработчика, отказ 400 при несовпадении.
- **Источник:** 20·7, 27·6, Р; ACS: performing-http-parameter-pollution-attack, exploiting-type-juggling-vulnerabilities.

### В3 · Текст пользователя не выводится сырым HTML · высоко
- **Должно быть:** нет `dangerouslySetInnerHTML`, `v-html`, `innerHTML`, `|safe` с чужим текстом без очистки.
- **Как проверить:** агент ищет сырой вывод (после санитайзера — не находка). Staging: имя `<img src=x onerror=alert(1)>` → показывается текстом, окно не выскакивает.
- **Как исправить:** обычный вывод фреймворка (он экранирует) или очистка DOMPurify перед вставкой HTML.
- **Источник:** 12·9, 20·8, 27·7.

### В4 · Сервер не ходит по ссылке пользователя во внутреннюю сеть (SSRF) · высоко
- **Должно быть:** «загрузить по ссылке» и ИИ, которые открывают URL, не достают до внутренней сети и `169.254.169.254`. Сюда же — адреса вебхуков, которые вводят клиенты, и рендер PDF или скриншотов из пользовательского HTML: Puppeteer, Playwright и wkhtmltopdf могут прочитать `file://` и адрес метаданных облака.
- **Как проверить:** агент: где сервер открывает URL пользователя; есть ли запрет приватных IP **после** разрешения DNS, общий срок скачивания (Л3), лимит размера. Соединение идёт именно с проверенным IP (иначе DNS подменят между проверкой и запросом); IP в других записях (`2130706433`, `0x7f.1`, `[::ffff:127.0.0.1]`) тоже отклоняются. Отдельно — `[64:ff9b::7f00:1]` и `[64:ff9b::a9fe:a9fe]`: это `127.0.0.1` и `169.254.169.254` внутри IPv6 (NAT64). Python считает их публичными, а в сети с NAT64 они ведут внутрь. Пускают только `https` и проверяют сертификат на имя из ссылки — ответ внутреннего сервиса наружу не уйдёт: это заметка, а не ✗.
- **Как исправить:** разрешить только `http(s)`, разрешить имя в IP и отказать для приватных диапазонов и адреса метаданных облака, таймаут и лимит размера, без переходов по редиректам на внутренние адреса. Node — `request-filtering-agent` или `ssrf-req-filter`; Python — после `socket.getaddrinfo` пускать только `ipaddress.ip_address(ip).is_global` (тройка `is_private`, `is_loopback`, `is_link_local` пропускает `100.64.0.0/10`) и отдельно запретить `64:ff9b::/96` и `::/96`; запрос на этот IP. В рендерере PDF — запрет `file://` и сетевых запросов.
- **Источник:** Р; ACS: exploiting-server-side-request-forgery, performing-blind-ssrf-exploitation, performing-ssrf-vulnerability-exploitation.

### В5 · Ошибки наружу без стектрейсов · средне
- **Должно быть:** в бою короткое сообщение об ошибке, режим отладки выключен. Открытых отладочных страниц нет. Отладчик Werkzeug (`debug=True`) показывает код и даёт консоль на сервере, защищённую только PIN-кодом, — это сразу критично. Также не должно быть страницы Django `DEBUG = True`, Laravel Telescope и Ignition, `next dev` вместо `next start`, Adminer, phpMyAdmin, `/actuator`.
- **Как проверить:** открыть несуществующий адрес и отправить сломанный JSON → короткий ответ. Скрипт — строка `[В5]` (известные страницы отладки и подписи отладки на странице ошибки). Агент: `DEBUG`, `NODE_ENV=production`, общий обработчик ошибок; `debug=True`, `FLASK_DEBUG`, `APP_DEBUG=true`, `next dev` или `npm run dev` в Dockerfile, Procfile, pm2.
- **Как исправить:** общий обработчик ошибок отдаёт код и короткий текст, подробности — только в журнал (без секретов, К10); отладку выключить переменной окружения, панели БД — убрать или закрыть входом.
- **Источник:** 20·17, 27·20; ACS: testing-for-sensitive-data-exposure, performing-web-application-scanning-with-nikto.

### В6 · Нет открытых переадресаций · средне · во входе через OAuth и magic link — высоко
- **Должно быть:** параметры `next`, `returnTo`, `redirect`, `redirect_to`, `callbackUrl`, `url`, `continue` ведут только на свои страницы. Иначе ссылка «твой-сайт/login?next=фишинг» выглядит доверенной, а при входе через OAuth или magic link уводит код или токен.
- **Как проверить:**
  - Агент: `redirect(`, `res.redirect(`, `NextResponse.redirect(`, `RedirectResponse(` со значением из `searchParams` или `req.query`.
  - Склейка `` `${origin}${next}` ``: значение `@evil.com` превращает адрес в `https://твой-сайт@evil.com`. Проверка `startsWith('/')` без запрета `//` и `/\`.
  - Staging: `?next=https://evil.example`, `?next=//evil.example`, `?next=/\evil.example` → после входа остаёмся на своём домене.
- **Как исправить:** `const u = new URL(next, origin); if (u.origin !== origin) next = '/'`; лучше — список разрешённых путей.
- **Источник:** ACS: testing-for-open-redirect-vulnerabilities.

### В7 · Нет инъекций в запросы MongoDB, фильтры Supabase и регулярки · критично
- **Должно быть:** в запрос к MongoDB попадают строки и числа, а не объекты от пользователя. В Supabase текст пользователя не вклеивается в строку фильтра. Регулярное выражение из ввода экранируется.
- **Как проверить:**
  - Агент: `find({ email: req.body.email, password: req.body.password })` без проверки типа — тело `{"password": {"$ne": ""}}` пускает без пароля; `$where`, `$regex` из ввода.
  - Supabase: `.or(` или `.filter(` с шаблонной строкой — в `` .or(`name.ilike.%${q}%`) `` пользователь допишет свои условия через запятую.
  - `new RegExp(userInput)`, `re.compile(user_input)` — ещё и зависание сервера (ReDoS).
  - Staging: вход с телом `{"email":"<тестовая почта>","password":{"$ne":""}}` → 400.
- **Как исправить:** zod `z.string()` на каждое поле; `mongoose.set('sanitizeFilter', true)`; в Supabase — `.ilike()`, `.eq()` с одним значением вместо сборки строки `.or()`, а если `.or()` нужен — убрать из ввода запятые, точки и скобки; регулярки — `escape-string-regexp` (Node), `re.escape` (Python).
- **Источник:** ACS: exploiting-nosql-injection-vulnerabilities, exploiting-api-injection-vulnerabilities.

### В8 · Ввод не попадает в команды и `eval` · критично
- **Должно быть:** текст пользователя и ответ ИИ никогда не попадают в командную строку, `eval` и его аналоги.
- **Как проверить:**
  - Агент: Node — `exec(`, `execSync(` с шаблонной строкой, `spawn(..., { shell: true })`; Python — `os.system`, `os.popen`, `subprocess.run(..., shell=True)` с f-строкой.
  - Обёртки над ffmpeg, ImageMagick, yt-dlp, pandoc, git. Имя файла или ссылка, начинающиеся с `-`, — команда примет их за свой ключ.
  - `eval(`, `new Function(`, `vm.runInNewContext` (это не песочница), Python `eval`/`exec`.
  - Staging: `; sleep 5` и `$(sleep 5)` в имени файла или ссылке → ответ без задержки.
- **Как исправить:** `execFile` или `spawn('ffmpeg', ['-i', path])` массивом без оболочки; `subprocess.run(['ffmpeg', '-i', path])`; перед пользовательскими аргументами `--`; имя файла даёт сервер (Ф3); вместо `eval` — `JSON.parse`, `ast.literal_eval`.
- **Источник:** ACS: exploiting-api-injection-vulnerabilities, detecting-serverless-function-injection.

### В9 · Текст пользователя не становится шаблоном (SSTI) · критично
- **Должно быть:** текст пользователя передаётся в шаблон как значение, а не как сам шаблон. Иначе `{{ … }}` выполнится на сервере — вплоть до чтения `.env`.
- **Как проверить:**
  - Агент: Flask `render_template_string(` с f-строкой или склейкой; Jinja2 `Template(text).render()`, `env.from_string(text)`.
  - Node: `nunjucks.renderString(`, `ejs.render(userInput)`, `Handlebars.compile(userInput)`, `pug.render(`; пользовательские шаблоны писем и страниц.
  - Staging: имя `{{7*7}}` и `${7*7}` → показывается как есть, а не `49`.
- **Как исправить:** `render_template('page.html', name=text)`. Если пользователям нужны свои шаблоны — `jinja2.sandbox.SandboxedEnvironment` или движок без логики (Mustache, LiquidJS).
- **Источник:** ACS: exploiting-template-injection-vulnerabilities.

### В10 · Чужие данные не распаковываются через pickle и небезопасный YAML · критично
- **Должно быть:** данные от пользователя (файлы, куки, тело запроса, очередь, куда может писать клиент) читаются как JSON или безопасным загрузчиком.
- **Как проверить:** агент: `pickle.load`/`pickle.loads`, `joblib.load`, `jsonpickle.decode`, `yaml.load(` без `SafeLoader`, `torch.load(` на загруженных файлах; Node — пакет `node-serialize`; PHP — `unserialize(`.
- **Как исправить:** JSON; `yaml.safe_load`; `torch.load(path, weights_only=True)`; модели — в формате safetensors.
- **Источник:** ACS: exploiting-insecure-deserialization.

### В11 · XML разбирается без внешних сущностей (XXE) · высоко · если принимаешь XML, SVG, DOCX, XLSX или SAML
- **Должно быть:** парсер не подгружает внешние сущности и сеть, размер ограничен. XML встречается чаще, чем кажется: SVG — это XML, DOCX и XLSX — архивы с XML внутри; ещё RSS, выгрузки 1С (CommerceML), SAML и SOAP.
- **Как проверить:** агент: Python `xml.etree`, `xml.dom.minidom`, `lxml.etree.parse`/`fromstring` без `resolve_entities=False` на чужих файлах; Node `libxmljs` с `noent: true`.
- **Как исправить:** Python — `defusedxml` вместо стандартных модулей; `lxml` — `etree.XMLParser(resolve_entities=False, no_network=True)`; в любом парсере не включать подстановку внешних сущностей и DTD.
- **Источник:** ACS: testing-for-xxe-injection-vulnerabilities, testing-for-xml-injection-vulnerabilities, performing-soap-web-service-security-testing.

### В12 · Через `../` нельзя выйти из папки · критично
- **Должно быть:** когда сервер читает или отдаёт файл по имени из запроса, итоговый путь проверяется: он внутри разрешённой папки. При распаковке архивов — то же самое (zip slip).
- **Как проверить:**
  - Агент: Express `res.sendFile(path.join(dir, req.query.file))`, `fs.readFile(` или `createReadStream(` с вводом; Python `open(f"uploads/{name}")`, Flask `send_file(`, FastAPI `FileResponse(`.
  - Next.js `[...path]`, который читает диск; `adm-zip`, `unzipper`, `zipfile.extractall`, `tarfile.extractall` без проверки путей.
  - Staging: `?file=../../.env`, `..%2f..%2f.env` → 400 или 404.
- **Как исправить:**
  - Node: `const p = path.resolve(base, name); if (!p.startsWith(base + path.sep))` → 400.
  - Python: `werkzeug.utils.safe_join` или Flask `send_from_directory`; `tarfile` — `extractall(dir, filter='data')`; в zip путь каждого файла проверять так же.
  - Лучше хранить файлы под id из базы.
- **Источник:** ACS: performing-directory-traversal-testing; [Python: фильтры tarfile](https://docs.python.org/3/library/tarfile.html#tarfile-extraction-filter).

### В13 · Формы, которые шлют письма, не рассылают спам и фишинг от твоего имени · высоко
- **Должно быть:** в «обратной связи», «пригласить» и «поделиться»:
  - получатель один и проверен схемой (у формы контактов — ты сам);
  - текст — твой шаблон, без произвольного HTML и ссылок от пользователя;
  - в имени, теме и `Reply-To` нет `\r\n`; есть лимит писем в сутки.

  Иначе фишинг уходит с твоими SPF и DKIM, домен попадает в чёрные списки, письма сброса пароля перестают доходить.
- **Как проверить:** агент ищет `sendMail`, `nodemailer`, `resend.emails.send`, `smtplib`, `EmailMessage` и откуда берутся `to`, `from`, `subject`, `html`, `reply_to`. Staging: имя `Тест\r\nBcc: <вторая тестовая почта>` → лишнего получателя в письме нет.
- **Как исправить:** zod или pydantic с одним email и запретом `\r\n`; отправитель и получатель формы контактов — из настройки, почта посетителя — только в `Reply-To`; имя в шаблоне экранируется; лимит (Л1).
- **Источник:** ACS: testing-for-email-header-injection.

### В14 · Нет загрязнения прототипа в JavaScript · высоко · n/a без JavaScript на сервере
- **Должно быть:** JSON от пользователя не сливается глубоко в объекты без фильтра ключей `__proto__`, `constructor`, `prototype`. Иначе он меняет поведение всего приложения, вплоть до обхода проверок прав.
- **Как проверить:** агент ищет `_.merge`, `_.defaultsDeep`, `merge-deep`, `deepmerge`, свои `deepMerge` и `setByPath` на `req.body` и других данных из запроса.
- **Как исправить:** схема zod (`z.object` отбрасывает неизвестные ключи); отклонять эти три ключа; словари — `Map` или `Object.create(null)`; `lodash` — последней версии (Д1).
- **Источник:** ACS: exploiting-prototype-pollution-in-javascript.

### В15 · GraphQL закрыт от перебора и тяжёлых запросов · высоко · если есть GraphQL
- **Должно быть:**
  - На проде выключены описание схемы (интроспекция) и консоль (GraphiQL, Playground, Apollo Sandbox).
  - Есть лимиты глубины, сложности и числа алиасов. Иначе в одном запросе сотни попыток пароля или кода, и Л1 их не видит.
  - Права проверяются в каждом резолвере; у списков ограниченный `limit`; подсказки «Did you mean …» выключены.
- **Как проверить:**
  - Скрипт — строка `[В15]` (открытая интроспекция и консоль на `/graphql` и `/api/graphql`).
  - Агент: Apollo Server без явного `introspection: false` на проде; нет `graphql-depth-limit`, `graphql-query-complexity` или `@escape.tech/graphql-armor`; в Strawberry нет `QueryDepthLimiter`; резолверы без проверки `context.user`.
  - Staging: 50 алиасов `login(...)` в одном запросе → отказ; вложенность 15 уровней → отказ.
- **Как исправить:** `@escape.tech/graphql-armor` (глубина, алиасы, стоимость и подсказки одним пакетом); правило `NoSchemaIntrospectionCustomRule` из пакета `graphql`; Strawberry — `QueryDepthLimiter` и `MaxTokensLimiter`. Supabase `/graphql/v1` подчиняется RLS: открытая схема там — норма, защита — Б1.
- **Источник:** ACS: performing-graphql-security-assessment, performing-graphql-introspection-attack, performing-graphql-depth-limit-attack; [Strawberry: расширения](https://strawberry.rocks/docs/extensions).
