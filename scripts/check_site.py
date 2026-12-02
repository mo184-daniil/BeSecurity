"""BeSecurity · check_site.py — пассивная проверка защиты СВОЕГО живого сайта.

Смотрит, что сайт отдаёт на самом деле, а не что написано в коде. Только GET и HEAD, ничего не меняет
и не атакует. Запускай только на своих доменах: после каждой выкладки, где менялись заголовки или адреса.

    python check_site.py example.com                 # один домен
    python check_site.py example.com app.example.com # несколько доменов
    python check_site.py example.com --short         # только проблемы, прогресс и итог (экономит токены агента)
    python check_site.py app.example.com --miniapp   # сайт — Telegram Mini App (правила фрейма другие)
    python check_site.py example.com --api /api/me   # ещё адрес своего API для проверки CORS (до 3 раз)

В Windows, если команды python нет: py check_site.py example.com
Кодировку и буфер скрипт настраивает сам: PYTHONIOENCODING и python -u не нужны, строки видны сразу,
даже если вывод перенаправлен в файл.

Что проверяет (✓ — в порядке, ! — посмотреть, ✗ — дыра, ? — не проверено), в скобках — пункт чек-листа:
  [З1] http → 301/308 на https; заголовок HSTS
  [З2] X-Content-Type-Options: nosniff; защита от встраивания во фрейм; Referrer-Policy
       Обычный сайт: CSP frame-ancestors или X-Frame-Options.
       --miniapp: нужен CSP frame-ancestors с https://web.telegram.org и НЕТ X-Frame-Options —
       иначе Mini App в Telegram Web откроется пустым окном.
  [З3] CSP главной: есть script-src (или default-src), нет голого 'unsafe-inline'
  [З4] куки, которые главная ставит без входа: Secure и SameSite (куку входа агент смотрит по коду)
  [З6] CORS: запрос с Origin: https://evil.example к главной, /api/ и адресам из --api
  [З7] (по желанию) сервер не называет себя: Server, X-Powered-By
  [А1] /.env, /.env.local, /.env.production, /config/.env, /web/.env, /backend/.env не отдаются
  [А2] /.git/config, /.git/HEAD, /.gitmodules не отдаются
  [А3] бэкапы в корне: /backup.zip, /backup.tar.gz, /backup.sql, /db.sql, /dump.sql, /database.sql,
       /site.zip, /www.zip, /<имя-домена>.zip
  [А4] случайный адрес с точкой (/.besecurity-…) не доходит до приложения: 404, 403 или обрыв
  [А5] документация API закрыта: /docs, /openapi.json, /swagger, /swagger.json, /api-docs
  [А6] карты исходников (.js.map) до 5 своих скриптов главной не лежат в открытую
  [К4] в коде главной и этих 5 скриптах нет секретных ключей (sk_live_, sk-ant-, sb_secret_, service_role…)
  [А8] /.well-known/security.txt со строками Contact: и Expires: (RFC 9116), срок не истёк
  [—]  переход www ↔ голый домен (не защита, просто один адрес вместо двух)

Сколько запросов: до ~45 на домен, пауза 0,3 с перед каждым. Таймаут одного запроса — 8 с (--timeout),
повтор — один и только если ответа не было. На домен — не больше 150 с (--max-time); 3 запроса подряд
без ответа — остаток домена пропускается. Что не успели проверить, печатается строкой «?» со списком шагов.
Перед каждым шагом печатается «· [N/9] …» — видно, что скрипт работает (и с --short тоже).

Чего скрипт НЕ проверяет: куку входа после входа (З4 — по коду), правила базы (Б1–Б5), атаки (этап 2).

Код выхода: 0 — нет ✗; 1 — есть ✗ (это находки на сайте, а не поломка скрипта); 2 — не указан домен.
Нужен Python 3.10+, без сторонних библиотек.
"""
import argparse
import random
import re
import string
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

# Консоль Windows и перенаправленный вывод по умолчанию не в UTF-8: ✓, ═ и кириллица ломаются.
# line_buffering — каждая строка уходит сразу, даже в файл или в другой процесс: прогресс виден.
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
requests_made = 0

# Секретные ключи, которым не место в браузере (К4). Публичные — Supabase anon и sb_publishable_, Firebase apiKey,
# Stripe pk_ — не ищем: они видны по замыслу.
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


