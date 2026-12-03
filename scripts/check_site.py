"""BeSecurity · check_site.py — пассивная проверка защиты СВОЕГО живого сайта.

Смотрит, что сайт отдаёт на самом деле, а не что написано в коде. Только GET и HEAD, ничего не меняет
и не атакует. Запускай только на своих доменах: после каждой выкладки, где менялись заголовки или адреса.

    python check_site.py example.com                 # один домен
    python check_site.py example.com app.example.com # несколько доменов
    python check_site.py example.com --short         # только проблемы, прогресс и итог (экономит токены агента)
    python check_site.py app.example.com --miniapp   # сайт — Telegram Mini App (правила фрейма другие)
    python check_site.py example.com --api /api/me   # ещё адрес своего API для проверки CORS (до 3 раз)
    python check_site.py http://localhost:8000       # своё приложение, запущенное локально (до выкладки)

В Windows, если команды python нет: py check_site.py example.com
Кодировку и буфер скрипт настраивает сам: PYTHONIOENCODING и python -u не нужны, строки видны сразу,
даже если вывод перенаправлен в файл.

Один домен — до 150 с (--max-time). Агенту: запускай по одному домену на команду и с таймаутом команды
10 минут (в Claude Code — timeout 600000) или в фоне: стандартные 2 минуты терминала проверку оборвут.

Что проверяет (✓ — в порядке, ! — посмотреть, ✗ — дыра, ? — не проверено), в скобках — пункт чек-листа:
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
  [—]  переход www ↔ голый домен (не защита, просто один адрес вместо двух; только для домена второго уровня)

Локально (http://localhost:ПОРТ, http://127.0.0.1:ПОРТ): те же шаги, кроме HSTS, перехода с http и www —
их видно только на боевом домене. Так правку заголовков можно сверить до выкладки.

Сколько запросов: до ~45 на домен, пауза 0,3 с перед каждым. Независимые запросы одного шага (служебные файлы,
бэкапы, свои скрипты, CORS) идут до 4 одновременно (--workers, 1 — строго по одному, как раньше); вывод от этого
не меняется: строки печатаются в том же порядке, а «подряд без ответа» считается в порядке списка адресов.
Таймаут одного запроса — 8 с (--timeout), повтор — один и только если ответа не было. На домен — не больше 150 с
(--max-time); 3 запроса подряд без ответа — остаток домена пропускается. Что не успели проверить, печатается
строкой «?» со списком пунктов, и каждый непроверенный пункт считается в итоге отдельным «?».
Перед каждым шагом печатается «· [N/9] …» — видно, что скрипт работает (и с --short тоже).

Чего скрипт НЕ проверяет: куку входа после входа (З4 — по коду), правила базы (Б1–Б5), атаки (этап 2).

Код выхода: 0 — всё проверено, ✗ нет; 1 — есть ✗ (это находки на сайте, а не поломка скрипта);
2 — не указан домен; 3 — ✗ нет, но проверка домена прервана: часть пунктов не проверена («?»).
Нужен Python 3.10+, без сторонних библиотек.
"""
import argparse
import random
import re
import string
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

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
WORKERS = 4                  # сколько независимых запросов шага идут одновременно (--workers)
requests_made = 0
_count_lock = threading.Lock()
interrupted = False          # проверка хотя бы одного домена прервана → код выхода 3, если нет ✗
ALL_DOMAINS: list[str] = []  # все домены из команды: переход на них — «в области»
HSTS_MIN = 15768000          # полгода, порог MDN HTTP Observatory
REDIRECTS = (301, 302, 303, 307, 308)
LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]", "::1")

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
    def __init__(self, scheme: str = "https") -> None:
        self.deadline = time.monotonic() + MAX_TIME
        self.silent_in_row = 0
        self.scheme = scheme  # http — только для своего приложения на localhost


DOM: Domain | None = None


def u(d: str, path: str = "/") -> str:
    """Адрес на проверяемом домене: https://домен/путь (локально — http://localhost:порт/путь)."""
    return f"{DOM.scheme if DOM else 'https'}://{d}{path}"


