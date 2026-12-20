"""BeSecurity · check_site.py — пассивная проверка защиты СВОЕГО живого сайта.

Смотрит, что сайт отдаёт на самом деле, а не что написано в коде. Только GET и HEAD, ничего не меняет
и не атакует. Запускай только на своих доменах: после каждой выкладки, где менялись заголовки или адреса.

    python check_site.py example.com                 # один домен
    python check_site.py example.com app.example.com # несколько доменов
    python check_site.py example.com --short         # только проблемы, прогресс и итог (экономит токены агента)
    python check_site.py app.example.com --miniapp   # сайт — Telegram Mini App (правила фрейма другие)
    python check_site.py example.com --api /api/me   # ещё адрес своего API для проверки CORS (до 3 раз)
    python check_site.py http://localhost:8000       # своё приложение, запущенное локально (до выкладки)
    python check_site.py example.com --no-dns        # без запросов к DNS через HTTPS и RDAP (ДП1–ДП6, А9, часть З10)

В Windows, если команды python нет: py check_site.py example.com
Кодировку и буфер скрипт настраивает сам: PYTHONIOENCODING и python -u не нужны, строки видны сразу,
даже если вывод перенаправлен в файл.

Один домен — до 150 с (--max-time). Агенту: запускай по одному домену на команду и с таймаутом команды
10 минут (в Claude Code — timeout 600000) или в фоне: стандартные 2 минуты терминала проверку оборвут.

Что проверяет (✓ — в порядке, ! — посмотреть, ✗ — дыра, ? — не проверено, · — для сведения, в итог не идёт),
в скобках — пункт чек-листа:
  [З9] сертификат HTTPS: до конца ≤7 дней — ✗, ≤21 дня — !, иначе ✓ с датой; истёк, выдан не на этот домен,
       самоподписанный — ✗. TLS 1.0/1.1 скрипт НЕ проверяет: OpenSSL современного компьютера сам их не умеет,
       и «выключены» было бы ложным ответом — версии протокола смотри в SSL Labs
  [З1] http → 301/308 на https; заголовок HSTS с max-age не меньше полугода (15768000 с, как у MDN Observatory)
  [З2] X-Content-Type-Options: nosniff; защита от встраивания во фрейм; Referrer-Policy
       Обычный сайт: CSP frame-ancestors или X-Frame-Options.
       --miniapp: нужен CSP frame-ancestors с https://web.telegram.org и НЕТ X-Frame-Options —
       иначе Mini App в Telegram Web откроется пустым окном.
  [З3] CSP главной: есть script-src (или default-src), нет голого 'unsafe-inline'.
       script-src только в Content-Security-Policy-Report-Only — «закрыто частично»: режим наблюдения, не блокирует
  Главная перенаправляет на другой домен (www → голый домен) — заголовки не оцениваются, смотри тот домен.
  Главная закрыта паролем (401, 403) — заголовки не оценить, это «?», а не дыра (для staging так и надо).
  [З4] куки, которые главная ставит без входа: Secure и SameSite (куку входа агент смотрит по коду)
  [З7] (по желанию) сервер не называет себя: Server, X-Powered-By
  [А1] /.env, /.env.local, /.env.production, /config/.env, /web/.env, /backend/.env не отдаются
  [А2] /.git/config, /.git/HEAD, /.gitmodules не отдаются
  [А3] бэкапы в корне: /backup.zip, /backup.tar.gz, /backup.sql, /db.sql, /dump.sql, /database.sql,
       /site.zip, /www.zip, /<имя-домена>.zip
  [А4] случайный адрес с точкой (/.besecurity-…) не доходит до приложения: 404, 403 или обрыв
  [А5] документация API закрыта: /docs, /openapi.json, /swagger, /swagger.json, /api-docs
  [В5] отладка в бою: страница ошибки на несуществующем адресе без трассировки (Django DEBUG, Werkzeug, Laravel,
       Symfony, Rails), не отдаются /console (Werkzeug), /_ignition/health-check, /actuator/env, /telescope/requests,
       /server-status, /phpinfo.php; главная не собрана в режиме разработки (next dev, Vite). Локально — «!», не ✗
  [В15] GraphQL: GET /graphql и /api/graphql с ?query={__schema{types{name}}} — схема открыта или консоль — «!»
  [А6] карты исходников (.js.map) до 5 своих скриптов главной не лежат в открытую
  [К4] в коде главной и этих 5 скриптах нет секретных ключей (sk_live_, sk-ant-, sb_secret_, service_role…)
  [З10] чужие скрипты и стили главной: список хостов; домен не существует в DNS (NXDOMAIN) — ✗ «домен можно купить»;
       известный вредоносный (polyfill.io и его сеть) — ✗; с общего CDN (jsdelivr, unpkg, cdnjs…) без integrity
       или по http на HTTPS-странице — «!»; поддомен исчез при живом домене — «!»
  [З6] CORS: запрос с Origin: https://evil.example к главной, /api/ и адресам из --api
  [З8] ответ с кукой пришёл из кэша CDN (cf-cache-status, x-cache, x-vercel-cache: HIT или Age > 0) — ✗;
       кука вместе с Cache-Control: public или s-maxage — «!»; на боевом домене ещё два GET на случайный
       …/check.css: HTML с такого адреса попал в кэш — «!» (обман кэша, /account/x.css)
  [А10] GET главной с чужим именем в Host (…invalid) и по голому IP: отдаётся сам сайт или чужое имя попало
       в ответ — «!» (нет default_server с return 444). Локально не проверяется
  [А8] /.well-known/security.txt со строками Contact: и Expires: (RFC 9116), срок не истёк
  [—]  переход www ↔ голый домен (не защита, просто один адрес вместо двух; только для домена второго уровня)
  Домен второго уровня (app.example.com → example.com; example.co.uk — целиком), через DNS по HTTPS и RDAP:
  [ДП1] SPF: две записи или +all — ✗, ?all или нет all — «!», нет SPF при MX — «!»; DMARC: нет — ✗, p=none — «!»
  [ДП2] у домена нет MX и SPF ничего не разрешает: нужны v=spf1 -all и DMARC p=reject, иначе «!»
  [ДП5] CAA: есть — ✓ со списком центров; нет — «·» (по желанию: неверная CAA ломает продление сертификата)
  [ДП6] срок домена по RDAP: ≤7 дней — ✗, ≤30 — «!»; нет client transfer prohibited — «!» (включи запрет
       переноса); у зоны нет RDAP (.ru, .рф, .de, .io…) — «?», смотри в кабинете регистратора
  [А9] висячие CNAME у известных скрипту поддоменов: www и поддомены этого домена из ссылок главной (до 8).
       Цель CNAME не существует (NXDOMAIN) — ✗; CNAME на GitHub Pages, Heroku, S3, Azure и др. и в ответе заглушка
       «проекта нет» — ✗ (у Netlify, Vercel, Shopify, Webflow — «!»). Остальные поддомены скрипт не ищет

DNS через HTTPS (DoH, JSON): по умолчанию https://cloudflare-dns.com/dns-query с Accept: application/dns-json;
другой сервер — --doh URL или переменная BESECURITY_DOH (например https://dns.google/resolve — формат тот же).
RDAP: https://rdap.org/domain/<домен> — он перенаправляет на сервер реестра зоны, скрипт проходит переход сам
(до 3 раз, только на https); другой адрес — --rdap URL или BESECURITY_RDAP. Эти сервисы видят имя домена;
не хочешь — --no-dns. Их сбой — «?» у своего пункта и НЕ идёт в счёт «3 запроса подряд без ответа» сайта.
Если сайт перестал отвечать, шаги DNS и RDAP всё равно выполняются: они от сайта не зависят
(истёкший домен — частая причина, почему сайт не открылся).

Локально (http://localhost:ПОРТ, http://127.0.0.1:ПОРТ): те же шаги, кроме HSTS, перехода с http, www,
сертификата (З9), чужого Host (А10), обмана кэша (З8), почты, CAA, срока домена и CNAME (ДП1–ДП6, А9) —
их видно только на боевом домене. Так правку заголовков можно сверить до выкладки. Чужие скрипты (З10) и
локально проверяются через DoH: HTML главной тот же, что в бою.

Сколько запросов: к сайту — до ~60 на домен (+1 TLS-соединение), пауза 0,3 с перед каждым; к DNS через HTTPS
и RDAP — обычно 10–20, не больше ~35 (почта и CAA — 4, RDAP — 1–2, CNAME — до 8, домены чужих скриптов — до 10
и по одному уточнению на несуществующий), к поддоменам с подозрительным CNAME — до 8 GET. Независимые запросы одного шага (служебные файлы, бэкапы, отладка,
GraphQL, свои скрипты, CORS, DNS) идут до 4 одновременно (--workers, 1 — строго по одному, как раньше); вывод
от этого не меняется: строки печатаются в том же порядке, а «подряд без ответа» считается в порядке списка адресов.
Таймаут одного запроса — 8 с (--timeout), повтор — один и только если ответа не было; к DoH, RDAP и поддоменам —
один заход и не больше 6 с. На домен — не больше 150 с (--max-time); 3 запроса к сайту подряд без ответа —
остаток шагов сайта пропускается. Что не успели проверить, печатается строкой «?» со списком пунктов, и каждый
непроверенный пункт считается в итоге отдельным «?».
Перед каждым шагом печатается «· [N/18] …» — видно, что скрипт работает (и с --short тоже).

Чего скрипт НЕ проверяет: куку входа после входа (З4 — по коду), правила базы (Б1–Б5), атаки (этап 2),
TLS 1.0/1.1 (SSL Labs), DKIM (селекторы у сервисов разные — по письму), поддомены, которых нет на главной.

Код выхода: 0 — всё проверено, ✗ нет; 1 — есть ✗ (это находки на сайте, а не поломка скрипта);
2 — не указан домен; 3 — ✗ нет, но проверка домена прервана: часть пунктов не проверена («?»).
Нужен Python 3.10+, без сторонних библиотек.
"""
import argparse
import json
import math
import os
import random
import re
import socket
import ssl
import string
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import quote, urljoin, urlsplit

# Windows console and redirected output are not UTF-8 by default: ✓, ═ and Cyrillic break.
# line_buffering: each line is flushed at once, even to a file or another process, so progress is visible.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except (AttributeError, ValueError):
        pass

UA = "besecurity-check/1.1 (own-site passive check)"
EVIL = "https://evil.example"
totals = {"✓": 0, "!": 0, "✗": 0, "?": 0}
SHORT = False
TIMEOUT = 8.0
MAX_TIME = 150.0
WORKERS = 4                  # how many independent requests of a step run at the same time (--workers)
requests_made = 0
_count_lock = threading.Lock()
interrupted = False          # the check of at least one domain was interrupted -> exit code 3 if there is no ✗
ALL_DOMAINS: list[str] = []  # all domains from the command: moving to them is «в области»
HSTS_MIN = 15768000          # half a year, the MDN HTTP Observatory threshold
REDIRECTS = (301, 302, 303, 307, 308)
LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]", "::1")

# Third-party services: DNS over HTTPS (JSON) and RDAP. Their failure is «?» and does not count toward the site's «подряд без ответа».
DOH_DEFAULT = "https://cloudflare-dns.com/dns-query"
RDAP_DEFAULT = "https://rdap.org"
DOH = DOH_DEFAULT
RDAP = RDAP_DEFAULT
NO_DNS = False               # --no-dns: neither DoH nor RDAP
EXT_TIMEOUT = 6.0            # cap on the timeout for DoH, RDAP and subdomains (if --timeout is smaller, it is used)
ext_made = 0                 # requests to DoH and RDAP
_doh_cache: dict = {}
_done: set = set()           # (step, second-level domain): several addresses of one domain in the command - once