class Stop(Exception):
    """Вышло время на домен или сайт перестал отвечать — оставшиеся шаги не проверяем."""


class Domain:
    def __init__(self) -> None:
        self.deadline = time.monotonic() + MAX_TIME
        self.silent_in_row = 0


DOM: Domain | None = None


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
    out["set-cookie-all"] = (h.get_all("Set-Cookie") if h is not None else None) or []  # dict склеивает повторы
    return out


def fetch(url: str, method: str = "GET", tries: int = 2, limit: int = 200_000, headers: dict | None = None,
          quiet_ok: bool = False) -> tuple[int, dict, str]:
    """Код 0 — нет ответа (сеть, TLS, таймаут). Переходы не выполняем: смотрим сам ответ.
    quiet_ok — молчание здесь нормально (закрытый порт 80, обрыв на /.адрес) и не значит «сайт лёг»."""
    global requests_made
    err = ""
    for attempt in range(tries):
        if DOM and time.monotonic() > DOM.deadline:
            raise Stop(f"вышло время на домен ({MAX_TIME:.0f} с, флаг --max-time)")
        time.sleep(0.3 if attempt == 0 else 1.0)  # бережно к своему же серверу
        requests_made += 1
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, **(headers or {})})
        try:
            with _open(req, timeout=TIMEOUT) as r:
                body = _read(r, limit, time.monotonic() + TIMEOUT * 2) if method == "GET" else b""
                if DOM:
                    DOM.silent_in_row = 0
                return r.status, _headers(r.headers), body.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if DOM:
                DOM.silent_in_row = 0
            return e.code, _headers(e.headers), ""
        except Exception as e:  # сеть, TLS, таймаут
            err = str(e) or e.__class__.__name__
    if DOM and not quiet_ok:
        DOM.silent_in_row += 1
        if DOM.silent_in_row >= 3:
            raise Stop("3 запроса подряд без ответа — сайт не отвечает или режет частые запросы")
    return 0, {}, err


def mark(sign: str, item: str, text: str) -> None:
    totals[sign] += 1
    if not SHORT or sign != "✓":
        print(f"  {sign} [{item}] {text}")


def note(text: str) -> None:
    if not SHORT:
        print(f"      {text}")


def mask(s: str) -> str:
    return s[:2] + "…" if len(s) <= 10 else s[:6] + "…(" + str(len(s)) + " зн.)"


# ─── шаги ────────────────────────────────────────────────────────────────────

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


def check_csp(h: dict) -> None:
    csp = h.get("content-security-policy", "")
    src = (re.search(r"(?:^|;)\s*script-src\s([^;]*)", csp, re.I)
           or re.search(r"(?:^|;)\s*default-src\s([^;]*)", csp, re.I))
    if not csp:
        tail = (" (есть только Report-Only — режим наблюдения, он ничего не блокирует)"
                if h.get("content-security-policy-report-only") else "")
        mark("!", "З3", f"Content-Security-Policy нет{tail} — страховка от XSS не включена")
    elif not src:
        mark("!", "З3", "CSP есть, но без script-src и default-src — скрипты с любых адресов разрешены")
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


def step_home(d: str, miniapp: bool, ctx: dict) -> None:
    # Главная: заголовки, куки и список скриптов — одним GET.
    code, h, home = fetch(f"https://{d}/")
    ctx.update(home_code=code, home_h=h, home=home)
    if code == 0:
        mark("✗", "З1", f"https://{d}/ не отвечает: {home[:100]}")
        raise Stop("главная не открылась — остальное проверять бессмысленно")
    mark("✓" if "max-age" in h.get("strict-transport-security", "") else "✗", "З1",
         f"Strict-Transport-Security: {h.get('strict-transport-security', 'НЕТ')}")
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
    # http → https. Один заход: закрытый порт 80 — тоже нормальный вариант.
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
    # Код 200 сам по себе не утечка: SPA часто отдаёт index.html на любой адрес. Утечка — содержимое файла.
    checks = [
        ("А1", ("/.env", "/.env.local", "/.env.production", "/config/.env", "/web/.env", "/backend/.env"),
         lambda b: re.search(r"(?m)^[A-Z][A-Z0-9_]{2,}=", b)),
        ("А2", ("/.git/config", "/.git/HEAD", "/.gitmodules"),
         lambda b: "[core]" in b or b.startswith("ref:") or "[submodule" in b),
        ("А5", ("/docs", "/openapi.json", "/swagger", "/swagger.json", "/api-docs"),
         lambda b: '"openapi"' in b or '"swagger"' in b or "swagger-ui" in b.lower()),
    ]
    for item, paths, is_leak in checks:
        for path in paths:
            c, _, body = fetch(f"https://{d}{path}")
            if c == 200 and is_leak(body):
                tip = " — срочно убери и перевыпусти все ключи из файла" if item == "А1" else ""
                mark("✗", item, f"{path} → {c} ОТДАЁТ СОДЕРЖИМОЕ{tip}")
            elif c == 0:
                mark("?", item, f"{path} → нет ответа ({body[:60]})")
            else:
                mark("✓", item, f"{path} → {c}")