def host_of(d: str) -> str:
    return (urlsplit(f"//{d}").hostname or d).lower()


def is_local(d: str) -> bool:
    return host_of(d) in LOCAL_HOSTS or d.startswith("[::1]")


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


def _request(url: str, method: str = "GET", tries: int = 2, limit: int = 200_000, headers: dict | None = None,
             abort: threading.Event | None = None) -> tuple[int, dict, str] | None:
    """Сам запрос с повтором, без счёта «подряд без ответа» (его ведёт _count в главном потоке).
    Может идти в потоке. None — запрос отменён (abort): его результат уже никому не нужен."""
    global requests_made
    err = ""
    for attempt in range(tries):
        if DOM and time.monotonic() > DOM.deadline:
            raise Stop(f"вышло время на домен ({MAX_TIME:.0f} с, флаг --max-time)")
        if abort is not None and abort.is_set():
            return None
        time.sleep(0.3 if attempt == 0 else 1.0)  # бережно к своему же серверу
        with _count_lock:
            requests_made += 1
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, **(headers or {})})
        try:
            with _open(req, timeout=TIMEOUT) as r:
                body = _read(r, limit, time.monotonic() + TIMEOUT * 2) if method == "GET" else b""
                return r.status, _headers(r.headers), body.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, _headers(e.headers), ""
        except Exception as e:  # сеть, TLS, таймаут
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
          quiet_ok: bool = False) -> tuple[int, dict, str]:
    """Код 0 — нет ответа (сеть, TLS, таймаут). Переходы не выполняем: смотрим сам ответ.
    quiet_ok — молчание здесь нормально (закрытый порт 80, обрыв на /.адрес) и не значит «сайт лёг»."""
    res = _request(url, method, tries, limit, headers)
    _count(res[0], quiet_ok)
    return res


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
            res = fut.result()  # Stop из потока (вышло время на домен) поднимается здесь, в порядке списка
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


def mask(s: str) -> str:
    # Правило набора: тип и первые 4 символа.
    return s[:2] + "…" if len(s) <= 10 else s[:4] + "…(" + str(len(s)) + " зн.)"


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


def step_home(d: str, miniapp: bool, ctx: dict) -> None:
    # Главная: заголовки, куки и список скриптов — одним GET. Переход внутри того же домена (/ → /ru/)
    # проходим (до 3 раз), чтобы оценить настоящую страницу, а не ответ-переадресацию.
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
    # http → https. Один заход: закрытый порт 80 — тоже нормальный вариант.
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
    # Код 200 сам по себе не утечка: SPA часто отдаёт index.html на любой адрес. Утечка — содержимое файла.
    checks = [
        ("А1", ("/.env", "/.env.local", "/.env.production", "/config/.env", "/web/.env", "/backend/.env"),
         lambda b: re.search(r"(?m)^[A-Z][A-Z0-9_]{2,}=", b)),
        ("А2", ("/.git/config", "/.git/HEAD", "/.gitmodules"),
         lambda b: "[core]" in b or b.startswith("ref:") or "[submodule" in b),
        ("А5", ("/docs", "/openapi.json", "/swagger", "/swagger.json", "/api-docs"),
         lambda b: '"openapi"' in b or '"swagger"' in b or "swagger-ui" in b.lower()),
    ]
    jobs = [(item, path, is_leak) for item, paths, is_leak in checks for path in paths]
    # Запросы идут параллельно (fetch_all), строки — в порядке списка: А1, А2, А5.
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
    # HEAD, чтобы не качать архив целиком; HTML-заглушка SPA с кодом 200 — не утечка.
    found_bak = []
    paths = ("/backup.zip", "/backup.tar.gz", "/backup.sql", "/db.sql", "/dump.sql", "/database.sql",
             "/site.zip", "/www.zip", f"/{host_of(d).split('.')[0]}.zip")
    for (c, hh, _), path in zip(fetch_all([{"url": u(d, p), "method": "HEAD", "tries": 1} for p in paths]), paths):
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
    if ctx.get("moved") or ctx.get("locked"):
        note("главная перенаправляет или закрыта паролем — свои скрипты не ищу (А6, К4 смотри на основном домене)")
        return
    home = ctx.get("home", "")
    base = ctx.get("home_url") or u(d)
    srcs: list[str] = []
    for s in re.findall(r'<script\b[^>]*\bsrc=["\']([^"\']+\.js)(?:\?[^"\']*)?["\']', home):
        if s.startswith("//") or (s.startswith("http") and d not in s):
            continue  # чужой CDN — не наш
        url = urljoin(base, s)
        if url not in srcs:
            srcs.append(url)
    leaks = [f"код главной: {x}" for x in find_secrets(home)]
    open_maps = []
    # По каждому скрипту: сам .js (ключи) и его .js.map — тот же порядок, что при запросах по одному.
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