# Platform domains: for x.vercel.app the mail, CAA and domain expiry belong to the platform, not to the site owner.
PLATFORM_SUFFIXES = (
    "vercel.app", "netlify.app", "github.io", "gitlab.io", "pages.dev", "workers.dev", "herokuapp.com",
    "onrender.com", "fly.dev", "web.app", "firebaseapp.com", "railway.app", "replit.app", "repl.co", "glitch.me",
    "surge.sh", "azurewebsites.net", "appspot.com", "cloudfront.net", "amplifyapp.com", "ngrok.io", "ngrok-free.app",
    "ngrok.app", "trycloudflare.com", "lovable.app", "deno.dev", "supabase.co", "bitbucket.io", "webflow.io",
    "framer.app", "framer.website", "notion.site", "tilda.ws", "wixsite.com", "myshopify.com", "blogspot.com",
    "wordpress.com", "carrd.co", "pythonanywhere.com",
)
# Two-label zones where the second-level domain is three labels (example.co.uk). No public suffix list -
# only the common ones; an unknown zone is treated as one label.
MULTI_SUFFIXES = frozenset((
    "co.uk", "org.uk", "me.uk", "ac.uk", "gov.uk", "com.au", "net.au", "org.au", "co.nz", "co.jp", "ne.jp", "or.jp",
    "co.kr", "com.br", "com.cn", "com.hk", "com.tw", "com.sg", "com.my", "com.tr", "com.mx", "com.ar", "co.in",
    "co.il", "co.za", "com.ua", "kiev.ua", "org.ua", "in.ua", "pp.ua", "com.ru", "net.ru", "org.ru", "pp.ru",
    "msk.ru", "spb.ru", "com.kz", "org.kz", "com.by", "co.id", "com.vn", "com.pl", "co.th", "com.ph", "com.pk",
))
# Shared CDNs: any npm package loads from them - without integrity (SRI) a file swap runs for all visitors.
PUBLIC_CDN = ("cdn.jsdelivr.net", "fastly.jsdelivr.net", "gcore.jsdelivr.net", "unpkg.com", "cdnjs.cloudflare.com",
              "ajax.googleapis.com", "code.jquery.com", "stackpath.bootstrapcdn.com", "maxcdn.bootstrapcdn.com",
              "cdn.skypack.dev", "esm.sh", "ga.jspm.io", "cdn.statically.io")
# Domains through which malicious code was served (polyfill.io and related ones, 2024).
BAD_SCRIPT_HOSTS = ("polyfill.io", "polyfill.com", "polyfillcache.com", "bootcdn.net", "bootcss.com",
                    "staticfile.net", "staticfile.org")
# Subdomain takeover (А9): CNAME target -> a «project does not exist» stub. Per can-i-take-over-xyz: Vulnerable -> ✗, Edge case -> !.
TAKEOVER = (
    (("github.io",), ("There isn't a GitHub Pages site here",), "✗", "GitHub Pages"),
    (("herokuapp.com", "herokudns.com", "herokussl.com"), ("no-such-app", "No such app"), "✗", "Heroku"),
    (("s3.amazonaws.com", "amazonaws.com"), ("NoSuchBucket", "The specified bucket does not exist"), "✗", "AWS S3"),
    (("azurewebsites.net", "cloudapp.net", "cloudapp.azure.com", "trafficmanager.net", "blob.core.windows.net",
      "azureedge.net"), ("404 Web Site not found",), "✗", "Azure"),
    (("bitbucket.io",), ("Repository not found",), "✗", "Bitbucket"),
    (("surge.sh",), ("project not found",), "✗", "Surge"),
    (("pantheonsite.io",), ("The gods are wise, but do not know of the site which you seek",), "✗", "Pantheon"),
    (("ghost.io",), ("Failed to resolve DNS path for this host",), "✗", "Ghost"),
    (("readme.io",), ("Project doesnt exist... yet!",), "✗", "ReadMe"),
    (("wordpress.com",), ("Do you want to register",), "✗", "WordPress.com"),
    (("netlify.app", "netlify.com"), ("Not Found - Request ID",), "!", "Netlify"),
    (("vercel.app", "vercel-dns.com", "now.sh"), ("DEPLOYMENT_NOT_FOUND", "The deployment could not be found"),
     "!", "Vercel"),
    (("myshopify.com",), ("Sorry, this shop is currently unavailable",), "!", "Shopify"),
    (("webflow.io", "proxy-ssl.webflow.com"), ("The page you are looking for doesn't exist or has been moved",),
     "!", "Webflow"),
    (("pages.dev",), (), "✗", "Cloudflare Pages"),  # for Pages a dangling record is visible only by NXDOMAIN
)
# Debug in production (В5): path -> (what it is, content marker). A 200 response alone means nothing (SPA).
DEBUG_PATHS = (
    ("/console", "консоль Werkzeug — выполнение кода на сервере",
     lambda b: "werkzeug" in b.lower() and "console" in b.lower()),
    ("/_ignition/health-check", "Laravel Ignition (CVE-2021-3129)", lambda b: '"can_execute_commands"' in b),
    ("/actuator/env", "Spring Boot Actuator: переменные окружения",
     lambda b: '"propertySources"' in b or '"activeProfiles"' in b),
    ("/telescope/requests", "Laravel Telescope: запросы и данные пользователей",
     lambda b: re.search(r"<title>[^<]*Telescope", b, re.I) is not None),
    ("/server-status", "Apache server-status: адреса и запросы посетителей",
     lambda b: "apache server status for" in b.lower()),
    ("/phpinfo.php", "phpinfo(): настройки и переменные окружения",
     lambda b: "phpinfo()" in b and "php version" in b.lower()),
)
# Signatures of a debug error page - looked for in the response to a nonexistent address.
DEBUG_PAGE = (
    ("Django DEBUG = True", re.compile(r"You're seeing this error because you have <code>DEBUG = True</code>|"
                                       r"Using the URLconf defined in")),
    ("Werkzeug/Flask", re.compile(r"Werkzeug Debugger|Traceback \(most recent call last\)")),
    ("Laravel", re.compile(r"Whoops! There was an error|Illuminate\\(?:Routing|Foundation|Database)\\")),
    ("Symfony", re.compile(r"Symfony Exception|symfony/error-handler|sf-toolbar")),
    ("Rails", re.compile(r"Routing Error</h1>|Rails\.root:")),
    ("ASP.NET", re.compile(r"Server Error in '/[^']*' Application")),
    ("стек Node.js", re.compile(r"at [\w.<>$]+ \((?:/|[A-Za-z]:\\)[^)]*node_modules")),
    ("ошибка SQL", re.compile(r"SQLSTATE\[")),
)
# The home page was built in development mode.
HOME_DEV = (
    ("next dev", re.compile(r'"buildId"\s*:\s*"development"|/_next/static/development/')),
    ("Vite dev-сервер", re.compile(r"/@vite/client")),
    ("Django Debug Toolbar", re.compile(r'id="djDebug"')),
)
GQL_PATHS = ("/graphql", "/api/graphql")
GQL_QUERY = "?query=" + quote("{__schema{types{name}}}", safe="")
CACHE_HDRS = ("cf-cache-status", "x-cache", "x-vercel-cache", "x-nextjs-cache", "x-cache-status", "x-proxy-cache",
              "cdn-cache-status")
CACHE_HIT = re.compile(r"\b(?:hit|stale|updating|revalidated|prerender)\b", re.I)

# Secret keys that do not belong in the browser (К4). Public ones - Supabase anon and sb_publishable_, Firebase apiKey,
# Stripe pk_ - are not searched: they are visible by design.
SECRET_JS = [
    ("Stripe/Paddle секрет", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{20,}")),
    ("Anthropic", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI", re.compile(r"\bsk-proj-[A-Za-z0-9_-]{32,}")),
    ("Supabase secret", re.compile(r"\bsb_secret_[A-Za-z0-9_-]{20,}")),
    ("Supabase service_role", re.compile(r"\beyJhbGciOi[A-Za-z0-9_-]*\.eyJ[A-Za-z0-9_-]*cm9sZSI6InNlcnZpY2Vfcm9sZS"
                                         r"[A-Za-z0-9_-]*\.[A-Za-z0-9_-]+")),
    ("Groq", re.compile(r"\bgsk_[A-Za-z0-9]{40,}")),
    ("GitHub", re.compile(r"\b(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{40,}")),
    ("AWS ключ", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Telegram бот", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b")),
    ("закрытый ключ", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("вебхук-секрет", re.compile(r"\bwhsec_[A-Za-z0-9+/]{20,}")),
    ("строка базы с паролем", re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^\s:/@\"']+:"
                                         r"[^\s@/\"']{6,}@")),
]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_open = urllib.request.build_opener(_NoRedirect).open
# Without certificate verification - only where a certificate cannot fit anyway: a bare IP (А10) and a stub
# on a subdomain with a foreign CNAME (А9). We do not trust the content of these responses, we only look for markers in it.
_INSECURE = ssl.create_default_context()
_INSECURE.check_hostname = False
_INSECURE.verify_mode = ssl.CERT_NONE
_open_insecure = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=_INSECURE)).open


class Stop(Exception):
    """Вышло время на домен или сайт перестал отвечать — оставшиеся шаги не проверяем."""


class Domain:
    def __init__(self, scheme: str = "https") -> None:
        self.deadline = time.monotonic() + MAX_TIME
        self.silent_in_row = 0
        self.scheme = scheme  # http - only for your own app on localhost


DOM: Domain | None = None


def u(d: str, path: str = "/") -> str:
    """Адрес на проверяемом домене: https://домен/путь (локально — http://localhost:порт/путь)."""
    return f"{DOM.scheme if DOM else 'https'}://{d}{path}"


def host_of(d: str) -> str:
    return (urlsplit(f"//{d}").hostname or d).lower()


def is_local(d: str) -> bool:
    return host_of(d) in LOCAL_HOSTS or d.startswith("[::1]")


def local_run(d: str) -> bool:
    """Своё приложение на localhost по http: боевых настроек (сертификат, прокси, CDN, DNS) здесь нет."""
    return bool(DOM and DOM.scheme == "http") or is_local(d)


def is_ip(host: str) -> bool:
    return ":" in host or re.fullmatch(r"[\d.]+", host) is not None


def to_ascii(name: str) -> str:
    """Кириллический домен (сайт.рф) → punycode для DNS и RDAP."""
    try:
        return name.encode("idna").decode("ascii")
    except UnicodeError:
        return name


def under(host: str, suffixes) -> str:
    """Суффикс из списка, под которым лежит host (сам домен или его поддомен), иначе ""."""
    return next((s for s in suffixes if host == s or host.endswith("." + s)), "")


def registrable(host: str) -> str:
    """Домен второго уровня: app.example.com → example.com, shop.example.co.uk → example.co.uk.
    "" — IP, localhost, одна метка или адрес на домене платформы (x.vercel.app)."""
    host = host.rstrip(".").lower()
    if is_ip(host) or host in LOCAL_HOSTS or under(host, PLATFORM_SUFFIXES):
        return ""
    labels = host.split(".")
    n = 3 if ".".join(labels[-2:]) in MULTI_SUFFIXES else 2
    return ".".join(labels[-n:]) if len(labels) >= n else ""


def _read(r, limit: int, until: float) -> bytes:
    """Читает тело кусками: сервер, который отдаёт ответ по капле, не повесит скрипт."""
    chunks, size = [], 0
    while size < limit:
        if time.monotonic() > until:
            raise TimeoutError("тело ответа читается дольше таймаута")
        chunk = r.read(min(65536, limit - size))
        if not chunk:
            break
        chunks.append(chunk)
        size += len(chunk)
    return b"".join(chunks)


def _headers(h) -> dict:
    out = {k.lower(): v for k, v in (h or {}).items()}
    out["set-cookie-all"] = (h.get_all("Set-Cookie") if h is not None else None) or []  # dict merges repeats
    return out


def _close(resp) -> None:
    """Ответ 4xx/5xx (HTTPError) — тоже открытое соединение: закрываем сразу, а не когда соберёт мусорщик."""
    try:
        resp.close()
    except Exception:
        pass


def _check_deadline() -> None:
    if DOM and time.monotonic() > DOM.deadline:
        raise Stop(f"вышло время на домен ({MAX_TIME:.0f} с, флаг --max-time)")


