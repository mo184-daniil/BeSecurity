"""Тесты scripts/check_site.py на маленьких сайтах на 127.0.0.1 (helpers.LocalSite), без интернета.

Скрипт проверяет локальный сайт по http://127.0.0.1:ПОРТ — так же, как боевой, кроме HSTS, перехода с http, www,
сертификата, чужого Host и шагов DNS/RDAP. Поэтому HSTS проверяется вызовом функции check_hsts из самого скрипта,
остальное — запуском через subprocess; шаги боевого домена — в test_check_site_domain.py. Домены чужих скриптов (З10)
скрипт проверяет и локально — через заглушку DoH на 127.0.0.1 (флаг --doh или BESECURITY_DOH).
Скрипт бережёт сайт (пауза 0,3 с перед запросом), один прогон — несколько секунд, поэтому все прогоны
запускаются разом в setUpClass, а тесты только читают результаты. Содержимое «утёкших» файлов фальшивое.
"""
import contextlib
import io
import re
import unittest
from concurrent.futures import ThreadPoolExecutor

from helpers import LocalSite, doh_route, load_check_site, run_check_site

GOOD_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'self'; script-src 'self'; frame-ancestors 'none'",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Type": "text/html; charset=utf-8",
}
HOME = '<!doctype html><html><head><script src="/app.js"></script></head><body>ok</body></html>'
SECURITY_TXT = "Contact: mailto:security@example.invalid\nExpires: 2099-12-31T23:59:59Z\n"
NOT_FOUND = (404, {}, "not found")
DJANGO_404 = ("<html><body><h1>Page not found (404)</h1><p>Using the URLconf defined in <code>demo.urls</code></p>"
              "<p>You're seeing this error because you have <code>DEBUG = True</code> in your Django settings file."
              "</p></body></html>")
TP_HOME = ('<!doctype html><html><head><title>TP</title><script src="/app.js"></script>'
           '<script src="https://cdn.jsdelivr.net/npm/lib@1/lib.min.js"></script>'
           '<script src="https://unpkg.com/x@1/x.js" integrity="sha384-abc" crossorigin="anonymous"></script>'
           '<script src="https://widget.deadvendor.example/w.js"></script>'
           '<script src="https://cdn.polyfill.io/v3/polyfill.min.js"></script>'
           '<script async src="https://stats.alive.example/s.js"></script>'
           '<script src="https://gone.alive.example/old.js"></script>'
           '<link rel="stylesheet" href="https://fonts.alive.example/f.css">'
           '<link rel="icon" href="https://icons.deadvendor.example/i.png">'
           '</head><body>ok</body></html>')
# DoH stub responses. Names are in the reserved .example zone: real DNS does not know them and is not asked.
DNS_RECORDS = {
    ("cdn.jsdelivr.net", "A"): [("A", "192.0.2.1")],
    ("unpkg.com", "A"): [("A", "192.0.2.2")],
    ("widget.deadvendor.example", "A"): "NXDOMAIN",
    ("deadvendor.example", "NS"): "NXDOMAIN",
    ("stats.alive.example", "A"): [("CNAME", "edge.alive.example."), ("A", "192.0.2.10")],
    ("gone.alive.example", "A"): "NXDOMAIN",
    ("alive.example", "NS"): [("NS", "ns1.alive.example.")],
    ("fonts.alive.example", "A"): [("A", "192.0.2.11")],
}


def graphql_answer(path: str, headers):
    if headers.get("apollo-require-preflight") == "true" and "__schema" in path.replace("%5F", "_"):
        return 200, {"Content-Type": "application/json"}, '{"data":{"__schema":{"types":[{"name":"Query"}]}}}'
    return 400, {"Content-Type": "application/json"}, '{"errors":[{"message":"CSRF: preflight required"}]}'

LOCKED = (401, {"WWW-Authenticate": 'Basic realm="staging"'}, "auth required")
SPA = (200, {"Content-Type": "text/html"}, "<html>spa</html>")


def good_routes(**extra) -> dict:
    routes = {
        "/": (200, GOOD_HEADERS, HOME),
        "/app.js": (200, {"Content-Type": "text/javascript"}, "console.log('ok');"),
        "/.well-known/security.txt": (200, {"Content-Type": "text/plain"}, SECURITY_TXT),
    }
    routes.update(extra)
    return routes