def step_cors(d: str, miniapp: bool, ctx: dict) -> None:
    holes, soft, seen = [], [], []
    paths = [p if p.startswith("/") else "/" + p for p in ["/", "/api/"] + ctx.get("api", [])]
    reqs = [{"url": u(d, p), "headers": {"Origin": EVIL}, "limit": 2000} for p in paths]
    for (c, h, _), path in zip(fetch_all(reqs), paths):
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
    # Пара с www бывает только у домена второго уровня (example.com ↔ www.example.com). У поддомена
    # (test.example.com) и у localhost её нет — www.test.example.com не проверяем.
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


def security(d: str, miniapp: bool, api: list[str], scheme: str = "https") -> None:
    global DOM, interrupted
    print(f"\n{d}" + (" (локально, http)" if scheme == "http" else ""))
    DOM = Domain(scheme)
    ctx: dict = {"api": api}
    for n, (title, fn, _items) in enumerate(STEPS, 1):
        print(f"  · [{n}/{len(STEPS)}] {title}…")
        try:
            fn(d, miniapp, ctx)
        except Stop as e:
            interrupted = True
            done_here = fn is step_home and ctx.get("home_code") == 0  # ✗ по главной уже напечатан
            left = STEPS[n if done_here else n - 1:]
            rest = [f"{t} ({i})" for t, _, i in left]
            ids = [x for _, _, i in left for x in i.split() if x != "—"]
            totals["?"] += len(ids)  # каждый непроверенный пункт — отдельный «?»
            print(f"  ? [—] проверка домена прервана: {e}."
                  + (f" Не проверено (или не до конца), пунктов {len(ids)}: {'; '.join(rest)}" if rest else ""))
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


def main() -> None:
    global SHORT, TIMEOUT, MAX_TIME, WORKERS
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
    p.add_argument("--security", action="store_true", help=argparse.SUPPRESS)  # совместимость со старой командой
    a = p.parse_args()
    if not a.domains:
        p.print_help()
        sys.exit(2)
    SHORT, TIMEOUT, MAX_TIME, WORKERS = a.short, max(1.0, a.timeout), max(10.0, a.max_time), a.workers
    targets = [parse_target(x) for x in a.domains]
    ALL_DOMAINS.extend(d for d, _ in targets)
    print("═══ ЗАЩИТА (пассивно, только GET и HEAD)")
    for d, scheme in targets:
        security(d, a.miniapp, a.api[:3], scheme)
    print(f"\nитог: ✓ {totals['✓']}   ! {totals['!']}   ✗ {totals['✗']}   ? {totals['?']}   (запросов: {requests_made})")
    if totals["✗"]:
        print("код выхода 1: на сайте нашлись ✗ — это находки, а не поломка скрипта")
        sys.exit(1)
    if interrupted:
        print("код выхода 3: ✗ нет, но проверка прервана — пункты «?» выше не проверены, это не «всё в порядке»")
        sys.exit(3)
    sys.exit(0)


if __name__ == "__main__":
    main()