def _request(url: str, method: str = "GET", tries: int = 2, limit: int = 200_000, headers: dict | None = None,
             abort: threading.Event | None = None, err_body: bool = False,
             insecure: bool = False) -> tuple[int, dict, str] | None:
    """Сам запрос с повтором, без счёта «подряд без ответа» (его ведёт _count в главном потоке).
    Может идти в потоке. None — запрос отменён (abort): его результат уже никому не нужен.
    err_body — читать тело и у ответов 4xx/5xx (отладочная страница 404, ошибка GraphQL 400)."""
    global requests_made
    err = ""
    for attempt in range(tries):
        _check_deadline()
        if abort is not None and abort.is_set():
            return None
        time.sleep(0.3 if attempt == 0 else 1.0)  # gentle to your own server
        with _count_lock:
            requests_made += 1
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, **(headers or {})})
        try:
            with (_open_insecure if insecure else _open)(req, timeout=TIMEOUT) as r:
                body = _read(r, limit, time.monotonic() + TIMEOUT * 2) if method == "GET" else b""
                return r.status, _headers(r.headers), body.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            body = b""
            try:
                if err_body and method == "GET":
                    body = _read(e, limit, time.monotonic() + TIMEOUT * 2)
            except Exception:
                body = b""
            finally:
                _close(e)
            return e.code, _headers(e.headers), body.decode("utf-8", "replace")
        except Exception as e:  # network, TLS, timeout
            err = str(e) or e.__class__.__name__
    return 0, {}, err


def _count(code: int, quiet_ok: bool) -> None:
    """Счёт запросов подряд без ответа; на третьем — Stop. Только в главном потоке и в порядке списка адресов."""
    if not DOM:
        return
    if code:
        DOM.silent_in_row = 0
    elif not quiet_ok:
        DOM.silent_in_row += 1
        if DOM.silent_in_row >= 3:
            raise Stop("3 запроса подряд без ответа — сайт не отвечает или режет частые запросы")


def fetch(url: str, method: str = "GET", tries: int = 2, limit: int = 200_000, headers: dict | None = None,
          quiet_ok: bool = False, err_body: bool = False, insecure: bool = False) -> tuple[int, dict, str]:
    """Код 0 — нет ответа (сеть, TLS, таймаут). Переходы не выполняем: смотрим сам ответ.
    quiet_ok — молчание здесь нормально (закрытый порт 80, обрыв на /.адрес) и не значит «сайт лёг»."""
    res = _request(url, method, tries, limit, headers, err_body=err_body, insecure=insecure)
    _count(res[0], quiet_ok)
    return res


def ext_request(url: str, headers: dict | None = None, limit: int = 200_000, insecure: bool = False,
                site: bool = False) -> tuple[int, dict, str]:
    """Запрос не к проверяемому адресу: DoH, RDAP (site=False) или свой поддомен из А9 (site=True).
    Один заход, таймаут не больше EXT_TIMEOUT, тело читается и у 4xx/5xx. Молчание НЕ идёт в счёт
    «3 запроса подряд без ответа» проверяемого домена: сбой чужого сервиса — не повод бросать сайт."""
    global ext_made, requests_made
    _check_deadline()
    time.sleep(0.1)
    with _count_lock:
        if site:
            requests_made += 1
        else:
            ext_made += 1
    t = min(TIMEOUT, EXT_TIMEOUT)
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with (_open_insecure if insecure else _open)(req, timeout=t) as r:
            return r.status, _headers(r.headers), _read(r, limit, time.monotonic() + t * 2).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            body = _read(e, limit, time.monotonic() + t * 2).decode("utf-8", "replace")
        except Exception:
            body = ""
        finally:
            _close(e)
        return e.code, _headers(e.headers), body
    except Exception as e:  # network, TLS, timeout
        return 0, {}, str(e) or e.__class__.__name__


def ext_all(fn, items: list) -> list:
    """fn(x) для каждого x — до WORKERS одновременно, ответы в порядке items (вывод не зависит от --workers)."""
    if WORKERS <= 1 or len(items) <= 1:
        return [fn(x) for x in items]
    with ThreadPoolExecutor(max_workers=min(WORKERS, len(items))) as pool:
        return list(pool.map(fn, items))


# ─── DNS over HTTPS and RDAP ──────────────────────────────────────────────────

def doh(name: str, rtype: str) -> tuple[int | None, list[tuple[int, str]], str]:
    """DNS-запрос через HTTPS (JSON, формат Cloudflare и Google). → (Status, [(тип, data)], ошибка).
    Типы в ответе — числа: A 1, NS 2, CNAME 5, MX 15, TXT 16, AAAA 28, CAA 257.
    Status 0 — ответ есть (может быть пустым), 3 — имени нет (NXDOMAIN), 2 — ошибка DNS (SERVFAIL);
    None — сам DoH не ответил. Повторный вопрос в этом прогоне берётся из памяти."""
    key = (name.lower(), rtype)
    with _count_lock:
        if key in _doh_cache:
            return _doh_cache[key]
    sep = "&" if "?" in DOH else "?"
    c, _, body = ext_request(f"{DOH}{sep}name={quote(to_ascii(name), safe='')}&type={rtype}",
                             {"Accept": "application/dns-json"}, limit=100_000)
    if c != 200:
        res = (None, [], f"код {c}" if c else body[:80])
    else:
        try:
            j = json.loads(body)
            res = (int(j["Status"]), [(int(a.get("type", 0)), str(a.get("data", ""))) for a in j.get("Answer") or []], "")
        except (ValueError, KeyError, TypeError, AttributeError):
            res = (None, [], "ответ DoH не в формате JSON")
    with _count_lock:
        _doh_cache[key] = res
    return res


def txt_value(data: str) -> str:
    """TXT из DoH: Cloudflare отдаёт куски в кавычках ("v=spf1 …" "… -all"), Google — без кавычек."""
    data = data.strip()
    if not data.startswith('"'):
        return data
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', data)
    return "".join(re.sub(r"\\(.)", r"\1", p) for p in parts)


def caa_value(data: str) -> tuple[str, str]:
    """CAA → (тег, значение): «0 issue "letsencrypt.org"» или общий вид RFC 3597 «\\# 22 00 05 69 73…»."""
    m = re.match(r'\s*\d+\s+([A-Za-z0-9]+)\s+"?([^"]*)"?\s*$', data)
    if m:
        return m.group(1).lower(), m.group(2).strip()
    m = re.match(r"\s*\\#\s+\d+\s+([0-9a-fA-F\s]+)$", data)
    if m:
        try:
            raw = bytes.fromhex(re.sub(r"\s", "", m.group(1)))
            n = raw[1]
            return raw[2:2 + n].decode("ascii", "replace").lower(), raw[2 + n:].decode("utf-8", "replace").strip()
        except (ValueError, IndexError):
            pass
    return "", data


def _same_local(a: str, b: str) -> bool:
    return is_local(urlsplit(a).netloc) and is_local(urlsplit(b).netloc)


def rdap_domain(name: str) -> tuple[str, dict | str]:
    """RDAP домена. → ("ok", JSON) | ("none", "") — у зоны нет RDAP или реестр не знает домен (404) |
    ("err", причина). rdap.org отвечает переадресацией на сервер реестра; opener переходы не выполняет,
    поэтому проходим их здесь: до 3 раз и только на https (http — лишь между локальными адресами тестов)."""
    url = f"{RDAP.rstrip('/')}/domain/{quote(to_ascii(name), safe='')}"
    c, h, body = 0, {}, ""
    for _ in range(4):
        c, h, body = ext_request(url, {"Accept": "application/rdap+json, application/json"}, limit=500_000)
        if c not in REDIRECTS:
            break
        nxt = urljoin(url, h.get("location", ""))
        if not (nxt.startswith("https://") or _same_local(nxt, url)):
            return "err", f"переход на {nxt[:80]} — не https, не иду"
        url = nxt
    else:
        return "err", "слишком много переходов"
    if c == 404:
        return "none", ""
    if c != 200:
        return "err", f"код {c}" if c else body[:80]
    try:
        data = json.loads(body)
        return ("ok", data) if isinstance(data, dict) else ("err", "ответ RDAP не объект JSON")
    except ValueError:
        return "err", "ответ RDAP не в формате JSON"


def parse_day(raw: str) -> datetime | None:
    """Дата из RDAP (2028-09-14T04:00:00Z, с долями секунды или без времени) → UTC."""
    m = re.match(r"\s*(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d))?)?", raw or "")
    if not m:
        return None
    try:
        return datetime(*(int(x or 0) for x in m.groups()), tzinfo=timezone.utc)
    except ValueError:
        return None


def days_left(when: datetime, now: datetime | None = None) -> int:
    return math.floor((when - (now or datetime.now(timezone.utc))).total_seconds() / 86400)


def dns_domain(d: str, what: str) -> str:
    """Домен второго уровня для шагов DNS и RDAP или "" (тогда уже напечатано, почему шаг пропущен)."""
    host = host_of(d)
    plat = under(host, PLATFORM_SUFFIXES)
    reason = ("--no-dns: запросы к DNS через HTTPS и RDAP выключены" if NO_DNS
              else "локально" if local_run(d)
              else "адрес — IP, у него нет записей домена" if is_ip(host)
              else f"адрес на домене платформы {plat}: это записи платформы, а не твои" if plat
              else "" if registrable(host) else "не понял, какой у адреса домен второго уровня")
    if reason:
        note(f"{reason} — {what}")
        return ""
    return registrable(host)


def once(step: str, reg: str) -> bool:
    """True — этот домен второго уровня этим шагом ещё не проверяли (несколько адресов одного домена в команде)."""
    if (step, reg) in _done:
        note(f"{reg} уже проверен выше")
        return False
    _done.add((step, reg))
    return True


def fetch_all(reqs: list[dict]):
    """Независимые запросы одного шага: до WORKERS одновременно. reqs — аргументы fetch для каждого запроса
    ({"url": …, "method": "HEAD", "tries": 1, "limit": …, "headers": …}, без quiet_ok).
    Ответы отдаются строго в порядке reqs, счёт «подряд без ответа» и Stop — тоже по этому порядку, поэтому
    вывод и место прерывания такие же, как при запросах по одному (--workers 1), кто бы ни ответил первым.
    После Stop недошедшие запросы отменяются. В zip ставь fetch_all первым: тогда пул закрывается сразу."""
    if WORKERS <= 1 or len(reqs) <= 1:
        for r in reqs:
            yield fetch(**r)
        return
    abort = threading.Event()
    pool = ThreadPoolExecutor(max_workers=min(WORKERS, len(reqs)))
    try:
        futures = [pool.submit(_request, abort=abort, **r) for r in reqs]
        for fut in futures:
            res = fut.result()  # Stop from a thread (the per-domain time ran out) is raised here, in list order
            _count(res[0], False)
            yield res
    finally:
        abort.set()
        pool.shutdown(wait=True, cancel_futures=True)


def mark(sign: str, item: str, text: str) -> None:
    totals[sign] += 1
    if not SHORT or sign != "✓":
        print(f"  {sign} [{item}] {text}")


def note(text: str) -> None:
    if not SHORT:
        print(f"      {text}")


def info(item: str, text: str) -> None:
    """«·» — для сведения: пункт посмотрен, проблемы нет, но и «✓» ставить не за что. В итог не идёт."""
    if not SHORT:
        print(f"  · [{item}] {text}")


def mask(s: str) -> str:
    # Set rule: type and first 4 characters.
    return s[:2] + "…" if len(s) <= 10 else s[:4] + "…(" + str(len(s)) + " зн.)"


# ─── steps ────────────────────────────────────────────────────────────────────

def check_frame(h: dict, miniapp: bool) -> None:
    csp = h.get("content-security-policy", "")
    xfo = h.get("x-frame-options", "")
    fa = re.search(r"frame-ancestors([^;]*)", csp, re.I)
    fa_val = fa.group(1).strip() if fa else ""
    if miniapp:
        if xfo:
            mark("✗", "З2", f"X-Frame-Options: {xfo} — Mini App в Telegram Web откроется пустым. Убери этот заголовок, "
                             "оставь CSP frame-ancestors https://web.telegram.org (пункт ТГ7)")
        elif fa and "'none'" in fa_val:
            mark("✗", "З2", "CSP frame-ancestors 'none' — Mini App в Telegram Web откроется пустым (пункт ТГ7)")
        elif fa and "web.telegram.org" in fa_val:
            mark("✓", "З2", f"фрейм: frame-ancestors {fa_val} — Telegram Web пустит, чужие сайты нет")
        elif fa:
            mark("!", "З2", f"frame-ancestors {fa_val} — нет https://web.telegram.org, проверь Mini App в Telegram Web")
        else:
            mark("!", "З2", "нет CSP frame-ancestors — Mini App работает, но встроить его может любой сайт. "
                             "Добавь frame-ancestors https://web.telegram.org (пункт ТГ7)")
        return
    if fa or xfo:
        what = f"CSP frame-ancestors {fa_val}" if fa else f"X-Frame-Options: {xfo}"
        mark("✓", "З2", f"защита от встраивания: {what}")
        if xfo or "'none'" in fa_val:
            note("если это Telegram Mini App — такой заголовок сломает его в Telegram Web; запусти с --miniapp")
    else:
        mark("✗", "З2", "защиты от встраивания нет: ни CSP frame-ancestors, ни X-Frame-Options")