def step_dot(d: str, miniapp: bool, ctx: dict) -> None:
    junk = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    c, h, body = fetch(f"https://{d}/.besecurity-{junk}", tries=1, limit=2000, quiet_ok=True)
    if c in (400, 403, 404, 410, 444):
        mark("✓", "А4", f"случайный адрес с точкой → {c}: до приложения не доходит")
    elif c == 0:
        mark("✓", "А4", "случайный адрес с точкой → соединение оборвано (так делает return 444 в nginx)")
    elif c == 200:
        spa = " (сайт отдаёт свою страницу на любой адрес)" if "<html" in body.lower() else ""
        mark("!", "А4", f"случайный адрес с точкой → 200{spa}: точечные адреса доходят до приложения. Пусть прокси "
                        "отдаёт 404 на /.* кроме /.well-known/ — тогда /.env и /.git не утекут и при ошибке выкладки")
    else:
        mark("!", "А4", f"случайный адрес с точкой → {c} {h.get('location', '')}".rstrip())


def step_backups(d: str, miniapp: bool, ctx: dict) -> None:
    # HEAD, чтобы не качать архив целиком; HTML-заглушка SPA с кодом 200 — не утечка.
    found_bak = []
    for path in ("/backup.zip", "/backup.tar.gz", "/backup.sql", "/db.sql", "/dump.sql", "/database.sql",
                 "/site.zip", "/www.zip", f"/{d.split('.')[0]}.zip"):
        c, hh, _ = fetch(f"https://{d}{path}", "HEAD", tries=1)
        if c == 200 and "text/html" not in hh.get("content-type", ""):
            found_bak.append(f"{path} ({hh.get('content-length', '?')} байт)")
    mark("✗" if found_bak else "✓", "А3",
         "бэкапы в корне: " + (", ".join(found_bak) + " — ОТДАЮТСЯ, удали с сервера" if found_bak
                               else "/backup.*, /db.sql, /dump.sql, /site.zip и др. не отдаются"))


def find_secrets(text: str) -> list[str]:
    out = []
    for what, rx in SECRET_JS:
        m = rx.search(text)
        if m:
            out.append(f"{what} {mask(m.group(0))}")
    return out


def step_js(d: str, miniapp: bool, ctx: dict) -> None:
    # Свои скрипты главной: открытые карты исходников (А6) и секретные ключи в коде (К4).
    home = ctx.get("home", "")
    srcs: list[str] = []
    for s in re.findall(r'<script\b[^>]*\bsrc=["\']([^"\']+\.js)(?:\?[^"\']*)?["\']', home):
        if s.startswith("//") or (s.startswith("http") and d not in s):
            continue  # чужой CDN — не наш
        url = s if s.startswith("http") else f"https://{d}{s if s.startswith('/') else '/' + s}"
        if url not in srcs:
            srcs.append(url)
    leaks = [f"код главной: {x}" for x in find_secrets(home)]
    open_maps = []
    for s in srcs[:5]:
        c, _, js = fetch(s, limit=3_000_000)
        if c == 200:
            leaks += [f"{s.rsplit('/', 1)[-1]}: {x}" for x in find_secrets(js)]
        c, _, body = fetch(s + ".map", limit=5000)
        if c == 200 and '"sources"' in body:
            open_maps.append(s.rsplit("/", 1)[-1] + ".map")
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
    else:
        mark("✓", "К4", f"секретных ключей нет в коде главной и {len(srcs[:5])} своих скриптах "
                        "(остальные страницы — по коду, агент)")


