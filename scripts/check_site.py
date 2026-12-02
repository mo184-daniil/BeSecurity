"""BeSecurity · check_site.py — пассивная проверка защиты СВОЕГО живого сайта.

Смотрит, что сайт отдаёт на самом деле, а не что написано в коде. Только GET и HEAD, ничего не меняет
и не атакует. Запускай только на своих доменах: после каждой выкладки, где менялись заголовки или адреса.

    python check_site.py example.com                 # один домен
    python check_site.py example.com app.example.com # несколько доменов
    python check_site.py example.com --short         # только сводка и проблемы
    python check_site.py app.example.com --miniapp   # сайт — Telegram Mini App (правила фрейма другие)

В Windows, если команды python нет: py check_site.py example.com

Что проверяет (✓ — в порядке, ! — посмотреть, ✗ — дыра), в скобках — пункт чек-листа:
  [З1] http → 301/308 на https; заголовок HSTS
  [З2] X-Content-Type-Options: nosniff; защита от встраивания во фрейм; Referrer-Policy
       Обычный сайт: CSP frame-ancestors или X-Frame-Options.
       --miniapp: нужен CSP frame-ancestors с https://web.telegram.org и НЕТ X-Frame-Options —
       иначе Mini App в Telegram Web откроется пустым окном.
  [З7] (по желанию) сервер не называет себя: Server, X-Powered-By
  [А1] /.env, /.env.local, /.env.production, /config/.env, /web/.env, /backend/.env не отдаются
  [А2] /.git/config, /.git/HEAD, /.gitmodules не отдаются
  [А3] бэкапы в корне: /backup.zip, /backup.tar.gz, /backup.sql, /db.sql, /dump.sql, /database.sql,
       /site.zip, /www.zip, /<имя-домена>.zip
  [А5] документация API закрыта: /docs, /openapi.json, /swagger, /swagger.json, /api-docs
  [А6] карты исходников (.js.map) до 5 своих скриптов главной не лежат в открытую
  [А8] /.well-known/security.txt со строками Contact: и Expires: (RFC 9116), срок не истёк
  [—]  переход www ↔ голый домен (не защита, просто один адрес вместо двух)

Сколько запросов: до 32 на домен (из них 10 HEAD), пауза 0,3 с перед каждым. Если связь оборвалась
(нет ответа), запрос повторяется до 2 раз. Чего скрипт НЕ проверяет: правило для точечных адресов
в прокси (А4), CORS (З6), куки (З4) — это ручные команды из чек-листа.

Код выхода: 0 — нет ✗, 1 — есть ✗, 2 — не указан домен.
Нужен Python 3.10+, без сторонних библиотек.
"""
import argparse
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

if hasattr(sys.stdout, "reconfigure"):  # Windows-консоль по умолчанию не печатает ✓ и ═
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

UA = "besecurity-check/1.0 (own-site passive check)"
totals = {"✓": 0, "!": 0, "✗": 0}
SHORT = False
requests_made = 0


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_open = urllib.request.build_opener(_NoRedirect).open


def fetch(url: str, method: str = "GET", tries: int = 3, timeout: int = 25) -> tuple[int, dict, str]:
    """Код 0 — нет ответа (сеть, TLS, таймаут). Переходы не выполняем: смотрим сам ответ."""
    global requests_made
    err = ""
    for attempt in range(tries):
        time.sleep(0.3 if attempt == 0 else 2.0 * attempt)  # бережно к своему же серверу
        requests_made += 1
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with _open(req, timeout=timeout) as r:
                body = r.read(200_000).decode("utf-8", "replace") if method == "GET" else ""
                return r.status, {k.lower(): v for k, v in r.headers.items()}, body
        except urllib.error.HTTPError as e:
            return e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, ""
        except Exception as e:  # сеть, TLS, таймаут
            err = str(e)
    return 0, {}, err


def mark(sign: str, item: str, text: str) -> None:
    totals[sign] += 1
    if not SHORT or sign != "✓":
        print(f"  {sign} [{item}] {text}")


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
            print("      если это Telegram Mini App — такой заголовок сломает его в Telegram Web; запусти с --miniapp")
    else:
        mark("✗", "З2", "защиты от встраивания нет: ни CSP frame-ancestors, ни X-Frame-Options")


def check_security_txt(d: str) -> None:
    code, _, body = fetch(f"https://{d}/.well-known/security.txt")
    low = body.lower()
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
    if "<html" in low[:500]:
        print("      похоже на HTML-страницу, а не текстовый файл — проверь, что отдаётся именно security.txt")