def script_src(csp: str):
    return (re.search(r"(?:^|;)\s*script-src\s([^;]*)", csp, re.I)
            or re.search(r"(?:^|;)\s*default-src\s([^;]*)", csp, re.I))


def check_csp(h: dict) -> None:
    csp = h.get("content-security-policy", "")
    src = script_src(csp)
    ro = h.get("content-security-policy-report-only", "")
    ro_src = script_src(ro)
    partly = ("; script-src есть в Content-Security-Policy-Report-Only — закрыто частично: режим наблюдения, "
              "браузер только сообщает о нарушениях. Нарушений в отчётах нет — включи тот же script-src "
              "в основном заголовке Content-Security-Policy")
    if not csp:
        tail = partly if ro_src else (" (есть только Report-Only без script-src)" if ro else "")
        mark("!", "З3", f"Content-Security-Policy нет{tail}" + ("" if ro_src else " — страховка от XSS не включена"))
    elif not src:
        mark("!", "З3", "CSP есть, но без script-src и default-src — скрипты с любых адресов разрешены"
                        + (partly if ro_src else ""))
    elif "'unsafe-inline'" in src.group(1) and "'nonce-" not in src.group(1) and "'strict-dynamic'" not in src.group(1):
        mark("!", "З3", "CSP: в script-src есть 'unsafe-inline' — от внедрённого скрипта почти не защищает "
                        "(в Next.js — nonce в middleware)")
    else:
        mark("✓", "З3", f"CSP со script-src: {src.group(1).strip()[:80]}")


def check_cookies(set_cookies: list[str]) -> None:
    if not set_cookies:
        mark("✓", "З4", "главная без входа кук не ставит (куку входа агент смотрит по коду)")
        return
    weak = []
    for c in set_cookies:
        low = c.lower().replace(" ", "")
        miss = [f for f, ok in (("Secure", ";secure" in low), ("SameSite", ";samesite=" in low)) if not ok]
        if miss:
            weak.append(f"{c.split('=', 1)[0].strip()} (нет {', '.join(miss)})")
    if weak:
        mark("!", "З4", "куки главной без флагов: " + "; ".join(weak[:6])
                        + " — для куки входа это важно, для служебной — по желанию")
    else:
        mark("✓", "З4", f"куки главной ({len(set_cookies)}) с Secure и SameSite")


def in_scope(host: str, d: str) -> bool:
    """Переход в области: тот же домен, его пара с www или без, другой домен из этой же команды."""
    mine = host_of(d)
    pair = mine[4:] if mine.startswith("www.") else f"www.{mine}"
    return host in (mine, pair) or host in {host_of(x) for x in ALL_DOMAINS}


def check_hsts(h: dict) -> None:
    hsts = h.get("strict-transport-security", "")
    m = re.search(r"max-age\s*=\s*\"?(\d+)", hsts, re.I)
    if not hsts:
        mark("✗", "З1", "Strict-Transport-Security: НЕТ")
    elif not m:
        mark("✗", "З1", f"Strict-Transport-Security: {hsts} — нет max-age, браузер заголовок не примет")
    elif int(m.group(1)) == 0:
        mark("✗", "З1", f"Strict-Transport-Security: {hsts} — max-age=0 выключает HSTS")
    elif int(m.group(1)) < HSTS_MIN:
        mark("!", "З1", f"Strict-Transport-Security: {hsts} — меньше полугода ({HSTS_MIN} с): "
                        "браузер быстро забудет; лучше max-age=63072000")
    else:
        mark("✓", "З1", f"Strict-Transport-Security: {hsts}")


NO_OLD_TLS = ("TLS 1.0 и 1.1 скрипт не проверяет: OpenSSL этого компьютера сам их не умеет, «выключены» было бы "
              "ложным ответом — версии протокола смотри в SSL Labs (ssllabs.com/ssltest)")


def cert_verdict(not_after: str, now: datetime | None = None) -> tuple[str, str]:
    """Срок сертификата (notAfter из getpeercert, «Jun 26 12:00:00 2027 GMT») → (знак, текст) для З9."""
    exp = datetime.fromtimestamp(ssl.cert_time_to_seconds(not_after), timezone.utc)
    left = days_left(exp, now)
    date = exp.strftime("%d.%m.%Y")
    if left < 0:
        return "✗", f"сертификат истёк {date} — браузеры показывают предупреждение: продли сейчас и почини автопродление"
    if left <= 7:
        return "✗", f"сертификат истекает через {left} дн. ({date}) — продли сейчас и почини автопродление"
    if left <= 21:
        return "!", (f"сертификат истекает через {left} дн. ({date}) — проверь, что автопродление работает "
                     "(certbot renew --dry-run; Vercel, Netlify и Cloudflare продлевают сами)")
    return "✓", f"сертификат до {date} (ещё {left} дн.)"


def tls_error_verdict(err: Exception) -> tuple[str, str]:
    """Ошибка TLS-рукопожатия → (знак, текст) для З9: что не так с сертификатом, а что — с сетью."""
    msg = (getattr(err, "verify_message", "") or str(err) or err.__class__.__name__).strip()
    low = msg.lower()
    if isinstance(err, ssl.SSLCertVerificationError) or "certificate verify failed" in low:
        if "expired" in low:
            return "✗", f"сертификат истёк ({msg}) — продли сейчас и почини автопродление"
        if "hostname mismatch" in low or "not valid for" in low or "doesn't match" in low:
            return "✗", f"сертификат выдан не на этот домен ({msg}) — выпусти сертификат и на это имя"
        if "self signed" in low or "self-signed" in low:
            return "✗", f"самоподписанный сертификат ({msg}) — браузер не пустит посетителя без предупреждения"
        if "local issuer" in low:
            return "?", (f"цепочка сертификата не проверилась ({msg}): сервер не отдаёт промежуточный сертификат "
                         "или на этом компьютере нет корневых — смотри SSL Labs")
        return "✗", f"сертификат не прошёл проверку: {msg}"
    return "?", f"TLS-соединение не открылось: {msg[:100]}"


def step_tls(d: str, miniapp: bool, ctx: dict) -> None:
    # A separate TLS connection (the same handshake as a normal GET): certificate expiry and validation.
    # Goes first: with an expired certificate the home page will not open, and the reason must be visible.
    global requests_made
    if local_run(d):
        note("локально по http: сертификата нет — срок смотри на боевом домене")
        return
    host = to_ascii(host_of(d))
    port = urlsplit(f"//{d}").port or 443
    _check_deadline()
    with _count_lock:
        requests_made += 1
    try:
        with socket.create_connection((host, port), timeout=TIMEOUT) as raw:
            with ssl.create_default_context().wrap_socket(raw, server_hostname=host) as s:
                cert, version = s.getpeercert() or {}, s.version() or ""
    except (ssl.SSLError, OSError, ValueError) as e:
        sign, text = tls_error_verdict(e)
        mark(sign, "З9", text)
        return
    if not cert.get("notAfter"):
        mark("?", "З9", "сервер не сообщил срок сертификата")
        return
    sign, text = cert_verdict(cert["notAfter"])
    mark(sign, "З9", text + (f", {version}" if sign == "✓" and version else ""))
    note(NO_OLD_TLS)


def step_home(d: str, miniapp: bool, ctx: dict) -> None:
    # Home page: headers, cookies and the list of scripts - in one GET. A redirect inside the same domain (/ -> /ru/)
    # is followed (up to 3 times) to evaluate the real page, not the redirect response.
    url = u(d)
    code, h, home = fetch(url)
    for _ in range(3):
        if code not in REDIRECTS:
            break
        nxt = urljoin(url, h.get("location", ""))
        p = urlsplit(nxt)
        if (p.hostname or "").lower() != host_of(d) or p.scheme != urlsplit(url).scheme:
            break
        url = nxt
        code, h, home = fetch(url)
    ctx.update(home_code=code, home_h=h, home=home, home_url=url)
    if code == 0:
        mark("✗", "З1", f"{u(d)} не отвечает: {home[:100]}")
        raise Stop("главная не открылась — остальное проверять бессмысленно")
    if code in REDIRECTS:
        loc = urljoin(url, h.get("location", ""))
        target = (urlsplit(loc).hostname or "").lower()
        ctx["moved"] = target or loc
        if loc.startswith("http://"):
            mark("✗", "З1", f"главная {url} → {code} {loc} — переход с https на http")
        elif in_scope(target, d):
            tail = "" if target in {host_of(x) for x in ALL_DOMAINS} else f": запусти скрипт и для {target}"
            mark("!", "З1", f"главная → {code} {loc}: домен перенаправляет на {target} — заголовки, скрипты "
                            f"и security.txt здесь не оцениваю, смотри {target}{tail}")
        else:
            mark("!", "З1", f"главная → {code} {loc}: переход на другой адрес ({target}) — проверь, что он твой; "
                            "скрипт туда не ходит")
        return
    if code in (401, 403):
        ctx["locked"] = True
        mark("?", "З1", f"главная → {code}: сайт закрыт паролем — заголовки, CSP, куки, скрипты и security.txt "
                        "не оценить (З1–З4, А6, К4, А8). Для staging это нормально (А7); боевой домен проверяй открытым")
        return
    if DOM and DOM.scheme == "http":
        note("локально по http: HSTS и переход с http не проверяются — их смотри на боевом домене после выкладки")
    else:
        check_hsts(h)
    mark("✓" if h.get("x-content-type-options", "").lower() == "nosniff" else "✗", "З2",
         f"X-Content-Type-Options: {h.get('x-content-type-options', 'НЕТ')}")
    check_frame(h, miniapp)
    mark("✓" if h.get("referrer-policy") else "!", "З2", f"Referrer-Policy: {h.get('referrer-policy', 'НЕТ')}")
    check_csp(h)
    check_cookies(h.get("set-cookie-all", []))
    server = h.get("server", "")
    if server.lower().startswith(("uvicorn", "express", "werkzeug", "gunicorn")) or h.get("x-powered-by"):
        mark("!", "З7", f"(по желанию) сервер называет себя: {server} {h.get('x-powered-by', '')}".strip())


def step_http(d: str, miniapp: bool, ctx: dict) -> None:
    # http -> https. One attempt: a closed port 80 is also a normal outcome.
    if DOM and DOM.scheme == "http":
        note("локально: переход с http не проверяется")
        return
    c80, h80, _ = fetch(f"http://{d}/", tries=1, quiet_ok=True)
    loc = h80.get("location", "")
    if c80 in (301, 308) and loc.startswith("https://"):
        mark("✓", "З1", f"http → {c80} {loc}")
    elif c80 in (302, 303, 307) and loc.startswith("https://"):
        mark("!", "З1", f"http → {c80} {loc} — временный переход; лучше постоянный 301 или 308")
    elif c80 == 0:
        mark("!", "З1", "http:// не отвечает — если порт 80 закрыт нарочно, это нормально (HTTPS и HSTS есть выше)")
    else:
        mark("✗", "З1", f"http:// → {c80} {loc} — сайт открывается по http без перехода на https")