def step_cors(d: str, miniapp: bool, ctx: dict) -> None:
    holes, soft, seen = [], [], []
    for path in ["/", "/api/"] + ctx.get("api", []):
        path = path if path.startswith("/") else "/" + path
        c, h, _ = fetch(f"https://{d}{path}", headers={"Origin": EVIL}, limit=2000)
        if c == 0:
            continue
        seen.append(path)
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


def step_sectxt(d: str, miniapp: bool, ctx: dict) -> None:
    code, _, body = fetch(f"https://{d}/.well-known/security.txt")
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


STEPS = [
    ("главная: HTTPS, заголовки, CSP, куки", step_home, "З1 З2 З3 З4 З7"),
    ("переход с http", step_http, "З1"),
    ("служебные файлы", step_files, "А1 А2 А5"),
    ("адреса с точкой", step_dot, "А4"),
    ("бэкапы в корне", step_backups, "А3"),
    ("свои скрипты: карты исходников и ключи", step_js, "А6 К4"),
    ("CORS", step_cors, "З6"),
    ("security.txt", step_sectxt, "А8"),
    ("www и голый домен", step_www, "—"),
]


def security(d: str, miniapp: bool, api: list[str]) -> None:
    global DOM
    print(f"\n{d}")
    DOM = Domain()
    ctx: dict = {"api": api}
    for n, (title, fn, _items) in enumerate(STEPS, 1):
        print(f"  · [{n}/{len(STEPS)}] {title}…")
        try:
            fn(d, miniapp, ctx)
        except Stop as e:
            done_here = fn is step_home and ctx.get("home_code") == 0  # ✗ по главной уже напечатан
            rest = [f"{t} ({i})" for t, _, i in STEPS[n if done_here else n - 1:]]
            mark("?", "—", f"проверка домена прервана: {e}." + (f" Не проверено (или не до конца): {'; '.join(rest)}" if rest else ""))
            print("      то, что напечатано выше, — настоящий результат; остальное перезапусти позже "
                  "или с большим --timeout / --max-time")
            break
    DOM = None


def main() -> None:
    global SHORT, TIMEOUT, MAX_TIME
    p = argparse.ArgumentParser(
        prog="check_site.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("domains", nargs="*", help="свой домен (один или несколько), без https://")
    p.add_argument("--short", action="store_true", help="печатать только проблемы, прогресс и итог")
    p.add_argument("--miniapp", action="store_true",
                   help="сайт — Telegram Mini App: проверять frame-ancestors https://web.telegram.org без X-Frame-Options")
    p.add_argument("--api", action="append", default=[], metavar="PATH",
                   help="адрес своего API для проверки CORS, например /api/me (можно до 3 раз)")
    p.add_argument("--timeout", type=float, default=8.0, metavar="СЕК", help="таймаут одного запроса (по умолчанию 8)")
    p.add_argument("--max-time", type=float, default=150.0, metavar="СЕК",
                   help="сколько секунд максимум на один домен (по умолчанию 150)")
    p.add_argument("--security", action="store_true", help=argparse.SUPPRESS)  # совместимость со старой командой
    a = p.parse_args()
    if not a.domains:
        p.print_help()
        sys.exit(2)
    SHORT, TIMEOUT, MAX_TIME = a.short, max(1.0, a.timeout), max(10.0, a.max_time)
    domains = [x.replace("https://", "").replace("http://", "").strip("/") for x in a.domains]
    print("═══ ЗАЩИТА (пассивно, только GET и HEAD)")
    for d in domains:
        security(d, a.miniapp, a.api[:3])
    print(f"\nитог: ✓ {totals['✓']}   ! {totals['!']}   ✗ {totals['✗']}   ? {totals['?']}   (запросов: {requests_made})")
    if totals["✗"]:
        print("код выхода 1: на сайте нашлись ✗ — это находки, а не поломка скрипта")
    sys.exit(1 if totals["✗"] else 0)


if __name__ == "__main__":
    main()