def moved(path: str):
    return 302, {"Location": "https://elsewhere.example" + path}, ""


REPORT_ONLY = {k: v for k, v in GOOD_HEADERS.items() if k != "Content-Security-Policy"}
REPORT_ONLY.update({"X-Frame-Options": "DENY",
                    "Content-Security-Policy-Report-Only": "default-src 'self'; script-src 'self'"})

# site: (addresses, response to the other addresses)
SITES = {
    "good": (good_routes(), NOT_FOUND),
    "bare": (good_routes(**{"/": (200, {"Content-Type": "text/html"}, "<html>plain</html>")}), NOT_FOUND),
    "report_only": (good_routes(**{"/": (200, REPORT_ONLY, HOME)}), NOT_FOUND),
    "locked": ({}, LOCKED),
    "moved": ({"/.besecurity-*": moved("/.besecurity-x"), "/": moved("/")}, moved("/any")),
    "same_host": (good_routes(**{"/": (301, {"Location": "/ru/"}, ""), "/ru/": (200, GOOD_HEADERS, HOME)}),
                  NOT_FOUND),
    "leaky": (good_routes(**{
        "/.git/HEAD": (200, {"Content-Type": "text/plain"}, "ref: refs/heads/main\n"),
        "/.env": (200, {"Content-Type": "text/plain"}, "APP_MODE=production\nAPP_NAME=demo\n"),
    }), NOT_FOUND),
    "spa": ({"/": (200, GOOD_HEADERS, HOME), "/app.js": (200, {}, "x=1")}, SPA),
    "one_hang": (good_routes(**{"/.git/HEAD": "hang"}), NOT_FOUND),
    "all_hang": ({"/": (200, GOOD_HEADERS, HOME)}, "hang"),
    "many": (good_routes(**{
        "/.git/config": (200, {}, "[core]\n\trepositoryformatversion = 0\n"),
        "/openapi.json": (200, {"Content-Type": "application/json"}, '{"openapi": "3.0.0"}'),
        "/backup.zip": (200, {"Content-Type": "application/zip"}, "PK"),
        "/app.js.map": (200, {}, '{"version":3,"sources":["a.ts"]}'),
    }), NOT_FOUND),
    # В5: Django debug 404 page on any address, Werkzeug console, Spring Actuator.
    "debug": (good_routes(**{
        "/console": (200, {"Content-Type": "text/html"},
                     "<html><title>Console // Werkzeug Debugger</title><body>Interactive Console</body></html>"),
        "/actuator/env": (200, {"Content-Type": "application/json"}, '{"activeProfiles":[],"propertySources":[]}'),
    }), (404, {"Content-Type": "text/html"}, DJANGO_404)),
    # В15: /graphql serves the schema (only with apollo-require-preflight and a __schema query), /api/graphql is closed.
    "graphql": (good_routes(**{
        "/graphql": graphql_answer,
        "/api/graphql": (400, {"Content-Type": "application/json"},
                         '{"errors":[{"message":"GraphQL introspection is not allowed"}]}'),
    }), NOT_FOUND),
    # З8: the home page sets a cookie with Cache-Control: public, /api/ serves the cookie from the CDN cache.
    "cache": (good_routes(**{
        "/": (200, {**GOOD_HEADERS, "Set-Cookie": "ab=1; Path=/; Secure; SameSite=Lax",
                    "Cache-Control": "public, max-age=600"}, HOME),
        "/api/": (200, {"Content-Type": "application/json", "CF-Cache-Status": "HIT",
                        "Set-Cookie": "sid=s1; Path=/; Secure; HttpOnly; SameSite=Lax"}, "{}"),
    }), NOT_FOUND),
    # З10: third-party scripts; whether the domains are alive is asked of the DoH stub (DNS_RECORDS).
    "thirdparty": (good_routes(**{"/": (200, GOOD_HEADERS, TP_HOME)}), NOT_FOUND),
}