def step_files(d: str, miniapp: bool, ctx: dict) -> None:
    # A 200 code alone is not a leak: an SPA often serves index.html on any address. A leak is the file content.
    checks = [
        ("А1", ("/.env", "/.env.local", "/.env.production", "/config/.env", "/web/.env", "/backend/.env"),
         lambda b: re.search(r"(?m)^[A-Z][A-Z0-9_]{2,}=", b)),
        ("А2", ("/.git/config", "/.git/HEAD", "/.gitmodules"),
         lambda b: "[core]" in b or b.startswith("ref:") or "[submodule" in b),
        ("А5", ("/docs", "/openapi.json", "/swagger", "/swagger.json", "/api-docs"),
         lambda b: '"openapi"' in b or '"swagger"' in b or "swagger-ui" in b.lower()),
    ]
    jobs = [(item, path, is_leak) for item, paths, is_leak in checks for path in paths]
    # Requests run in parallel (fetch_all), lines go in list order: А1, А2, А5.
    for (c, _, body), (item, path, is_leak) in zip(fetch_all([{"url": u(d, p)} for _, p, _ in jobs]), jobs):
        if c == 200 and is_leak(body):
            tip = " — срочно убери и перевыпусти все ключи из файла" if item == "А1" else ""
            mark("✗", item, f"{path} → {c} ОТДАЁТ СОДЕРЖИМОЕ{tip}")
        elif c == 0:
            mark("?", item, f"{path} → нет ответа ({body[:60]})")
        else:
            mark("✓", item, f"{path} → {c}")


def step_dot(d: str, miniapp: bool, ctx: dict) -> None:
    junk = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    c, h, body = fetch(u(d, f"/.besecurity-{junk}"), tries=1, limit=2000, quiet_ok=True)
    moved = ctx.get("moved", "")
    if c in (400, 401, 403, 404, 410, 444):
        mark("✓", "А4", f"случайный адрес с точкой → {c}: до приложения не доходит")
    elif c in REDIRECTS and moved and (urlsplit(h.get("location", "")).hostname or "").lower() == moved:
        mark("✓", "А4", f"случайный адрес с точкой → {c} на {moved}: домен целиком перенаправляет, проверка — там")
    elif c == 0 and re.search(r"timed? ?out|время ожидания", body, re.I):
        mark("?", "А4", f"случайный адрес с точкой → нет ответа ({body[:60]}): сеть или таймаут, перепроверь позже")
    elif c == 0:
        mark("✓", "А4", "случайный адрес с точкой → соединение оборвано (так делает return 444 в nginx)")
    elif c == 200:
        spa = " (сайт отдаёт свою страницу на любой адрес)" if "<html" in body.lower() else ""
        mark("!", "А4", f"случайный адрес с точкой → 200{spa}: точечные адреса доходят до приложения. Пусть прокси "
                        "отдаёт 404 на /.* кроме /.well-known/ — тогда /.env и /.git не утекут и при ошибке выкладки")
    else:
        mark("!", "А4", f"случайный адрес с точкой → {c} {h.get('location', '')}".rstrip())


def step_backups(d: str, miniapp: bool, ctx: dict) -> None:
    # HEAD, so as not to download the whole archive; an SPA HTML stub with code 200 is not a leak.
    found_bak = []
    paths = ("/backup.zip", "/backup.tar.gz", "/backup.sql", "/db.sql", "/dump.sql", "/database.sql",
             "/site.zip", "/www.zip", f"/{host_of(d).split('.')[0]}.zip")
    for (c, hh, _), path in zip(fetch_all([{"url": u(d, p), "method": "HEAD", "tries": 1} for p in paths]), paths):
        if c == 200 and "text/html" not in hh.get("content-type", ""):
            found_bak.append(f"{path} ({hh.get('content-length', '?')} байт)")
    mark("✗" if found_bak else "✓", "А3",
         "бэкапы в корне: " + (", ".join(found_bak) + " — ОТДАЮТСЯ, удали с сервера" if found_bak
                               else "/backup.*, /db.sql, /dump.sql, /site.zip и др. не отдаются"))


def junk_name() -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=8))


def debug_verdict(found: list[str], local: bool) -> tuple[str, str]:
    """Найденные признаки отладки → (знак, текст) для В5. Локально режим отладки — норма, поэтому «!», а не ✗."""
    if local:
        return "!", ("отладка открыта: " + "; ".join(found) + " — локально это нормально, но в бою это ✗: "
                     "проверь, что на боевом домене режим отладки выключен")
    return "✗", ("ОТЛАДКА В БОЮ: " + "; ".join(found) + " — выключи режим отладки (DEBUG = False, APP_DEBUG=false, "
                 "FLASK_DEBUG=0, next start вместо next dev) и закрой эти адреса")


def step_debug(d: str, miniapp: bool, ctx: dict) -> None:
    # A nonexistent address (without a dot, so it reaches the app) - is there a stack trace on the error page;
    # known debug addresses - only by recognizable content (an SPA returns 200 for everything).
    reqs = [{"url": u(d, f"/besecurity-{junk_name()}"), "tries": 1, "limit": 60_000, "err_body": True}]
    reqs += [{"url": u(d, p), "tries": 1, "limit": 30_000, "err_body": True} for p, _, _ in DEBUG_PATHS]
    found, silent = [], 0
    for (c, _, body), spec in zip(fetch_all(reqs), (None,) + DEBUG_PATHS):
        if c == 0:
            silent += 1
        elif spec is None:
            what = next((w for w, rx in DEBUG_PAGE if rx.search(body)), "")
            if what:
                found.append(f"страница ошибки показывает отладку ({what})")
        elif c == 200 and spec[2](body):
            found.append(f"{spec[0]} ({spec[1]})")
    local = local_run(d)
    if not local and not ctx.get("moved") and not ctx.get("locked"):
        found += [f"главная собрана в режиме разработки ({w})" for w, rx in HOME_DEV if rx.search(ctx.get("home", ""))]
    if found:
        sign, text = debug_verdict(found, local)
        mark(sign, "В5", text)
    elif silent == len(reqs):
        mark("?", "В5", "отладочные адреса не ответили — не проверено")
    else:
        mark("✓", "В5", "отладки не видно: страница ошибки без трассировки, "
                        + ", ".join(p for p, _, _ in DEBUG_PATHS) + " не отдаются")


def step_graphql(d: str, miniapp: bool, ctx: dict) -> None:
    # Apollo with CSRF protection does not answer GET without a special header - we send apollo-require-preflight.
    hdrs = {"Accept": "application/json", "apollo-require-preflight": "true"}
    reqs = [{"url": u(d, p + GQL_QUERY), "tries": 1, "limit": 100_000, "err_body": True, "headers": hdrs}
            for p in GQL_PATHS]
    schema, console, closed, silent = [], [], [], 0
    for (c, h, body), path in zip(fetch_all(reqs), GQL_PATHS):
        low = body[:20_000].lower()
        if c == 0:
            silent += 1
        elif '"__schema"' in body and '"types"' in body:
            schema.append(path)
        elif "graphiql" in low or "graphql-playground" in low or "embeddable-sandbox" in low:
            console.append(path)
        elif "json" in h.get("content-type", "").lower() and re.search(r'"(?:errors|data)"\s*:', body):
            closed.append(path)
    tail = (" Локально Apollo включает интроспекцию сам, если NODE_ENV не production — смотри и боевой домен."
            if local_run(d) else "")
    if schema:
        mark("!", "В15", f"GraphQL: схема открыта на {', '.join(schema)} — любой видит все запросы, мутации и поля API. "
                         "Выключи интроспекцию в бою (Apollo: introspection: false; graphql-armor) и проверь лимиты "
                         "глубины и алиасов." + tail)
    if console:
        mark("!", "В15", f"консоль GraphQL (GraphiQL, Playground, Sandbox) открыта на {', '.join(console)} — "
                         "выключи её в бою." + tail)
    if schema or console:
        return
    if closed:
        mark("✓", "В15", f"GraphQL на {', '.join(closed)} отвечает, схему не отдаёт")
    elif silent == len(reqs):
        mark("?", "В15", "/graphql и /api/graphql не ответили — не проверено")
    else:
        mark("✓", "В15", "GraphQL на /graphql и /api/graphql не найден")


def find_secrets(text: str) -> list[str]:
    out = []
    for what, rx in SECRET_JS:
        m = rx.search(text)
        if m:
            out.append(f"{what} {mask(m.group(0))}")
    return out


def step_js(d: str, miniapp: bool, ctx: dict) -> None:
    # The home page's own scripts: open source maps (А6) and secret keys in the code (К4).
    if ctx.get("moved") or ctx.get("locked"):
        note("главная перенаправляет или закрыта паролем — свои скрипты не ищу (А6, К4 смотри на основном домене)")
        return
    home = ctx.get("home", "")
    base = ctx.get("home_url") or u(d)
    srcs: list[str] = []
    for s in re.findall(r'<script\b[^>]*\bsrc=["\']([^"\']+\.js)(?:\?[^"\']*)?["\']', home):
        if s.startswith("//") or (s.startswith("http") and d not in s):
            continue  # a foreign CDN is not ours
        url = urljoin(base, s)
        if url not in srcs:
            srcs.append(url)
    leaks = [f"код главной: {x}" for x in find_secrets(home)]
    open_maps = []
    # For each script: the .js itself (keys) and its .js.map - the same order as with one-by-one requests.
    reqs = [r for s in srcs[:5] for r in ({"url": s, "limit": 3_000_000}, {"url": s + ".map", "limit": 5000})]
    for (c, _, text), r in zip(fetch_all(reqs), reqs):
        name = r["url"].rsplit("/", 1)[-1]
        if not name.endswith(".map"):
            if c == 200:
                leaks += [f"{name}: {x}" for x in find_secrets(text)]
        elif c == 200 and '"sources"' in text:
            open_maps.append(name)
    if open_maps:
        mark("!", "А6", f"карты исходников открыты: {', '.join(open_maps)} — убери из выкладки "
                        "(productionBrowserSourceMaps / sourcemap: false)")
    elif srcs:
        mark("✓", "А6", f"карты исходников главной не отдаются ({len(srcs[:5])} скриптов)")
    else:
        mark("!", "А6", "на главной не нашлось своих .js — карты исходников не проверены")
    if leaks:
        mark("✗", "К4", "СЕКРЕТНЫЙ КЛЮЧ В БРАУЗЕРЕ: " + "; ".join(leaks[:5])
                        + " — сначала перевыпусти ключ (К3), потом убери его из клиентского кода")
    elif srcs:
        mark("✓", "К4", f"секретных ключей нет в коде главной и {len(srcs[:5])} своих скриптах "
                        "(остальные страницы — по коду, агент)")
    else:
        mark("?", "К4", "в HTML главной секретных ключей нет, но своих .js на ней не нашлось — скрипты не проверены "
                        "(агент — по коду фронтенда)")


def _attr(attrs: str, name: str) -> str | None:
    m = re.search(r"(?:^|\s)" + name + r"""\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""", attrs, re.I)
    return None if not m else next(g for g in m.groups() if g is not None)


def third_party_refs(home: str, base: str, d: str) -> list[dict]:
    """Чужие <script src> и стили (<link rel=stylesheet|modulepreload|preload as=script>) главной:
    не этот адрес, не его пара с www, не домен из команды и не поддомен того же домена второго уровня."""
    mine = host_of(d)
    reg = registrable(mine)
    out = []
    for tag, attrs in re.findall(r"<(script|link)\b([^>]*)>", home, re.I):
        if tag.lower() == "script":
            src, kind = _attr(attrs, "src"), "скрипт"
        else:
            rel = (_attr(attrs, "rel") or "").lower()
            if not ("stylesheet" in rel or "modulepreload" in rel
                    or ("preload" in rel and (_attr(attrs, "as") or "").lower() == "script")):
                continue
            src, kind = _attr(attrs, "href"), "стиль"
        if not src:
            continue
        p = urlsplit(urljoin(base, src.strip()))
        host = (p.hostname or "").lower()
        if p.scheme not in ("http", "https") or not host or host == mine or in_scope(host, d) \
                or (reg and registrable(host) == reg):
            continue
        out.append({"host": host, "scheme": p.scheme, "sri": bool((_attr(attrs, "integrity") or "").strip()),
                    "kind": kind})
    return out