def security(d: str, miniapp: bool) -> None:
    print(f"\n{d}")
    # Главная: заголовки + список скриптов для поиска карт исходников (один GET вместо HEAD + GET).
    code, h, home = fetch(f"https://{d}/")
    if code == 0:
        mark("✗", "З1", f"https://{d}/ не отвечает: {home[:100]}")
        return
    mark("✓" if "max-age" in h.get("strict-transport-security", "") else "✗", "З1",
         f"Strict-Transport-Security: {h.get('strict-transport-security', 'НЕТ')}")
    # http → https. Один заход, короткий таймаут: закрытый порт 80 — тоже нормальный вариант.
    c80, h80, _ = fetch(f"http://{d}/", tries=1, timeout=10)
    loc = h80.get("location", "")
    if c80 in (301, 308) and loc.startswith("https://"):
        mark("✓", "З1", f"http → {c80} {loc}")
    elif c80 in (302, 303, 307) and loc.startswith("https://"):
        mark("!", "З1", f"http → {c80} {loc} — временный переход; лучше постоянный 301 или 308")
    elif c80 == 0:
        mark("!", "З1", "http:// не отвечает — если порт 80 закрыт нарочно, это нормально (HTTPS и HSTS есть выше)")
    else:
        mark("✗", "З1", f"http:// → {c80} {loc} — сайт открывается по http без перехода на https")
    mark("✓" if h.get("x-content-type-options", "").lower() == "nosniff" else "✗", "З2",
         f"X-Content-Type-Options: {h.get('x-content-type-options', 'НЕТ')}")
    check_frame(h, miniapp)
    mark("✓" if h.get("referrer-policy") else "!", "З2", f"Referrer-Policy: {h.get('referrer-policy', 'НЕТ')}")
    server = h.get("server", "")
    if server.lower().startswith(("uvicorn", "express", "werkzeug", "gunicorn")) or h.get("x-powered-by"):
        mark("!", "З7", f"(по желанию) сервер называет себя: {server} {h.get('x-powered-by', '')}".strip())

    # Служебные файлы. Код 200 сам по себе не утечка: SPA часто отдаёт index.html на любой адрес.
    # Утечка — когда в ответе содержимое файла.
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
            c, hh, body = fetch(f"https://{d}{path}")
            leak = c == 200 and bool(is_leak(body))
            if leak:
                tip = " — срочно убери и перевыпусти все ключи из файла" if item == "А1" else ""
                mark("✗", item, f"{path} → {c} ОТДАЁТ СОДЕРЖИМОЕ{tip}")
            else:
                mark("✓", item, f"{path} → {c}")

    # Бэкапы: HEAD, чтобы не качать архив целиком; HTML-заглушка SPA с кодом 200 — не утечка.
    found_bak = []
    for path in ("/backup.zip", "/backup.tar.gz", "/backup.sql", "/db.sql", "/dump.sql", "/database.sql",
                 "/site.zip", "/www.zip", f"/{d.split('.')[0]}.zip"):
        c, hh, _ = fetch(f"https://{d}{path}", "HEAD", tries=1)
        if c == 200 and "text/html" not in hh.get("content-type", ""):
            found_bak.append(f"{path} ({hh.get('content-length', '?')} байт)")
    mark("✗" if found_bak else "✓", "А3",
         "бэкапы в корне: " + (", ".join(found_bak) + " — ОТДАЮТСЯ, удали с сервера" if found_bak
                               else "/backup.*, /db.sql, /dump.sql, /site.zip и др. не отдаются"))

    # Карты исходников: по ним любой читает исходный код фронтенда с комментариями.
    srcs = []
    for s in re.findall(r'<script\b[^>]*\bsrc="([^"]+\.js)(?:\?[^"]*)?"', home):
        if s.startswith("//") or (s.startswith("http") and d not in s):
            continue  # чужой CDN — не наш
        srcs.append(s if s.startswith("http") else f"https://{d}{s if s.startswith('/') else '/' + s}")
    open_maps = []
    for s in srcs[:5]:
        c, _, body = fetch(s + ".map")
        if c == 200 and '"sources"' in body[:5000]:
            open_maps.append(s.rsplit("/", 1)[-1] + ".map")
    if open_maps:
        mark("!", "А6", f"карты исходников открыты: {', '.join(open_maps)} — убери из выкладки "
                        "(productionBrowserSourceMaps / sourcemap: false)")
    elif srcs:
        mark("✓", "А6", f"карты исходников главной не отдаются ({len(srcs[:5])} скриптов)")
    else:
        mark("!", "А6", "на главной не нашлось своих .js — карты исходников не проверены")

    check_security_txt(d)

    # www ↔ голый домен.
    other = d[4:] if d.startswith("www.") else f"www.{d}"
    c_o, h_o, _ = fetch(f"https://{other}/", "HEAD", tries=1)
    if c_o in (301, 308) and d in h_o.get("location", ""):
        mark("✓", "—", f"{other} → {c_o} {h_o.get('location', '')}")
    elif code in (301, 308) and other in h.get("location", ""):
        mark("✓", "—", f"{d} → {code} {h.get('location', '')} (основной — {other})")
    elif c_o == 0:
        mark("!", "—", f"{other} не отвечает — если этот адрес не нужен, всё в порядке")
    else:
        mark("!", "—", f"{other} → {c_o} — выбери один адрес (с www или без) и переадресуй второй")


def main() -> None:
    global SHORT
    p = argparse.ArgumentParser(
        prog="check_site.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("domains", nargs="*", help="свой домен (один или несколько), без https://")
    p.add_argument("--short", action="store_true", help="печатать только сводку и проблемы")
    p.add_argument("--miniapp", action="store_true",
                   help="сайт — Telegram Mini App: проверять frame-ancestors https://web.telegram.org без X-Frame-Options")
    p.add_argument("--security", action="store_true", help=argparse.SUPPRESS)  # совместимость со старой командой
    a = p.parse_args()
    if not a.domains:
        p.print_help()
        sys.exit(2)
    SHORT = a.short
    domains = [x.replace("https://", "").replace("http://", "").strip("/") for x in a.domains]
    print("═══ ЗАЩИТА (пассивно, только GET и HEAD)")
    for d in domains:
        security(d, a.miniapp)
    print(f"\nитог: ✓ {totals['✓']}   ! {totals['!']}   ✗ {totals['✗']}   (запросов: {requests_made})")
    sys.exit(1 if totals["✗"] else 0)


if __name__ == "__main__":
    main()