# run: (site, flags[, environment]); «{doh}» is replaced with the DoH stub address
RUNS = {
    "good": ("good", ()),
    "good_short": ("good", ("--short",)),
    "bare": ("bare", ()),
    "report_only": ("report_only", ()),
    "locked": ("locked", ()),
    "moved": ("moved", ()),
    "same_host": ("same_host", ()),
    "leaky": ("leaky", ()),
    "spa": ("spa", ()),
    "one_hang": ("one_hang", ("--timeout", "1")),
    "all_hang": ("all_hang", ("--timeout", "1", "--max-time", "60")),
    "workers1": ("many", ("--workers", "1")),
    "workers4": ("many", ("--workers", "4")),
    "debug": ("debug", ()),
    "graphql": ("graphql", ()),
    "cache": ("cache", ()),
    "thirdparty": ("thirdparty", ("--doh", "{doh}")),
    "thirdparty_w1": ("thirdparty", ("--doh", "{doh}", "--workers", "1")),
    "thirdparty_env": ("thirdparty", (), {"BESECURITY_DOH": "{doh}"}),
    "thirdparty_nodns": ("thirdparty", ("--doh", "{doh}", "--no-dns")),
}


class SiteChecks(unittest.TestCase):
    runs: dict = {}

    @classmethod
    def setUpClass(cls):
        with contextlib.ExitStack() as stack:
            sites = {name: stack.enter_context(LocalSite(routes, default))
                     for name, (routes, default) in SITES.items()}
            dns = stack.enter_context(LocalSite({"/dns-query": doh_route(DNS_RECORDS)}))
            doh = f"{dns.url}/dns-query"
            with ThreadPoolExecutor(max_workers=len(RUNS)) as pool:
                futures = {}
                for name, (site, flags, *env) in RUNS.items():
                    args = [x.replace("{doh}", doh) for x in flags]
                    extra = {k: v.replace("{doh}", doh) for k, v in (env[0] if env else {}).items()}
                    futures[name] = pool.submit(run_check_site, sites[site].url, *args, env=extra)
                cls.runs = {name: f.result() for name, f in futures.items()}

    def test_good_headers(self):
        r = self.runs["good"]
        self.assertEqual(r.code, 0, r)
        self.assertEqual((r.totals["!"], r.totals["✗"], r.totals["?"]), (0, 0, 0), r)
        for item in ("З2", "З3", "З4", "З6", "А1", "А2", "А3", "А4", "А5", "А6", "К4", "А8", "В5", "В15", "З8", "З10"):
            self.assertIn("✓", r.signs(item), f"нет ✓ по {item}\n{r}")
        self.assertIn("(локально, http)", r.out)

    def test_local_skips_prod_only_steps_without_dns(self):
        # Locally: certificate, foreign Host, mail, domain expiry and CNAME are not checked - and no requests to DoH/RDAP.
        r = self.runs["good"]
        for item in ("З9", "А10", "ДП1", "ДП2", "ДП5", "ДП6", "А9"):
            self.assertEqual(r.signs(item), [], f"{item} локально не проверяется\n{r}")
        self.assertIn("локально — почта и CAA домена не проверяются", r.out)
        self.assertIn("локально — срок домена не проверяется", r.out)
        self.assertNotIn("к DNS и RDAP", r.out)

    def test_short_hides_ok_lines_but_counts_them(self):
        r = self.runs["good_short"]
        self.assertEqual(r.code, 0, r)
        self.assertEqual(r.marks, [], r)
        self.assertEqual(r.totals, self.runs["good"].totals, r)
        steps = re.findall(r"· \[(\d+)/(\d+)\]", r.out)
        self.assertTrue(steps and all(n == t for n, t in steps[-1:]), r)  # progress reached the last step
        self.assertFalse(re.search(r"(?m)^\s+· \[\D", r.out), r)        # the «·» lines per item are hidden
        self.assertNotIn("\n      ", r.out)                              # and notes too

    def test_no_security_headers(self):
        r = self.runs["bare"]
        self.assertEqual(r.code, 1, r)  # there is a ✗ - code 1
        self.assertTrue(r.has("✗", "З2", "X-Content-Type-Options: НЕТ"), r)
        self.assertTrue(r.has("✗", "З2", "защиты от встраивания нет"), r)
        self.assertTrue(r.has("!", "З2", "Referrer-Policy: НЕТ"), r)
        self.assertTrue(r.has("!", "З3", "Content-Security-Policy нет"), r)
        self.assertTrue(r.has("!", "А6", "не нашлось своих .js"), r)
        self.assertTrue(r.has("?", "К4"), r)

    def test_csp_report_only_is_partial(self):
        r = self.runs["report_only"]
        self.assertEqual(r.code, 0, r)
        self.assertEqual(r.signs("З3"), ["!"], r)
        self.assertTrue(r.has("!", "З3", "закрыто частично"), r)
        self.assertEqual(r.totals["✗"], 0, r)

    def test_password_protected_is_question_not_hole(self):
        r = self.runs["locked"]
        self.assertEqual(r.code, 0, r)
        self.assertTrue(r.has("?", "З1", "закрыт паролем"), r)
        self.assertEqual((r.totals["✗"], r.totals["?"], r.totals["!"]), (0, 1, 0), r)

    def test_redirect_to_other_domain_is_one_warning(self):
        r = self.runs["moved"]
        self.assertEqual(r.code, 0, r)
        self.assertEqual([(s, i) for s, i, _ in r.marks if s != "✓"], [("!", "З1")], r)
        self.assertTrue(r.has("!", "З1", "elsewhere.example"), r)

    def test_same_host_redirect_is_followed(self):
        r = self.runs["same_host"]
        self.assertEqual(r.code, 0, r)
        self.assertEqual(r.signs("З3"), ["✓"], r)  # headers are taken from /ru/, not from the redirect response
        self.assertEqual(r.signs("К4"), ["✓"], r)  # /app.js was found relative to /ru/

    def test_open_git_and_env_are_holes(self):
        r = self.runs["leaky"]
        self.assertEqual(r.code, 1, r)
        self.assertTrue(r.has("✗", "А2", "/.git/HEAD"), r)
        self.assertTrue(r.has("✗", "А1", "/.env "), r)
        self.assertEqual(r.signs("А1").count("✗"), 1, r)  # /.env.local and others answer 404 - ✓

    def test_spa_fallback_is_not_a_leak(self):
        # An SPA serves its page with code 200 on any address: this is not a /.env leak but a «!» for А4.
        r = self.runs["spa"]
        self.assertEqual(r.totals["✗"], 0, r)
        self.assertEqual(r.signs("А4"), ["!"], r)

    def test_one_hanging_address_is_question(self):
        r = self.runs["one_hang"]
        self.assertEqual(r.code, 0, r)  # one hung address is «?», but not an interruption
        self.assertTrue(r.has("?", "А2", "/.git/HEAD → нет ответа"), r)
        self.assertNotIn("проверка домена прервана", r.out)

    def test_hanging_site_interrupts_with_code_3(self):
        r = self.runs["all_hang"]
        self.assertEqual(r.code, 3, r)
        self.assertTrue(r.has("?", "А1", "/.env → нет ответа"), r)
        self.assertTrue(r.has("?", "—", "проверка домена прервана: 3 запроса подряд без ответа"), r)
        self.assertEqual(r.totals["✗"], 0, r)
        self.assertGreater(r.totals["?"], 5, r)  # each unchecked item is a separate «?»
        # DNS and RDAP steps do not depend on the site: after an interruption they still run (locally - skipped with a note).
        tail = r.out.split("проверка домена прервана", 1)[1]
        self.assertIn("DNS и RDAP проверяю дальше", tail)
        self.assertIn("висячие CNAME поддоменов", tail)
        self.assertNotIn("ДП1", re.search(r"Не проверено[^\n]*", tail).group(0), r)  # their «?» were not counted

    def test_workers_do_not_change_output(self):
        # Parallel requests and strictly one by one (--workers 1) give the same output.
        one, four = self.runs["workers1"], self.runs["workers4"]
        self.assertEqual(one.code, 1, one)
        self.assertEqual(one.out, four.out)
        self.assertTrue(one.has("✗", "А2", "/.git/config"), one)
        self.assertTrue(one.has("✗", "А5", "/openapi.json"), one)
        self.assertTrue(one.has("✗", "А3", "/backup.zip"), one)
        self.assertTrue(one.has("!", "А6", "app.js.map"), one)

    def test_no_domain_exit_2(self):
        r = run_check_site()
        self.assertEqual(r.code, 2, r)

    def test_bad_service_urls_exit_2(self):
        # DoH and RDAP on the internet - only over https; over http - only a local stub.
        self.assertEqual(run_check_site("127.0.0.1:1", "--doh", "dns.example").code, 2)
        self.assertEqual(run_check_site("127.0.0.1:1", "--rdap", "http://rdap.example").code, 2)

    def test_debug_pages_found(self):
        r = self.runs["debug"]
        self.assertEqual(r.signs("В5"), ["!"], r)  # locally debug mode is «!», in production ✗ (see Domain tests)
        for text in ("Django DEBUG = True", "/console", "/actuator/env", "локально это нормально"):
            self.assertTrue(r.has("!", "В5", text), f"{text}\n{r}")
        self.assertFalse(r.has("!", "В5", "/server-status"), r)  # a 404 with the same Django page is not server-status

    def test_graphql_introspection_open(self):
        r = self.runs["graphql"]
        self.assertEqual(r.signs("В15"), ["!"], r)
        self.assertTrue(r.has("!", "В15", "схема открыта на /graphql —"), r)  # /api/graphql is closed: it is not in the list
        self.assertEqual(r.totals["✗"], 0, r)

    def test_cookie_from_cdn_cache_is_hole(self):
        r = self.runs["cache"]
        self.assertEqual(r.code, 1, r)
        self.assertTrue(r.has("✗", "З8", "/api/: ответ с кукой sid пришёл из кэша (cf-cache-status: HIT)"), r)
        self.assertTrue(r.has("!", "З8", "главная: кука ab вместе с Cache-Control: public"), r)

    def test_third_party_scripts(self):
        r = self.runs["thirdparty"]
        self.assertEqual(r.code, 1, r)
        self.assertTrue(r.has("✗", "З10", "cdn.polyfill.io — через этот домен раздавали вредоносный код"), r)
        self.assertTrue(r.has("✗", "З10", "widget.deadvendor.example: домена deadvendor.example нет в DNS — его можно "
                                          "купить"), r)
        self.assertTrue(r.has("!", "З10", "без integrity (SRI): cdn.jsdelivr.net —"), r)  # unpkg with integrity - no
        self.assertTrue(r.has("!", "З10", "gone.alive.example: такого адреса нет в DNS (домен alive.example жив)"), r)
        self.assertFalse(any("icons.deadvendor" in t or "stats.alive" in t or "fonts.alive" in t
                             for s, i, t in r.marks if i == "З10" and s != "✓"), r)
        self.assertIn("к DNS и RDAP:", r.out)

    def test_third_party_same_with_one_worker_and_env(self):
        base = self.runs["thirdparty"]
        self.assertEqual(self.runs["thirdparty_w1"].out, base.out)  # --workers 1 - the same output
        self.assertEqual(self.runs["thirdparty_env"].marks, base.marks)  # BESECURITY_DOH instead of --doh

    def test_no_dns_flag(self):
        r = self.runs["thirdparty_nodns"]
        self.assertNotIn("к DNS и RDAP", r.out)  # no requests to DoH
        self.assertTrue(r.has("✗", "З10", "cdn.polyfill.io"), r)  # the bad domain list and SRI - without DNS
        self.assertTrue(r.has("!", "З10", "cdn.jsdelivr.net"), r)
        self.assertFalse(r.has("✗", "З10", "deadvendor"), r)
        self.assertIn("--no-dns: живы ли домены чужих скриптов, не проверяю", r.out)


class Hsts(unittest.TestCase):
    """HSTS на http://localhost не проверяется (его видно только по https) — проверяем саму функцию."""

    @classmethod
    def setUpClass(cls):
        cls.cs = load_check_site()

    def hsts(self, value: str | None) -> tuple[str, str]:
        self.cs.totals.update({"✓": 0, "!": 0, "✗": 0, "?": 0})
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.cs.check_hsts({} if value is None else {"strict-transport-security": value})
        sign = next(s for s, n in self.cs.totals.items() if n)
        return sign, buf.getvalue()

    def test_max_age_zero_is_hole(self):
        sign, out = self.hsts("max-age=0")
        self.assertEqual(sign, "✗")
        self.assertIn("[З1]", out)

    def test_short_max_age_is_warning(self):
        self.assertEqual(self.hsts("max-age=86400")[0], "!")

    def test_one_year_is_ok(self):
        self.assertEqual(self.hsts("max-age=31536000; includeSubDomains")[0], "✓")

    def test_missing_or_broken_is_hole(self):
        self.assertEqual(self.hsts(None)[0], "✗")
        self.assertEqual(self.hsts("includeSubDomains")[0], "✗")


if __name__ == "__main__":
    unittest.main()
