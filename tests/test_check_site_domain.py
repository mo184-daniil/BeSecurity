"""Тесты шагов check_site.py, которые видно только на боевом домене: почта и CAA (ДП1, ДП2, ДП5), срок домена
по RDAP (ДП6), висячие CNAME (А9), сертификат (З9), чужой Host (А10), обман кэша (З8), отладка в бою (В5).

Локально скрипт эти шаги пропускает, поэтому здесь они вызываются как функции в этом же процессе:
DNS через HTTPS и RDAP — заглушки на 127.0.0.1 (helpers.doh_route, LocalSite), домены — в зарезервированных
зонах .example и .invalid, которые настоящий DNS не знает. Страница поддомена для А9 подменяется (takeover_page),
сертификат — фальшивой датой notAfter: в интернет тесты не ходят.
"""
import contextlib
import io
import json
import time
import unittest
from datetime import datetime, timedelta, timezone

from helpers import MARK, LocalSite, doh_route, load_check_site

HOME = '<!doctype html><html><head><title>Demo</title></head><body>ok</body></html>'
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def day(n: float) -> str:
    """Дата через n дней в формате RDAP."""
    return (datetime.now(timezone.utc) + timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%SZ")


def not_after(n: float) -> str:
    """notAfter сертификата через n дней, как в getpeercert(): «Jun 26 12:00:00 2027 GMT» (месяц — по-английски)."""
    t = datetime.now(timezone.utc) + timedelta(days=n)
    return f"{MONTHS[t.month - 1]} {t.day:2d} {t:%H:%M:%S %Y} GMT"


DNS = {
    # mail-good.example: SPF ~all, DMARC reject, MX, CAA. Cloudflare serves TXT in quoted chunks.
    ("mail-good.example", "TXT"): [("TXT", '"google-site-verification=abc"'),
                                   ("TXT", '"v=spf1 include:_spf.mail.example " "~all"')],
    ("_dmarc.mail-good.example", "TXT"): [("TXT", '"v=DMARC1; p=reject; rua=mailto:dmarc@mail-good.example"')],
    ("mail-good.example", "MX"): [("MX", "10 mx.mail.example.")],
    ("mail-good.example", "CAA"): [("CAA", '0 issue "letsencrypt.org"'), ("CAA", '0 issuewild "pki.goog"')],
    # mail-bad.example: two SPF records, no DMARC, no CAA. Google serves TXT without quotes.
    ("mail-bad.example", "TXT"): [("TXT", "v=spf1 include:a.example ~all"), ("TXT", "v=spf1 include:b.example -all")],
    ("_dmarc.mail-bad.example", "TXT"): "NXDOMAIN",
    ("mail-bad.example", "MX"): [("MX", "10 mx.mail.example.")],
    # mail-weak.example: +all and p=none without rua.
    ("mail-weak.example", "TXT"): [("TXT", "v=spf1 a mx +all")],
    ("_dmarc.mail-weak.example", "TXT"): [("TXT", "v=DMARC1; p=none")],
    ("mail-weak.example", "MX"): [("MX", "10 mx.mail.example.")],
    # nomail-ok.example: no mail, everything closed; null MX.
    ("nomail-ok.example", "TXT"): [("TXT", "v=spf1 -all")],
    ("_dmarc.nomail-ok.example", "TXT"): [("TXT", "v=DMARC1; p=reject")],
    ("nomail-ok.example", "MX"): [("MX", "0 .")],
    # nomail-open.example: no mail and nothing closed.
    ("_dmarc.nomail-open.example", "TXT"): "NXDOMAIN",
    # nomail-sends.example: no MX, but SPF allows sending (Resend and similar).
    ("nomail-sends.example", "TXT"): [("TXT", "v=spf1 include:amazonses.com ~all")],
    ("_dmarc.nomail-sends.example", "TXT"): [("TXT", "v=DMARC1; p=quarantine; rua=mailto:r@nomail-sends.example")],
    # А9: www - CNAME to the domain itself; old - CNAME to a deleted Heroku app (no target);
    # docs - CNAME to GitHub Pages («project does not exist» stub); cdn - CNAME to a live Netlify.
    ("www.site.example", "A"): [("CNAME", "site.example."), ("A", "192.0.2.20")],
    ("old.site.example", "A"): (3, [("CNAME", "gone-app.herokuapp.com.")]),
    ("docs.site.example", "A"): [("CNAME", "someone.github.io."), ("A", "192.0.2.30")],
    ("cdn.site.example", "A"): [("CNAME", "live.netlify.app."), ("A", "192.0.2.40")],
    ("www.clean.example", "A"): [("A", "192.0.2.50")],
    ("hang.example", "TXT"): "hang",
    ("_dmarc.hang.example", "TXT"): "hang",
    ("hang.example", "MX"): "hang",
    ("hang.example", "CAA"): "hang",
}


class Domain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cs = load_check_site()
        cls.stack = contextlib.ExitStack()
        cls.dns = cls.stack.enter_context(LocalSite({"/dns-query": doh_route(DNS)}))
        cls.rdap = rdap = cls.stack.enter_context(LocalSite({}))
        rdap.routes.update({
            # rdap.org answers with a redirect to the zone registry server
            "/domain/good.example": (302, {"Location": f"{rdap.url}/registry/domain/good.example"}, ""),
            "/registry/domain/good.example": rdap_json(day(400), ["client transfer prohibited", "active"]),
            "/domain/soon.example": rdap_json(day(20.5), ["active"]),
            "/domain/expiring.example": rdap_json(day(3.5), ["client transfer prohibited"]),
            "/domain/nordap.example": (404, {"Content-Type": "application/rdap+json"},
                                       '{"errorCode":404,"title":"No RDAP service is available for this resource"}'),
            "/domain/foreign.example": (302, {"Location": "http://rdap.evil.invalid/domain/foreign.example"}, ""),
            "/domain/hang.example": "hang",
        })

    @classmethod
    def tearDownClass(cls):
        cls.stack.close()

    def run_step(self, fn: str, d: str, ctx: dict | None = None, scheme: str = "https", **cfg):
        """Шаг как в прогоне домена: свежие итоги, свой DOM, DoH и RDAP — заглушки. → (метки, вывод, DOM)."""
        cs = self.cs
        cs.totals.update({"✓": 0, "!": 0, "✗": 0, "?": 0})
        cs._doh_cache.clear()
        cs._done.clear()
        settings = dict(SHORT=False, TIMEOUT=2.0, WORKERS=4, NO_DNS=False, DOH=f"{self.dns.url}/dns-query",
                        RDAP=self.rdap.url)
        settings.update(cfg)
        for k, v in settings.items():
            setattr(cs, k, v)
        cs.DOM = cs.Domain(scheme)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                getattr(cs, fn)(d, False, ctx if ctx is not None else {})
            dom = cs.DOM
        finally:
            cs.DOM = None
        out = buf.getvalue()
        return [m.groups() for m in map(MARK.match, out.splitlines()) if m], out, dom

    @staticmethod
    def has(marks, sign: str, item: str, text: str = "") -> bool:
        return any(s == sign and i == item and text in t for s, i, t in marks)

    # ─── ДП1, ДП2, ДП5: mail and CAA ─────────────────────────────────────────

    def test_mail_good(self):
        marks, out, _ = self.run_step("step_mail", "mail-good.example")
        self.assertTrue(self.has(marks, "✓", "ДП1", "SPF: v=spf1 include:_spf.mail.example ~all"), out)  # chunks joined
        self.assertTrue(self.has(marks, "✓", "ДП1", "DMARC p=reject"), out)
        self.assertTrue(self.has(marks, "✓", "ДП5", "letsencrypt.org, pki.goog"), out)
        self.assertIn("· [ДП2] у домена есть MX", out)  # «·» is informational, not counted in the total
        self.assertEqual(self.cs.totals, {"✓": 3, "!": 0, "✗": 0, "?": 0})

    def test_subdomain_checks_its_second_level_domain(self):
        marks, out, _ = self.run_step("step_mail", "app.mail-good.example")
        self.assertIn("проверяю домен mail-good.example", out)
        self.assertTrue(self.has(marks, "✓", "ДП1", "DMARC p=reject"), out)

    def test_mail_broken(self):
        marks, out, _ = self.run_step("step_mail", "mail-bad.example")
        self.assertTrue(self.has(marks, "✗", "ДП1", "SPF-записей 2"), out)
        self.assertTrue(self.has(marks, "✗", "ДП1", "DMARC нет (_dmarc.mail-bad.example)"), out)
        self.assertIn("· [ДП5] CAA нет — по желанию", out)  # no CAA is not «!»: a wrong CAA breaks renewal
        self.assertEqual(self.cs.totals["!"] + self.cs.totals["?"], 0, out)

    def test_mail_weak(self):
        marks, out, _ = self.run_step("step_mail", "mail-weak.example")
        self.assertTrue(self.has(marks, "✗", "ДП1", "с +all"), out)
        self.assertTrue(self.has(marks, "!", "ДП1", "DMARC p=none"), out)
        self.assertTrue(self.has(marks, "!", "ДП1", "нет rua="), out)

    def test_no_mail_domain_closed(self):
        marks, out, _ = self.run_step("step_mail", "nomail-ok.example")
        self.assertTrue(self.has(marks, "✓", "ДП2", "v=spf1 -all и DMARC p=reject"), out)
        self.assertTrue(self.has(marks, "✓", "ДП1", "SPF: v=spf1 -all"), out)

    def test_no_mail_domain_open(self):
        marks, out, _ = self.run_step("step_mail", "nomail-open.example")
        self.assertTrue(self.has(marks, "!", "ДП2", "v=spf1 -all (сейчас: нет SPF)"), out)
        self.assertTrue(self.has(marks, "!", "ДП2", "DMARC p=reject (сейчас: нет)"), out)
        self.assertTrue(self.has(marks, "✗", "ДП1", "DMARC нет"), out)
        self.assertFalse(any(i == "ДП1" and "SPF" in t for _, i, t in marks), out)  # ДП2 speaks about SPF, not ДП1

    def test_no_mx_but_sends_mail(self):
        marks, out, _ = self.run_step("step_mail", "nomail-sends.example")
        self.assertIn("· [ДП2] MX нет, но SPF разрешает отправку", out)
        self.assertEqual(self.cs.totals["!"] + self.cs.totals["✗"], 0, out)

    def test_doh_down_is_question_and_does_not_stop_site(self):
        start = time.monotonic()
        marks, out, dom = self.run_step("step_mail", "hang.example", TIMEOUT=1.0)
        self.assertLess(time.monotonic() - start, 15, out)  # short timeout, questions in parallel
        self.assertEqual(sorted({(s, i) for s, i, _ in marks}), [("?", "ДП1"), ("?", "ДП2"), ("?", "ДП5")], out)
        self.assertEqual(dom.silent_in_row, 0)  # a DoH failure is not «the site does not respond»

    def test_txt_and_caa_formats(self):
        self.assertEqual(self.cs.txt_value('"v=spf1 include:a" " -all"'), "v=spf1 include:a -all")
        self.assertEqual(self.cs.txt_value("v=DMARC1; p=reject"), "v=DMARC1; p=reject")
        self.assertEqual(self.cs.caa_value('0 issue "letsencrypt.org"'), ("issue", "letsencrypt.org"))
        raw = bytes([0, 5]) + b"issue" + b"pki.goog"  # general RFC 3597 form: «\# length bytes»
        self.assertEqual(self.cs.caa_value(f"\\# {len(raw)} {raw.hex(' ')}"), ("issue", "pki.goog"))

    def test_registrable_domain(self):
        r = self.cs.registrable
        self.assertEqual(r("app.example.com"), "example.com")
        self.assertEqual(r("example.com"), "example.com")
        self.assertEqual(r("shop.example.co.uk"), "example.co.uk")
        self.assertEqual(r("my-app.vercel.app"), "")  # platform domain: the records are not yours
        self.assertEqual(r("127.0.0.1"), "")

    def test_local_and_no_dns_skip_without_queries(self):
        before = len(self.dns.hits) + len(self.rdap.hits)
        marks, out, _ = self.run_step("step_mail", "127.0.0.1:8000", scheme="http")
        self.assertEqual(marks, [], out)
        self.assertIn("локально — почта и CAA домена не проверяются", out)
        marks, out, _ = self.run_step("step_rdap", "good.example", NO_DNS=True)
        self.assertEqual(marks, [], out)
        self.assertIn("--no-dns", out)
        marks, out, _ = self.run_step("step_takeover", "my-app.vercel.app")
        self.assertEqual(marks, [], out)
        self.assertIn("домене платформы vercel.app", out)
        self.assertEqual(len(self.dns.hits) + len(self.rdap.hits), before)

    # ─── ДП6: domain expiry and transfer lock ─────────────────────────────────

    def test_rdap_redirect_followed(self):
        marks, out, _ = self.run_step("step_rdap", "good.example")
        self.assertTrue(self.has(marks, "✓", "ДП6", "домен good.example оплачен до"), out)
        self.assertTrue(self.has(marks, "✓", "ДП6", "запрет переноса включён (client transfer prohibited)"), out)
        self.assertTrue(any(p.startswith("/registry/") for _, p, _ in self.rdap.hits))
        self.assertIn("application/rdap+json", next(h for _, p, h in self.rdap.hits if p.startswith("/registry/"))
                      .get("Accept", ""))

    def test_rdap_soon_and_no_transfer_lock(self):
        marks, out, _ = self.run_step("step_rdap", "soon.example")
        self.assertTrue(self.has(marks, "!", "ДП6", "истекает через 20 дн."), out)
        self.assertTrue(self.has(marks, "!", "ДП6", "запрета переноса нет"), out)

    def test_rdap_expiring_is_hole(self):
        marks, out, _ = self.run_step("step_rdap", "expiring.example")
        self.assertTrue(self.has(marks, "✗", "ДП6", "истекает через 3 дн."), out)

    def test_rdap_zone_without_rdap(self):
        marks, out, _ = self.run_step("step_rdap", "nordap.example")
        self.assertEqual([(s, i) for s, i, _ in marks], [("?", "ДП6")], out)
        self.assertTrue(self.has(marks, "?", "ДП6", "проверь в кабинете регистратора"), out)

    def test_rdap_plain_http_redirect_not_followed(self):
        marks, out, _ = self.run_step("step_rdap", "foreign.example")
        self.assertTrue(self.has(marks, "?", "ДП6", "не https, не иду"), out)

    def test_rdap_down_is_question_and_does_not_stop_site(self):
        marks, out, dom = self.run_step("step_rdap", "hang.example", TIMEOUT=1.0)
        self.assertTrue(self.has(marks, "?", "ДП6", "RDAP не ответил"), out)
        self.assertEqual(dom.silent_in_row, 0)

    def test_same_domain_checked_once_per_run(self):
        self.run_step("step_rdap", "good.example")
        cs, buf = self.cs, io.StringIO()
        cs.DOM = cs.Domain("https")
        try:
            with contextlib.redirect_stdout(buf):
                cs.step_rdap("www.good.example", False, {})  # same second-level domain, same run
        finally:
            cs.DOM = None
        self.assertIn("good.example уже проверен выше", buf.getvalue())

    def test_domain_expiry_verdict(self):
        v = self.cs.domain_expiry_verdict
        now = datetime(2026, 12, 4, tzinfo=timezone.utc)
        self.assertEqual(v("x.example", "2026-12-01T00:00:00Z", now)[0], "✗")      # already expired
        self.assertEqual(v("x.example", "2026-12-10T00:00:00.000Z", now)[0], "✗")  # 6 days
        self.assertEqual(v("x.example", "2026-12-30", now)[0], "!")                # 26 days
        self.assertEqual(v("x.example", "2027-06-01T00:00:00Z", now)[0], "✓")

    # ─── А9: dangling CNAMEs ─────────────────────────────────────────────────

    def test_dangling_cname(self):
        home = ('<a href="https://docs.site.example/start">docs</a><img src="//cdn.site.example/logo.png">'
                '<script>var api = "https:\\/\\/old.site.example\\/v1";</script><a href="https://other.example/">x</a>')
        asked = []

        def page(name):
            asked.append(name)
            return (404, {}, "<h1>404</h1><p>There isn't a GitHub Pages site here.</p>") if name.startswith("docs.") \
                else (200, {}, "<html>live site</html>")

        orig, self.cs.takeover_page = self.cs.takeover_page, page
        try:
            marks, out, dom = self.run_step("step_takeover", "site.example", {"home": home})
        finally:
            self.cs.takeover_page = orig
        self.assertTrue(self.has(marks, "✗", "А9", "old.site.example → CNAME gone-app.herokuapp.com, а цели нет в DNS"),
                        out)
        self.assertTrue(self.has(marks, "✗", "А9", "docs.site.example → CNAME someone.github.io (GitHub Pages): "
                                                   "заглушка «There isn't a GitHub Pages site here»"), out)
        self.assertFalse(any("cdn.site.example" in t or "www.site.example" in t for _, _, t in marks), out)
        self.assertEqual(sorted(asked), ["cdn.site.example", "docs.site.example"])  # the page - only for services
        self.assertFalse(any("other.example" in p for _, p, _ in self.dns.hits))  # a foreign domain was not asked
        self.assertEqual(dom.silent_in_row, 0)

    def test_no_dangling_cname(self):
        marks, out, _ = self.run_step("step_takeover", "clean.example", {"home": HOME})
        self.assertEqual([(s, i) for s, i, _ in marks], [("✓", "А9")], out)
        self.assertTrue(self.has(marks, "✓", "А9", "www.clean.example"), out)

    # ─── З9: certificate ────────────────────────────────────────────────────

    def test_certificate_expiry(self):
        v = self.cs.cert_verdict
        self.assertEqual(v(not_after(3.5))[0], "✗")
        self.assertEqual(v(not_after(15.5))[0], "!")
        sign, text = v(not_after(200.5))
        self.assertEqual(sign, "✓")
        self.assertIn("ещё 200 дн.", text)
        self.assertEqual(v(not_after(-2))[0], "✗")

    def test_certificate_errors(self):
        ssl = self.cs.ssl

        def verify_error(message):
            e = ssl.SSLCertVerificationError(1, f"[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: {message}")
            e.verify_message = message
            return self.cs.tls_error_verdict(e)

        self.assertEqual(verify_error("certificate has expired")[0], "✗")
        sign, text = verify_error("Hostname mismatch, certificate is not valid for 'site.example'.")
        self.assertEqual(sign, "✗")
        self.assertIn("не на этот домен", text)
        self.assertEqual(verify_error("self-signed certificate")[0], "✗")
        self.assertEqual(verify_error("unable to get local issuer certificate")[0], "?")
        self.assertEqual(self.cs.tls_error_verdict(TimeoutError("timed out"))[0], "?")  # network is not a hole

    def test_tls_skipped_locally(self):
        marks, out, _ = self.run_step("step_tls", "127.0.0.1:8000", scheme="http")
        self.assertEqual(marks, [], out)
        self.assertIn("сертификата нет", out)

    # ─── А10: foreign name in Host ─────────────────────────────────────────────

    def vhost(self, route) -> tuple[tuple[str, str], list]:
        with LocalSite({"/": route}) as site:
            d = site.url.split("//", 1)[1]
            self.cs.DOM = self.cs.Domain("http")
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    res = self.cs.probe_vhost(d, {"home": HOME})
            finally:
                self.cs.DOM = None
            return res, site.hits

    def test_foreign_host_serves_site(self):
        (sign, text), hits = self.vhost((200, {"Content-Type": "text/html"}, HOME))
        self.assertEqual(sign, "!")
        self.assertIn("отдаёт сам сайт", text)
        host = hits[0][2].get("Host", "")
        self.assertTrue(host.startswith("besecurity-") and host.endswith(".invalid"), host)

    def test_foreign_host_rejected(self):
        def route(path, headers):
            return (421, {}, "misdirected") if headers.get("Host", "").endswith(".invalid") else (200, {}, HOME)
        (sign, text), _ = self.vhost(route)
        self.assertEqual(sign, "✓", text)
        self.assertIn("→ 421", text)

    def test_foreign_host_reflected(self):
        def route(path, headers):
            return 301, {"Location": f"https://{headers.get('Host')}/login"}, ""
        (sign, text), _ = self.vhost(route)
        self.assertEqual(sign, "!")
        self.assertIn("попало в Location", text)

    def test_connection_dropped_is_ok(self):
        self.assertEqual(self.cs.vhost_verdict(0, {}, "", "x.invalid", HOME)[0], "✓")

    # ─── З8 and В5 in production ─────────────────────────────────────────────────────

    def test_cache_deception(self):
        cached = (200, {"Content-Type": "text/html", "CF-Cache-Status": "HIT"}, "<html>spa</html>")
        for default, expect in ((cached, True), ((404, {}, "nf"), False)):
            with LocalSite({}, default) as site:
                self.cs.DOM = self.cs.Domain("http")
                try:
                    text = self.cs.probe_deception(site.url.split("//", 1)[1])
                finally:
                    self.cs.DOM = None
            self.assertEqual(bool(text), expect, text)
            if expect:
                self.assertIn("обман кэша", text)
                paths = {p for _, p, _ in site.hits}
                self.assertEqual(len(site.hits), 2)
                self.assertEqual(len(paths), 1)  # the same random address twice
                self.assertTrue(next(iter(paths)).endswith("/check.css"))

    def test_cache_rules(self):
        problems = self.cs.cache_problems
        cookie = {"set-cookie-all": ["sid=1; Secure"]}
        self.assertEqual(len(problems([("x", {**cookie, "x-vercel-cache": "HIT"})])[0]), 1)
        self.assertEqual(len(problems([("x", {**cookie, "age": "120"})])[0]), 1)
        self.assertEqual(len(problems([("x", {**cookie, "cache-control": "public, s-maxage=60"})])[1]), 1)
        self.assertEqual(problems([("x", {**cookie, "cache-control": "private, max-age=0"})]), ([], []))
        self.assertEqual(problems([("x", {"cf-cache-status": "HIT"})]), ([], []))  # without a cookie the cache is normal

    def test_debug_in_production_is_hole(self):
        self.assertEqual(self.cs.debug_verdict(["/console — консоль Werkzeug"], local=False)[0], "✗")
        self.assertEqual(self.cs.debug_verdict(["/console — консоль Werkzeug"], local=True)[0], "!")
        dev = dict(self.cs.HOME_DEV)
        self.assertTrue(dev["next dev"].search('<script id="__NEXT_DATA__">{"buildId":"development"}</script>'))
        self.assertTrue(dev["Vite dev-сервер"].search('<script type="module" src="/@vite/client"></script>'))


def rdap_json(expiration: str, status: list[str]) -> tuple:
    return 200, {"Content-Type": "application/rdap+json"}, json.dumps({
        "objectClassName": "domain", "status": status,
        "events": [{"eventAction": "registration", "eventDate": "2020-01-01T00:00:00Z"},
                   {"eventAction": "expiration", "eventDate": expiration}]})


if __name__ == "__main__":
    unittest.main()