def script_host_state(host: str) -> tuple[str, str]:
    """Жив ли домен чужого скрипта. → ("ok"|"buyable"|"gone"|"noaddr"|"dnserr"|"unknown", подробность).
    buyable — нет в DNS ни адреса, ни его домена второго уровня: домен можно купить."""
    st, ans, err = doh(host, "A")
    if st is None:
        return "unknown", err
    if st == 0:
        if any(t == 1 for t, _ in ans):
            return "ok", ""
        st6, ans6, _ = doh(host, "AAAA")
        return ("ok", "") if st6 == 0 and any(t == 28 for t, _ in ans6) else ("noaddr", "")
    if st != 3:
        return "dnserr", f"Status {st}"
    reg = registrable(host)
    if not reg:
        return "gone", ""  # a name on a platform (x.vercel.app): cannot be bought, but the project can be taken over
    if reg == host:
        return "buyable", reg
    st2, _, err2 = doh(reg, "NS")
    if st2 is None:
        return "unknown", err2
    return ("buyable", reg) if st2 == 3 else ("gone", reg)


def step_thirdparty(d: str, miniapp: bool, ctx: dict) -> None:
    # Zero requests to the site: the home page HTML is already there, domains are checked via DoH (and locally - the HTML is the same).
    if ctx.get("moved") or ctx.get("locked"):
        note("главная перенаправляет или закрыта паролем — чужие скрипты смотри на основном домене")
        return
    base = ctx.get("home_url") or u(d)
    refs = third_party_refs(ctx.get("home", ""), base, d)
    if not refs:
        mark("✓", "З10", "чужих скриптов и стилей на главной нет")
        return
    hosts = list(dict.fromkeys(r["host"] for r in refs))
    note("чужие скрипты и стили главной: " + ", ".join(hosts))
    holes, warns, unknown = [], [], []
    for host in hosts:
        if under(host, BAD_SCRIPT_HOSTS):
            holes.append(f"{host} — через этот домен раздавали вредоносный код (история polyfill.io, 2024): убери")
    plain = list(dict.fromkeys(r["host"] for r in refs if r["scheme"] == "http")) if base.startswith("https") else []
    if plain:
        warns.append("по http на HTTPS-странице: " + ", ".join(plain) + " — браузер такое блокирует: https или убери")
    nosri = list(dict.fromkeys(r["host"] for r in refs if not r["sri"] and under(r["host"], PUBLIC_CDN)))
    if nosri:
        warns.append("с общего CDN без integrity (SRI): " + ", ".join(nosri) + " — подменённый на CDN файл выполнится "
                     "у всех посетителей: добавь integrity и crossorigin или перенеси в свой бандл")
    if NO_DNS:
        note("--no-dns: живы ли домены чужих скриптов, не проверяю")
    else:
        check = [h for h in hosts if not under(h, BAD_SCRIPT_HOSTS)][:10]
        for host, (state, extra) in zip(check, ext_all(script_host_state, check)):
            if state == "buyable":
                holes.append(f"{host}: домена {extra} нет в DNS — его можно купить (или скоро будет можно) и раздавать "
                             "свой код твоим посетителям: убери скрипт")
            elif state == "gone":
                warns.append(f"{host}: такого адреса нет в DNS" + (f" (домен {extra} жив)" if extra else "")
                             + " — мёртвый скрипт, убери")
            elif state == "noaddr":
                warns.append(f"{host}: в DNS нет адресов — скрипт не грузится, убери или поправь")
            elif state == "dnserr":
                warns.append(f"{host}: DNS отвечает ошибкой ({extra}) — проверь, жив ли домен")
            elif state == "unknown":
                unknown.append(host)
    if holes:
        mark("✗", "З10", "; ".join(holes))
    if warns:
        mark("!", "З10", "; ".join(warns))
    if unknown:
        mark("?", "З10", f"не проверил домены {', '.join(unknown)}: DNS через HTTPS не ответил — другой сервер: --doh")
    if not (holes or warns or unknown):
        shown = ", ".join(hosts[:6]) + (f" и ещё {len(hosts) - 6}" if len(hosts) > 6 else "")
        mark("✓", "З10", f"чужие скрипты и стили главной: {shown} — "
                         + ("домены не проверял (--no-dns)" if NO_DNS else "домены живы"))


def step_cors(d: str, miniapp: bool, ctx: dict) -> None:
    holes, soft, seen = [], [], []
    paths = [p if p.startswith("/") else "/" + p for p in ["/", "/api/"] + ctx.get("api", [])]
    reqs = [{"url": u(d, p), "headers": {"Origin": EVIL}, "limit": 2000} for p in paths]
    for (c, h, _), path in zip(fetch_all(reqs), paths):
        if c == 0:
            continue
        seen.append(path)
        ctx.setdefault("cors_h", []).append((path, h))  # cache headers of these responses are checked by З8
        acao = h.get("access-control-allow-origin", "").strip()
        cred = h.get("access-control-allow-credentials", "").strip().lower() == "true"
        if acao in (EVIL, "null") and cred:
            holes.append(f"{path} → Allow-Origin: {acao} + Allow-Credentials: true")
        elif acao in (EVIL, "null"):
            soft.append(f"{path} отражает любой Origin (без credentials)")
        elif acao == "*" and cred:
            soft.append(f"{path}: Allow-Origin * вместе с Allow-Credentials — браузер такое отклонит, настройка ошибочна")
    if holes:
        mark("✗", "З6", "CORS пускает любой сайт с куками пользователя: " + "; ".join(holes)
                        + " — оставь список своих доменов")
    elif soft:
        mark("!", "З6", "; ".join(soft) + " — без кук это обычно не дыра, но лучше список своих доменов")
    elif seen:
        mark("✓", "З6", f"CORS: чужой Origin не отражается ({', '.join(seen)})")
    else:
        mark("?", "З6", "CORS не проверен: адреса не ответили")


def cache_hit(h: dict) -> str:
    """Ответ пришёл из общего кэша (CDN, прокси): «cf-cache-status: HIT», «Age: 120» — или ""."""
    for k in CACHE_HDRS:
        if CACHE_HIT.search(h.get(k, "")):
            return f"{k}: {h[k]}"
    age = h.get("age", "").strip()
    return f"Age: {age}" if age.isdigit() and int(age) > 0 else ""


def cache_public(h: dict) -> str:
    """Cache-Control разрешает общий кэш (public или s-maxage > 0, без private и no-store) — или ""."""
    cc = h.get("cache-control", "")
    low = cc.lower()
    if "private" in low or "no-store" in low:
        return ""
    m = re.search(r"s-maxage\s*=\s*(\d+)", low)
    return f"Cache-Control: {cc}" if (m and int(m.group(1)) > 0) or re.search(r"\bpublic\b", low) else ""


def cookie_names(h: dict) -> str:
    return ", ".join(dict.fromkeys(c.split("=", 1)[0].strip() for c in h.get("set-cookie-all", [])))


def cache_problems(seen: list[tuple[str, dict]]) -> tuple[list[str], list[str]]:
    """Ответы с Set-Cookie: из кэша CDN — дыра (✗), с разрешением общего кэша — «!». → (дыры, предупреждения)."""
    holes, warns = [], []
    for where, h in seen:
        names = cookie_names(h)
        if not names:
            continue
        hit, pub = cache_hit(h), cache_public(h)
        if hit:
            holes.append(f"{where}: ответ с кукой {names} пришёл из кэша ({hit})")
        elif pub:
            warns.append(f"{where}: кука {names} вместе с {pub} — CDN может сохранить ответ с кукой и раздать всем: "
                         "поставь private или no-store")
    return holes, warns


def probe_deception(d: str) -> str:
    """Обман кэша: дважды GET случайного …/check.css. Ответ — HTML и второй раз из кэша → текст «!», иначе ""."""
    path = f"/besecurity-{junk_name()}/check.css"
    c1, h1, _ = fetch(u(d, path), tries=1, limit=4000)
    if c1 != 200 or "text/html" not in h1.get("content-type", "").lower():
        return ""
    c2, h2, _ = fetch(u(d, path), tries=1, limit=4000)
    hit = cache_hit(h2) if c2 == 200 else ""
    return (f"HTML по адресу …/check.css попал в кэш CDN ({hit}) — адрес вида /account/x.css положит личную "
            "страницу в общий кэш (обман кэша): включи Cache Deception Armor или правило Bypass cache для кабинета "
            "и /api") if hit else ""


def step_cache(d: str, miniapp: bool, ctx: dict) -> None:
    # Already received responses (home page, /api/ and --api from the CORS step) - no requests; on a production domain 2 more GETs.
    if ctx.get("moved") or ctx.get("locked"):
        note("главная перенаправляет или закрыта паролем — кэш смотри на основном домене")
        return
    seen = [("главная", ctx.get("home_h", {}))] + [(p, h) for p, h in ctx.get("cors_h", []) if p != "/"]
    holes, warns = cache_problems(seen)
    if local_run(d):
        note("локально CDN нет: обман кэша (…/x.css) смотри на боевом домене")
    else:
        dec = probe_deception(d)
        if dec:
            warns.append(dec)
    if holes:
        mark("✗", "З8", "; ".join(holes) + " — эту куку CDN раздаёт всем посетителям. Личным ответам и ответам "
                        "с Set-Cookie нужен Cache-Control: private, no-store, а в CDN — правило Bypass cache при куке "
                        "сессии")
    if warns:
        mark("!", "З8", "; ".join(warns))
    if not (holes or warns):
        mark("✓", "З8", "ответы с куками не идут в общий кэш" + ("" if local_run(d)
                                                                 else "; HTML по адресу …/check.css в кэш не попадает"))


def _title(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def same_page(body: str, home: str) -> bool:
    """Тот же сайт: одинаковый <title>, а без него — одинаковое начало страницы."""
    if not body or not home:
        return False
    t1, t2 = _title(body), _title(home)
    if t1 or t2:
        return t1 == t2
    return body[:400] == home[:400]


def vhost_verdict(c: int, h: dict, body: str, fake: str, home: str) -> tuple[str, str]:
    """Ответ на GET главной с чужим именем в Host → (знак, текст) для А10."""
    loc = h.get("location", "")
    if fake in loc or fake in body:
        where = "в Location" if fake in loc else "в страницу"
        return "!", (f"чужое имя из заголовка Host попало {where} — приложение строит адреса из Host: так подменяют "
                     "ссылку сброса пароля. Свой домен бери из настроек, а на чужие имена отвечай 444 (default_server)")
    if c == 0:
        return "✓", "на чужое имя в Host соединение обрывается (return 444)"
    if c == 200 and same_page(body, home):
        return "!", ("на чужое имя в Host сервер отдаёт сам сайт — нет default_server: добавь в nginx server-блок "
                     "default_server с return 444 (для 443 — ssl_reject_handshake on)")
    return "✓", f"на чужое имя в Host → {c}: сам сайт не отдаётся"


def probe_vhost(d: str, ctx: dict) -> tuple[str, str]:
    fake = f"besecurity-{junk_name()}.invalid"
    c, h, body = fetch(u(d), headers={"Host": fake}, tries=1, quiet_ok=True)
    return vhost_verdict(c, h, body, fake, ctx.get("home", ""))


def probe_bare_ip(d: str, ctx: dict) -> tuple[str, str] | None:
    """GET https://<IP>/ без имени (сертификат на IP не бывает — без проверки). None — IP не узнать."""
    host = host_of(d)
    if is_ip(host):
        return None
    try:
        ip = socket.getaddrinfo(to_ascii(host), None, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
    except (OSError, IndexError, UnicodeError):
        return None
    port = urlsplit(f"//{d}").port
    c, _, body = fetch(f"https://{ip}{f':{port}' if port else ''}/", tries=1, quiet_ok=True, insecure=True)
    if c == 200 and same_page(body, ctx.get("home", "")):
        return "!", (f"по голому IP {ip} открывается сам сайт — добавь default_server с return 444 "
                     "(для 443 — ssl_reject_handshake on)")
    return "✓", f"голый IP {ip} → {c or 'обрыв'}"


def step_hosthdr(d: str, miniapp: bool, ctx: dict) -> None:
    if local_run(d):
        note("локально: чужое имя в Host не проверяется — dev-сервер отвечает на любое имя, смотри боевой домен")
        return
    if ctx.get("moved") or ctx.get("locked"):
        note("главная перенаправляет или закрыта паролем — чужое имя в Host смотри на основном домене")
        return
    parts = [probe_vhost(d, ctx)]
    ip = probe_bare_ip(d, ctx)
    if ip:
        parts.append(ip)
    bad = [t for s, t in parts if s == "!"]
    if bad:
        mark("!", "А10", "; ".join(bad))
    else:
        mark("✓", "А10", "; ".join(t for _, t in parts))


def step_sectxt(d: str, miniapp: bool, ctx: dict) -> None:
    if ctx.get("moved") or ctx.get("locked"):
        note("главная перенаправляет или закрыта паролем — security.txt смотри на основном домене")
        return
    code, _, body = fetch(u(d, "/.well-known/security.txt"))
    has_contact = code == 200 and re.search(r"(?im)^contact:\s*\S+", body)
    exp = re.search(r"(?im)^expires:\s*(\S+)", body) if code == 200 else None
    if not has_contact:
        mark("!", "А8", f"/.well-known/security.txt → {code}, строки Contact: нет — добавь файл с Contact: и Expires: "
                        "(RFC 9116), чтобы о дыре написали тебе")
        return
    if not exp:
        mark("!", "А8", "security.txt есть, но без Expires: — по RFC 9116 эта строка обязательна")
        return
    raw = exp.group(1).replace("Z", "+00:00")
    try:
        when = datetime.fromisoformat(raw)
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        if when < datetime.now(timezone.utc):
            mark("!", "А8", f"security.txt: срок Expires {exp.group(1)} уже прошёл — обнови дату")
        else:
            mark("✓", "А8", f"security.txt: Contact есть, Expires {exp.group(1)}")
    except ValueError:
        mark("!", "А8", f"security.txt: Expires «{exp.group(1)}» не в формате ISO 8601 (пример 2027-12-31T23:59:59Z)")
    if "<html" in body[:500].lower():
        note("похоже на HTML-страницу, а не текстовый файл — проверь, что отдаётся именно security.txt")


def step_www(d: str, miniapp: bool, ctx: dict) -> None:
    # A www pair exists only for a second-level domain (example.com <-> www.example.com). A subdomain
    # (test.example.com) and localhost do not have one - www.test.example.com is not checked.
    bare = d[4:] if d.startswith("www.") else d
    if (DOM and DOM.scheme == "http") or is_local(d) or bare.count(".") != 1:
        note("www: только для домена второго уровня — здесь не проверяется")
        return
    code, h = ctx.get("home_code", 0), ctx.get("home_h", {})
    other = d[4:] if d.startswith("www.") else f"www.{d}"
    c_o, h_o, _ = fetch(f"https://{other}/", "HEAD", tries=1, quiet_ok=True)
    if c_o in (301, 308) and d in h_o.get("location", ""):
        mark("✓", "—", f"{other} → {c_o} {h_o.get('location', '')}")
    elif code in (301, 308) and other in h.get("location", ""):
        mark("✓", "—", f"{d} → {code} {h.get('location', '')} (основной — {other})")
    elif c_o == 0:
        mark("!", "—", f"{other} не отвечает — если этот адрес не нужен, всё в порядке")
    else:
        mark("!", "—", f"{other} → {c_o} — выбери один адрес (с www или без) и переадресуй второй")


def spf_verdict(spf: list[str], has_mx: bool | None) -> tuple[str, str] | None:
    """Записи v=spf1 → (знак, текст) для ДП1. None — SPF нет и MX нет: это разбирает ДП2."""
    if len(spf) > 1:
        return "✗", f"SPF-записей {len(spf)} — так SPF не работает вовсе (permerror): склей в одну"
    if not spf:
        if has_mx is False:
            return None
        return "!", ("SPF нет" + (", а почту домен принимает (MX есть)" if has_mx else "")
                     + " — письма от домена легко подделать: добавь одну запись v=spf1 include:<почтовый сервис> ~all")
    rec = spf[0]
    m = re.search(r"(?:^|\s)([+?~-]?)all(?:\s|$)", rec.lower())
    if m and m.group(1) in ("", "+"):
        return "✗", f"SPF «{rec[:90]}» с +all — почту от домена может слать любой сервер: поставь ~all или -all"
    if m and m.group(1) == "?":
        return "!", f"SPF «{rec[:90]}» с ?all — подделку не отсекает: поставь ~all или -all"
    if not m and "redirect=" not in rec.lower():
        return "!", f"SPF «{rec[:90]}» без all в конце — подделку не отсекает: допиши ~all или -all"
    return "✓", f"SPF: {rec[:100]}"


def dmarc_tags(rec: str) -> dict:
    return {k.strip().lower(): v.strip() for k, _, v in (x.partition("=") for x in rec.split(";")) if k.strip()}


def dmarc_verdict(recs: list[str], reg: str) -> tuple[str, str]:
    """Записи v=DMARC1 у _dmarc.<домен> → (знак, текст) для ДП1."""
    if not recs:
        return "✗", (f"DMARC нет (_dmarc.{reg}) — письма «сбросьте пароль» от твоего домена никто не отсекает: начни "
                     "с v=DMARC1; p=none; rua=mailto:<ящик для отчётов>, потом quarantine и reject")
    if len(recs) > 1:
        return "✗", f"DMARC-записей {len(recs)} — так DMARC не работает вовсе: оставь одну"
    tags = dmarc_tags(recs[0])
    p, rua = tags.get("p", "").lower(), tags.get("rua", "")
    if p in ("reject", "quarantine"):
        return "✓", f"DMARC p={p}" + ("" if rua else " (без rua= — отчётов о подделках не будет)")
    if p == "none":
        return "!", ("DMARC p=none — только наблюдение, подделку не отсекает" + ("" if rua else ", и нет rua= — "
                     "отчётов не будет") + ": после 2–4 недель чистых отчётов поставь quarantine, потом reject")
    return "!", f"DMARC без политики p= («{recs[0][:80]}») — запись недействительна: нужен p=none, quarantine или reject"


SPF_SENDS = re.compile(r"(?:^|\s)\+?(?:include:|a(?:[:/\s]|$)|mx(?:[:/\s]|$)|ip4:|ip6:|exists:|redirect=)")


def nomail_verdict(spf: list[str], dmarc: list[str], null_mx: bool) -> tuple[str, str]:
    """Домен без MX → (знак, текст) для ДП2: ждём «пустой» SPF v=spf1 -all и DMARC p=reject.
    Если SPF что-то разрешает (include, a, mx, ip4…), домен шлёт письма, хоть и не принимает, — «·»."""
    if spf and SPF_SENDS.search(spf[0].lower()):
        return "·", "MX нет, но SPF разрешает отправку — домен шлёт письма, правила для него в ДП1"
    ok_spf = len(spf) == 1 and re.fullmatch(r"v=spf1\s+-all", spf[0].strip().lower()) is not None
    p = dmarc_tags(dmarc[0]).get("p", "").lower() if len(dmarc) == 1 else ""
    if ok_spf and p == "reject":
        return "✓", "домен без почты закрыт: v=spf1 -all и DMARC p=reject" + (
            "" if null_mx else " (по желанию — ещё «пустой» MX: MX 0 .)")
    need = ([] if ok_spf else [f"v=spf1 -all (сейчас: {spf[0][:60] if spf else 'нет SPF'})"]) + \
           ([] if p == "reject" else [f"DMARC p=reject (сейчас: {('p=' + p) if p else 'нет'})"])
    return "!", "у домена нет MX (почту не принимает) — запрети подделку писем от него: " + ", ".join(need)


def step_mail(d: str, miniapp: bool, ctx: dict) -> None:
    # 4 DoH questions: domain TXT (SPF), TXT _dmarc, MX and CAA. Second-level domain only.
    reg = dns_domain(d, "почта и CAA домена не проверяются")
    if not reg or not once("mail", reg):
        return
    if reg != host_of(d):
        note(f"проверяю домен {reg}")
    (st_txt, txt, e1), (st_dm, dm, e2), (st_mx, mx, e3), (st_caa, caa, e4) = ext_all(
        lambda q: doh(*q), [(reg, "TXT"), (f"_dmarc.{reg}", "TXT"), (reg, "MX"), (reg, "CAA")])
    spf = [v for t, x in txt if t == 16 for v in [txt_value(x)] if v.lower().startswith("v=spf1")]
    dmarc = [v for t, x in dm if t == 16 for v in [txt_value(x)] if v.lower().replace(" ", "").startswith("v=dmarc1")]
    mx_rec = [x.strip() for t, x in mx if t == 15]
    null_mx = bool(mx_rec) and all(re.fullmatch(r"0\s+\.?", x) for x in mx_rec)
    has_mx = None if st_mx not in (0, 3) else bool(mx_rec) and not null_mx
    why = (f"DNS через HTTPS не ответил ({e1 or e2 or e3}) — другой сервер: --doh"
           if None in (st_txt, st_dm, st_mx) else "DNS ответил ошибкой")
    txt_ok = st_txt in (0, 3) and st_dm in (0, 3)
    if not txt_ok:
        mark("?", "ДП1", f"SPF и DMARC не проверены: {why}")
    else:
        v = spf_verdict(spf, has_mx)
        if v:
            mark(v[0], "ДП1", v[1])
        sign, text = dmarc_verdict(dmarc, reg)
        mark(sign, "ДП1", text)
    if has_mx:
        info("ДП2", "у домена есть MX — он принимает почту, правило «домен без почты» не нужно")
    elif has_mx is None or not txt_ok:
        mark("?", "ДП2", f"не проверено: {why}")
    else:
        sign, text = nomail_verdict(spf, dmarc, null_mx)
        if sign == "·":
            info("ДП2", text)
        else:
            mark(sign, "ДП2", text)
    if st_caa not in (0, 3):
        mark("?", "ДП5", f"CAA не проверен: {f'DNS через HTTPS не ответил ({e4})' if st_caa is None else 'ошибка DNS'}")
        return
    issuers = [v.split(";")[0].strip() or "никто (issue \";\")" for t, x in caa if t == 257
               for tag, v in [caa_value(x)] if tag in ("issue", "issuewild")]
    if issuers:
        mark("✓", "ДП5", "CAA: сертификаты выпускают только " + ", ".join(dict.fromkeys(issuers)))
    else:
        info("ДП5", "CAA нет — по желанию: запись ограничивает, кто выпускает сертификаты на домен. Ставь только "
                    "со всеми центрами сертификации своего хостинга и CDN, иначе продление сломается")


def domain_expiry_verdict(reg: str, raw: str, now: datetime | None = None) -> tuple[str, str]:
    """Дата окончания домена из RDAP → (знак, текст) для ДП6: ≤7 дней — ✗, ≤30 — «!»."""
    when = parse_day(raw)
    if not when:
        return "?", f"RDAP отдал дату окончания в непонятном виде («{raw[:40]}») — смотри в кабинете регистратора"
    left, date = days_left(when, now), when.strftime("%d.%m.%Y")
    if left < 0:
        return "✗", f"срок домена {reg} истёк {date} — продли немедленно, пока его не перекупили"
    if left <= 7:
        return "✗", f"домен {reg} истекает через {left} дн. ({date}) — продли сейчас и включи автопродление"
    if left <= 30:
        return "!", f"домен {reg} истекает через {left} дн. ({date}) — продли и включи автопродление с живой картой"
    return "✓", f"домен {reg} оплачен до {date} (ещё {left} дн.)"


def step_rdap(d: str, miniapp: bool, ctx: dict) -> None:
    # 1-2 requests: rdap.org -> redirect -> the zone registry server.
    reg = dns_domain(d, "срок домена не проверяется")
    if not reg or not once("rdap", reg):
        return
    zone = reg.rsplit(".", 1)[-1]
    kind, data = rdap_domain(reg)
    if kind == "none":
        mark("?", "ДП6", f"у зоны .{zone} нет RDAP (или реестр не знает домен) — срок домена и запрет переноса "
                         "проверь в кабинете регистратора")
        return
    if kind == "err":
        mark("?", "ДП6", f"RDAP не ответил ({data}) — срок домена и запрет переноса проверь в кабинете регистратора")
        return
    events = [e for e in data.get("events") or [] if isinstance(e, dict)]
    exp = next((e.get("eventDate", "") for e in events if str(e.get("eventAction", "")).lower() == "expiration"), "")
    statuses = [str(s).lower() for s in data.get("status") or []]
    if any("redemption" in s or "pending delete" in s for s in statuses):
        mark("✗", "ДП6", f"домен {reg} в периоде удаления ({', '.join(statuses)}) — срочно восстанови у регистратора")
    elif exp:
        sign, text = domain_expiry_verdict(reg, exp)
        mark(sign, "ДП6", text)
    else:
        mark("?", "ДП6", f"реестр .{zone} не отдаёт дату окончания — срок домена смотри в кабинете регистратора")
    if not statuses:
        note("реестр не сообщает статусы домена — запрет переноса проверь в кабинете регистратора")
    elif any("transfer prohibited" in s for s in statuses):
        mark("✓", "ДП6", "запрет переноса включён (" + next(s for s in statuses if "transfer prohibited" in s) + ")")
    else:
        mark("!", "ДП6", "запрета переноса нет (в статусах RDAP нет client transfer prohibited) — включи transfer "
                         "lock у регистратора: без него домен проще увести")


def hosts_in(html: str, reg: str) -> list[str]:
    """Поддомены reg, которые встречаются на странице: в ссылках, src, JSON (и с \\/\\/ вместо //)."""
    rx = re.compile(r"(?:https?:)?(?:\\?/){2}((?:[a-z0-9-]+\.)+" + re.escape(reg) + r")(?![a-z0-9.-])", re.I)
    return list(dict.fromkeys(h.lower() for h in rx.findall(html)))


def takeover_service(chain: list[str]) -> tuple | None:
    """Цель CNAME (любое звено цепочки) на известном сервисе из TAKEOVER — запись этого сервиса или None."""
    return next((svc for svc in TAKEOVER for name in chain if under(name, svc[0])), None)


def takeover_page(name: str) -> tuple[int, dict, str]:
    """Страница поддомена с чужим CNAME: сначала http (заглушки обычно там), при переходе или обрыве — https
    без проверки сертификата (на брошенном имени он чужой). Своё имя, но не проверяемый адрес: в счёт «подряд» нет."""
    c, h, body = ext_request(f"http://{to_ascii(name)}/", limit=60_000, site=True)
    if c == 0 or c in REDIRECTS:
        c2, h2, b2 = ext_request(f"https://{to_ascii(name)}/", limit=60_000, site=True, insecure=True)
        if c2:
            return c2, h2, b2
    return c, h, body


def step_takeover(d: str, miniapp: bool, ctx: dict) -> None:
    # Subdomains the script knows about: www and subdomains of the same domain from home page links (up to 8). One DoH
    # question per name (A: the answer includes the CNAME chain); GET - only if the CNAME leads to a service from TAKEOVER (up to 4 names).
    reg = dns_domain(d, "висячие CNAME не проверяются")
    if not reg:
        return
    mine = host_of(d)
    names = ([] if mine == f"www.{reg}" else [f"www.{reg}"])
    names += [h for h in hosts_in(ctx.get("home", ""), reg) if h not in (mine, reg, f"www.{reg}")]
    names = names[:8]
    if not names:
        info("А9", "других поддоменов на главной нет — остальные CNAME проверь в панели DNS")
        return
    holes, warns, unknown, probes = [], [], [], []
    for name, (st, ans, _) in zip(names, ext_all(lambda n: doh(n, "A"), names)):
        chain = [x.rstrip(".").lower() for t, x in ans if t == 5]
        if st is None or st not in (0, 3):
            unknown.append(name)
        elif st == 3 and chain:
            holes.append(f"{name} → CNAME {chain[-1]}, а цели нет в DNS (NXDOMAIN) — висячая запись: удали CNAME, "
                         "иначе имя займёт другой и получит твой поддомен с куками домена")
        elif st == 3:
            note(f"{name} — нет в DNS")
        elif chain:
            svc = takeover_service(chain)
            if svc and svc[1]:
                probes.append((name, chain[-1], svc))
    probes = probes[:4]
    for (name, target, (_, needles, sign, label)), (_, _, body) in zip(probes, ext_all(
            lambda p: takeover_page(p[0]), probes)):
        hit = next((n for n in needles if n.lower() in body.lower()), "")
        if hit:
            (holes if sign == "✗" else warns).append(
                f"{name} → CNAME {target} ({label}): заглушка «{hit}» — проекта там нет, имя можно занять: удали CNAME "
                "или верни проект")
    if holes:
        mark("✗", "А9", "; ".join(holes))
    if warns:
        mark("!", "А9", "; ".join(warns))
    if unknown:
        mark("?", "А9", f"не проверил {', '.join(unknown)}: DNS через HTTPS не ответил или ответил ошибкой")
    if not (holes or warns or unknown):
        mark("✓", "А9", f"висячих CNAME нет: {', '.join(names)} — остальные поддомены проверь в панели DNS")


# (name, function, items, not going to the site). Steps «не к сайту» (DNS, RDAP) run even after
# the site stopped responding: an expired domain is a common reason it did not open.
STEPS = [
    ("сертификат HTTPS", step_tls, "З9", False),
    ("главная: HTTPS, заголовки, CSP, куки", step_home, "З1 З2 З3 З4 З7", False),
    ("переход с http", step_http, "З1", False),
    ("служебные файлы", step_files, "А1 А2 А5", False),
    ("адреса с точкой", step_dot, "А4", False),
    ("бэкапы в корне", step_backups, "А3", False),
    ("отладка в бою", step_debug, "В5", False),
    ("GraphQL", step_graphql, "В15", False),
    ("свои скрипты: карты исходников и ключи", step_js, "А6 К4", False),
    ("чужие скрипты", step_thirdparty, "З10", False),
    ("CORS", step_cors, "З6", False),
    ("кэш CDN и куки", step_cache, "З8", False),
    ("чужое имя в Host и голый IP", step_hosthdr, "А10", False),
    ("security.txt", step_sectxt, "А8", False),
    ("www и голый домен", step_www, "—", False),
    ("почта домена: SPF, DMARC, CAA", step_mail, "ДП1 ДП2 ДП5", True),
    ("срок домена и запрет переноса (RDAP)", step_rdap, "ДП6", True),
    ("висячие CNAME поддоменов", step_takeover, "А9", True),
]


def security(d: str, miniapp: bool, api: list[str], scheme: str = "https") -> None:
    global DOM, interrupted
    print(f"\n{d}" + (" (локально, http)" if scheme == "http" else ""))
    DOM = Domain(scheme)
    ctx: dict = {"api": api}
    stopped = False
    for n, (title, fn, _items, ext) in enumerate(STEPS, 1):
        if stopped and not ext:
            continue  # site step after interruption: already counted as «?»
        print(f"  · [{n}/{len(STEPS)}] {title}…")
        try:
            fn(d, miniapp, ctx)
        except Stop as e:
            interrupted = True
            done_here = fn is step_home and ctx.get("home_code") == 0  # ✗ for the home page is already printed
            left = STEPS[n if done_here else n - 1:]
            go_on = not stopped and not ext and time.monotonic() <= DOM.deadline and any(s[3] for s in left)
            skipped = [s for s in left if s[3]] if stopped else [s for s in left if not s[3]] if go_on else left
            rest = [f"{t} ({i})" for t, _, i, _ in skipped]
            ids = [x for _, _, i, _ in skipped for x in i.split() if x != "—"]
            totals["?"] += len(ids)  # each unchecked item is a separate «?»
            print(f"  ? [—] проверка домена прервана: {e}."
                  + (f" Не проверено (или не до конца), пунктов {len(ids)}: {'; '.join(rest)}" if rest else ""))
            if go_on:
                print("      DNS и RDAP проверяю дальше: эти запросы идут не к сайту и от его ответов не зависят")
                stopped = True
                continue
            print("      то, что напечатано выше, — настоящий результат; остальное перезапусти позже "
                  "или с большим --timeout / --max-time")
            break
    DOM = None


def parse_target(raw: str) -> tuple[str, str]:
    """→ (домен[:порт], схема). http — только для localhost: боевой сайт проверяется по https."""
    x = raw.strip().rstrip("/")
    scheme = "https"
    if x.startswith("http://"):
        x = x[7:]
        if is_local(x.split("/")[0]):
            scheme = "http"
    elif x.startswith("https://"):
        x = x[8:]
    x = x.split("/")[0]
    if is_local(x):
        scheme = "http"
    return x, scheme


def service_url(raw: str, flag: str, p: argparse.ArgumentParser) -> str:
    raw = raw.strip()
    if not re.match(r"https?://[^/\s]+", raw):
        p.error(f"{flag}: нужен адрес вида https://сервер/путь, а не «{raw}»")
    if raw.startswith("http://") and not is_local(urlsplit(raw).netloc):
        p.error(f"{flag}: по http — только локальный адрес (для тестов); сервис в интернете — по https")
    return raw.rstrip("/") if flag == "--rdap" else raw


def main() -> None:
    global SHORT, TIMEOUT, MAX_TIME, WORKERS, DOH, RDAP, NO_DNS
    p = argparse.ArgumentParser(
        prog="check_site.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("domains", nargs="*",
                   help="свой домен (один или несколько), без https://; локально — http://localhost:ПОРТ")
    p.add_argument("--short", action="store_true", help="печатать только проблемы, прогресс и итог")
    p.add_argument("--miniapp", action="store_true",
                   help="сайт — Telegram Mini App: проверять frame-ancestors https://web.telegram.org без X-Frame-Options")
    p.add_argument("--api", action="append", default=[], metavar="PATH",
                   help="адрес своего API для проверки CORS, например /api/me (можно до 3 раз)")
    p.add_argument("--timeout", type=float, default=8.0, metavar="СЕК", help="таймаут одного запроса (по умолчанию 8)")
    p.add_argument("--max-time", type=float, default=150.0, metavar="СЕК",
                   help="сколько секунд максимум на один домен (по умолчанию 150)")
    p.add_argument("--workers", type=int, default=4, choices=range(1, 5), metavar="N",
                   help="сколько независимых запросов шага слать одновременно, 1–4 (по умолчанию 4; 1 — по одному)")
    p.add_argument("--doh", metavar="URL", default=os.environ.get("BESECURITY_DOH") or DOH_DEFAULT,
                   help="DNS через HTTPS, JSON (по умолчанию переменная BESECURITY_DOH или "
                        f"{DOH_DEFAULT}; подходит и https://dns.google/resolve)")
    p.add_argument("--rdap", metavar="URL", default=os.environ.get("BESECURITY_RDAP") or RDAP_DEFAULT,
                   help=f"RDAP: к адресу добавляется /domain/<домен> (по умолчанию BESECURITY_RDAP или {RDAP_DEFAULT})")
    p.add_argument("--no-dns", action="store_true",
                   help="не спрашивать DoH и RDAP: без почты домена, CAA, срока домена, CNAME и проверки доменов "
                        "чужих скриптов (ДП1–ДП6, А9, часть З10)")
    p.add_argument("--security", action="store_true", help=argparse.SUPPRESS)  # compatibility with the old command
    a = p.parse_args()
    if not a.domains:
        p.print_help()
        sys.exit(2)
    SHORT, TIMEOUT, MAX_TIME, WORKERS = a.short, max(1.0, a.timeout), max(10.0, a.max_time), a.workers
    DOH, RDAP, NO_DNS = service_url(a.doh, "--doh", p), service_url(a.rdap, "--rdap", p), a.no_dns
    targets = [parse_target(x) for x in a.domains]
    ALL_DOMAINS.extend(d for d, _ in targets)
    print("═══ ЗАЩИТА (пассивно, только GET и HEAD)")
    for d, scheme in targets:
        security(d, a.miniapp, a.api[:3], scheme)
    ext = f"; к DNS и RDAP: {ext_made}" if ext_made else ""
    print(f"\nитог: ✓ {totals['✓']}   ! {totals['!']}   ✗ {totals['✗']}   ? {totals['?']}   "
          f"(запросов: {requests_made}{ext})")
    if totals["✗"]:
        print("код выхода 1: на сайте нашлись ✗ — это находки, а не поломка скрипта")
        sys.exit(1)
    if interrupted:
        print("код выхода 3: ✗ нет, но проверка прервана — пункты «?» выше не проверены, это не «всё в порядке»")
        sys.exit(3)
    sys.exit(0)


if __name__ == "__main__":
    main()
