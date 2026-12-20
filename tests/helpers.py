"""Общее для тестов BeSecurity: пути, запуск скриптов, локальный сайт, временный git, фальшивые ключи.

Тесты не ходят в интернет: сайты — на 127.0.0.1, DNS через HTTPS и RDAP для check_site.py — тоже заглушки
на 127.0.0.1 (doh_route, флаги --doh и --rdap), прокси отключены, git — во временных папках.
Фальшивые ключи собираются во время теста из кусков (fake_keys) и пишутся только во временную папку:
GitHub не принимает пуш, если в репозитории лежит строка, похожая на настоящий ключ (push protection).
"""
import http.server
import importlib.util
import json
import os
import random
import re
import shutil
import string
import subprocess
import sys
import tempfile
import threading
from unittest import mock
from urllib.parse import parse_qs, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
CHECK_SITE = os.path.join(SCRIPTS, "check_site.py")
CHECK_SECRETS = os.path.join(SCRIPTS, "check_secrets.mjs")

# Script output is UTF-8 (✓, ✗, Cyrillic). A Windows console with another encoding must not crash the test run itself.
for _stream in (sys.stdout, sys.stderr):
    try:
        if (_stream.encoding or "").lower().replace("-", "") != "utf8":
            _stream.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError):
        pass


# ─── environment ──────────────────────────────────────────────────────────────

def clean_env(**extra: str) -> dict:
    """Окружение без прокси: запросы к 127.0.0.1 идут напрямую, наружу через прокси ничего не уходит.
    no_proxy=* ещё и отключает системный прокси Windows (urllib берёт его из реестра, если в окружении пусто)."""
    env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
    env.update(no_proxy="*", NO_PROXY="*", **extra)
    return env


def node_skip_reason() -> str | None:
    """None — node 18+ есть; иначе причина пропуска теста."""
    node = shutil.which("node")
    if not node:
        return "node не найден в PATH — тесты check_secrets.mjs пропущены (нужен Node 18+)"
    try:
        out = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=30).stdout
        major = int(re.match(r"v(\d+)", out.strip()).group(1))
    except (OSError, AttributeError, ValueError, subprocess.SubprocessError):
        return "node не запустился — тесты check_secrets.mjs пропущены"
    return None if major >= 18 else f"node {out.strip()} старше 18 — тесты check_secrets.mjs пропущены"


def git_skip_reason() -> str | None:
    if not shutil.which("git"):
        return "git не найден в PATH — тесты истории git и хука пропущены"
    try:
        subprocess.run(["git", "--version"], capture_output=True, check=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return "git не запустился — тесты истории git и хука пропущены"
    return None


def find_sh() -> str | None:
    """POSIX sh для команд из шапки check_secrets.mjs. В Windows — только sh из Git for Windows
    (C:\\Windows\\System32\\bash.exe — это WSL с другой файловой системой, он не подходит)."""
    if os.name != "nt":
        return shutil.which("sh")
    if not shutil.which("git"):
        return None
    try:
        exec_path = subprocess.run(["git", "--exec-path"], capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    d = os.path.abspath(exec_path)
    for _ in range(5):  # …/Git/mingw64/libexec/git-core → …/Git
        # bin\sh.exe is a Git wrapper, it adds its own mkdir, grep and chmod to PATH itself.
        for rel in (("bin", "sh.exe"), ("bin", "bash.exe"), ("usr", "bin", "sh.exe"), ("usr", "bin", "bash.exe")):
            cand = os.path.join(d, *rel)
            if os.path.isfile(cand):
                return cand
        d = os.path.dirname(d)
    return None


def sh_env(env: dict, sh: str) -> dict:
    """Окружение для sh: в Windows впереди PATH — usr\bin из Git for Windows (mkdir, grep, chmod)."""
    if os.name != "nt":
        return env
    git_root = os.path.dirname(os.path.dirname(sh))
    if os.path.basename(os.path.dirname(sh)).lower() == "bin" and os.path.basename(git_root).lower() == "usr":
        git_root = os.path.dirname(git_root)
    usr_bin = os.path.join(git_root, "usr", "bin")
    return {**env, "PATH": usr_bin + os.pathsep + env.get("PATH", "")} if os.path.isdir(usr_bin) else env


def key_of(kind: str, seed: int = 20261203) -> str:
    """Фальшивый ключ нужного типа из fake_keys: key_of("GitLab")."""
    return dict(fake_keys(seed))[kind]


def find_powershell() -> str | None:
    return shutil.which("pwsh") or (shutil.which("powershell") if os.name == "nt" else None)


def run(cmd: list[str], cwd: str | None = None, env: dict | None = None, timeout: float = 120,
        stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, env=env if env is not None else clean_env(), input=stdin,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


# ─── check_site.py ───────────────────────────────────────────────────────────

MARK = re.compile(r"^\s+([✓!✗?]) \[([^\]]+)\] (.*)$")
TOTAL = re.compile(r"итог: ✓ (\d+)\s+! (\d+)\s+✗ (\d+)\s+\? (\d+)")


class SiteRun:
    """Результат check_site.py: code — код выхода, marks — [(знак, ID, текст)], totals — итог по знакам."""

    def __init__(self, proc: subprocess.CompletedProcess):
        self.code = proc.returncode
        self.out = proc.stdout
        self.err = proc.stderr
        self.marks = [m.groups() for m in map(MARK.match, self.out.splitlines()) if m]
        t = TOTAL.search(self.out)
        self.totals = dict(zip("✓!✗?", map(int, t.groups()))) if t else {}

    def signs(self, item: str) -> list[str]:
        return [s for s, i, _ in self.marks if i == item]

    def has(self, sign: str, item: str, text: str = "") -> bool:
        return any(s == sign and i == item and text in t for s, i, t in self.marks)

    def __str__(self) -> str:  # for test error messages
        return f"код выхода {self.code}\n{self.out}\n{self.err}"


def run_check_site(*args: str, timeout: float = 120, env: dict | None = None) -> SiteRun:
    return SiteRun(run([sys.executable, CHECK_SITE, *args], env=clean_env(**(env or {})), timeout=timeout))


def load_check_site():
    """check_site.py как модуль — для проверки отдельных функций и шагов в этом же процессе.
    Загружается в окружении без прокси (как clean_env): urllib читает прокси при загрузке модуля,
    и запросы к 127.0.0.1 должны идти напрямую. Окружение после загрузки возвращается как было."""
    spec = importlib.util.spec_from_file_location("check_site_under_test", CHECK_SITE)
    mod = importlib.util.module_from_spec(spec)
    with mock.patch.dict(os.environ, clean_env(), clear=True):
        spec.loader.exec_module(mod)
    return mod


# DNS over HTTPS response in the Cloudflare and Google JSON format: {"Status": 0, "Answer": [{"type": 16, "data": …}]}.
DNS_TYPES = {"A": 1, "NS": 2, "CNAME": 5, "MX": 15, "TXT": 16, "AAAA": 28, "CAA": 257}


def doh_route(records: dict):
    """Маршрут LocalSite, который отвечает как DoH. records: (имя, тип) → список [(тип, data)] (Status 0),
    (Status, [(тип, data)]), "NXDOMAIN", "SERVFAIL" или "hang". Нет в records — Status 0 без ответа."""
    def answer(path: str, headers) -> tuple | str:
        q = parse_qs(urlsplit(path).query)
        name = q.get("name", [""])[0].rstrip(".").lower()
        spec = records.get((name, q.get("type", [""])[0].upper()))
        if spec == "hang":
            return "hang"
        if spec is None:
            status, ans = 0, []
        elif spec == "NXDOMAIN":
            status, ans = 3, []
        elif spec == "SERVFAIL":
            status, ans = 2, []
        elif isinstance(spec, tuple):
            status, ans = spec
        else:
            status, ans = 0, spec
        body = {"Status": status, "Question": [{"name": name}],
                "Answer": [{"name": name, "type": DNS_TYPES[t], "TTL": 300, "data": data} for t, data in ans]}
        return 200, {"Content-Type": "application/dns-json"}, json.dumps(body)
    return answer


class LocalSite:
    """Маленький сайт на 127.0.0.1 и свободном порту, в потоке. routes: путь → (код, заголовки, тело),
    "hang" — соединение принято, ответа нет (зависший адрес), или функция (путь с ?запросом, заголовки) → одно
    из этого. default — ответ на остальные пути. Пути вида "/.besecurity-*" (случайный адрес с точкой) задаются
    ключом "/.besecurity-*". hits — список (метод, путь, заголовки) всех запросов."""

    def __init__(self, routes: dict, default=(404, {}, b"not found")):
        self.routes, self.default = routes, default
        self.release = threading.Event()
        self.hits: list[tuple[str, str, dict]] = []
        site = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def _answer(self, with_body: bool) -> None:
                site.hits.append((self.command, self.path, dict(self.headers)))
                path = self.path.split("?", 1)[0]
                spec = site.routes.get(path)
                if spec is None and path.startswith("/.besecurity-"):
                    spec = site.routes.get("/.besecurity-*")
                spec = site.default if spec is None else spec
                if callable(spec):
                    spec = spec(self.path, self.headers)
                if spec == "hang":
                    site.release.wait(60)  # the client will drop on its own timeout
                    self.close_connection = True
                    return
                code, headers, body = spec
                if isinstance(body, str):
                    body = body.encode("utf-8")
                self.send_response(code)
                for k, v in headers.items():
                    for one in (v if isinstance(v, list) else [v]):
                        self.send_header(k, one)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if with_body:
                    self.wfile.write(body)

            def do_GET(self):  # noqa: N802
                self._answer(True)

            def do_HEAD(self):  # noqa: N802
                self._answer(False)

            def log_message(self, *a):  # silence in the test output
                pass

        class Server(http.server.ThreadingHTTPServer):
            daemon_threads = True
            block_on_close = False

            def handle_error(self, request, client_address):  # the client closed the connection on timeout - normal
                pass

        self.server = Server(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self) -> "LocalSite":
        self.thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self.release.set()
        self.server.shutdown()
        self.server.server_close()


# ─── temporary git ───────────────────────────────────────────────────────────

class TempGit:
    """Временная папка для check_secrets.mjs и, по желанию, git-репозиторий в ней. Глобальные и системные
    настройки git пользователя (хуки, подпись коммитов) не действуют; выше папки git репозиторий не ищет."""

    def __init__(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="besecurity-test-")
        self.base = os.path.realpath(self.tmp.name)
        self.path = os.path.join(self.base, "project")
        home = os.path.join(self.base, "home")
        os.makedirs(self.path)
        os.makedirs(home)
        gitconfig = os.path.join(home, ".gitconfig")
        open(gitconfig, "w").close()
        self.env = clean_env(
            HOME=home, XDG_CONFIG_HOME=home,
            GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=gitconfig,
            GIT_CEILING_DIRECTORIES=self.base,
            GIT_AUTHOR_NAME="BeSecurity test", GIT_AUTHOR_EMAIL="test@example.invalid",
            GIT_COMMITTER_NAME="BeSecurity test", GIT_COMMITTER_EMAIL="test@example.invalid",
            GIT_TERMINAL_PROMPT="0",
        )

    def __enter__(self) -> "TempGit":
        return self

    def __exit__(self, *exc) -> None:
        self.cleanup()

    def cleanup(self) -> None:
        # Git makes object files read-only - on Windows they must be unlocked before deletion.
        def unlock(func, p, _exc):
            os.chmod(p, 0o700)
            func(p)
        if sys.version_info >= (3, 12):
            shutil.rmtree(self.base, onexc=unlock)
        else:
            shutil.rmtree(self.base, onerror=unlock)
        try:
            self.tmp.cleanup()
        except OSError:
            pass

    def write(self, rel: str, text: str | bytes) -> str:
        full = os.path.join(self.path, *rel.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        if isinstance(text, str):
            text = text.encode("utf-8")
        with open(full, "wb") as f:  # line endings as is (\n), without replacing with \r\n
            f.write(text)
        return full

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        p = run(["git", *args], cwd=self.path, env=self.env)
        if check and p.returncode != 0:
            raise AssertionError(f"git {' '.join(args)} → {p.returncode}\n{p.stdout}\n{p.stderr}")
        return p

    def init(self) -> None:
        self.git("-c", "init.defaultBranch=main", "init", "-q")

    def commit_all(self, msg: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "--no-verify", "-m", msg)

    def secrets(self, *args: str) -> subprocess.CompletedProcess:
        return run(["node", CHECK_SECRETS, *args], cwd=self.path, env=self.env)


# ─── fake keys ─────────────────────────────────────────────────────────

# How check_secrets.mjs filters out examples (EXAMPLE_VALUE): a key built here must not fall under that.
_EXAMPLE = re.compile(r"EXAMPLE|x{4,}|\*{3,}|…|\.\.\.|<|>|your[_-]?|change[_-]?me|placeholder|dummy|sample|"
                      r"redacted|replace[_-]?me|insert[_-]?|test", re.I)


class KeyMaker:
    """Случайные, но воспроизводимые (seed) значения ключей. Без x и X: «xxxx» скрипт считает заглушкой."""

    ALNUM = "".join(c for c in string.ascii_letters + string.digits if c not in "xX")
    LETTERS = "".join(c for c in string.ascii_letters if c not in "xX")

    def __init__(self, seed: int = 20261203) -> None:
        self.r = random.Random(seed)

    def s(self, n: int, alphabet: str = ALNUM) -> str:
        while True:
            v = "".join(self.r.choice(alphabet) for _ in range(n))
            if not _EXAMPLE.search(v) and len(set(v)) >= 6:
                return v


def fake_secret_lines(seed: int = 20261203) -> list[tuple[str, str]]:
    """[(тип, строка файла)] — ключи по префиксу (fake_keys) в строке `value_NN = "…"` и секреты, которые
    check_secrets.mjs ловит по имени переменной: ЮKassa, CloudPayments, общий шаблон (*TOKEN*, *API_KEY*)."""
    k = KeyMaker(seed + 1)
    lines = [(what, f'value_{n:02d} = "{key}"') for n, (what, key) in enumerate(fake_keys(seed), 1)]
    return lines + [
        ("строка базы", 'DATABASE_URL = "postgres' + 'ql://app:' + k.s(18) + '@db.internal:5432/app"'),
        ("ЮKassa", 'YOOKASSA_SECRET_KEY = "live_' + k.s(32) + '"'),
        ("CloudPayments", "cloudpayments_api_secret: '" + k.s(32) + "'"),
        ("общий, в кавычках", 'NOWPAYMENTS_API_KEY = "' + k.s(31) + '7"'),  # a digit is needed by the common pattern
        ("общий, без кавычек", "hetzner_token: " + k.s(39) + "4"),
        ("закрытый ключ", "-----BEGIN " + "OPENSSH PRIVATE" + " KEY-----"),
    ]


def fake_keys(seed: int = 20261203) -> list[tuple[str, str]]:
    """[(тип, ключ)] — по одному на каждый формат, который ловит check_secrets.mjs по префиксу.
    Префиксы склеены из кусков, чтобы в исходнике теста не было ни одной цельной строки формата ключа."""
    k = KeyMaker(seed)
    hexd = "0123456789abcdef"
    u = string.ascii_uppercase.replace("X", "") + string.digits

    def jwt_service_role() -> str:
        import base64
        b64 = lambda raw: base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")  # noqa: E731
        head = b64('{"alg":"HS256","typ":"JWT"}')
        for pad in range(3):  # «role» must land on the same base64 boundary that the pattern looks for
            body = b64('{"iss":"supabase","ref":"' + "q" * (20 + pad) + '","ro' + 'le":"service_' + 'role"}')
            if "cm9sZSI6InNlcnZpY2Vfcm9sZS" in body:
                return f"{head}.{body}.{k.s(43)}"
        raise AssertionError("не удалось собрать JWT service_role")

    return [
        ("AWS", "AK" + "IA" + k.s(16, u)),
        ("Anthropic", "sk-" + "ant-" + "api03-" + k.s(40)),
        ("OpenAI", "sk-" + "proj-" + k.s(48)),
        ("GitHub classic", "gh" + "p_" + k.s(36)),
        ("GitHub fine-grained", "github" + "_pat_" + k.s(22) + "_" + k.s(59)),
        ("GitLab", "gl" + "pat-" + k.s(20)),
        ("Groq", "gs" + "k_" + k.s(52)),
        ("Hugging Face", "hf" + "_" + k.s(34, KeyMaker.LETTERS)),
        ("Perplexity", "pp" + "lx-" + k.s(48)),
        ("Telegram", k.s(10, string.digits) + ":" + "AA" + k.s(33)),
        ("Slack", "xo" + "xb-" + k.s(12, string.digits) + "-" + k.s(24)),
        ("Google API", "AI" + "za" + k.s(35)),
        ("Google OAuth", "GOC" + "SPX-" + k.s(28)),
        ("Stripe", "sk" + "_li" + "ve_" + k.s(24)),
        ("Paddle", "pdl" + "_live" + "_apikey_" + k.s(30)),
        ("Webhook", "wh" + "sec_" + k.s(32)),
        ("Resend", "re" + "_" + k.s(8) + "_" + k.s(24)),
        ("SendGrid", "S" + "G." + k.s(22) + "." + k.s(43)),
        ("npm", "np" + "m_" + k.s(36)),
        ("PyPI", "py" + "pi-" + "AgEIcHlwaS5vcmc" + k.s(60)),
        ("DigitalOcean", "do" + "p_v1_" + k.s(64, hexd)),
        ("Notion", "nt" + "n_" + k.s(11, string.digits) + k.s(35)),
        ("Linear", "lin" + "_api_" + k.s(40)),
        ("Supabase service_role", jwt_service_role()),
        ("Supabase secret", "sb" + "_secret_" + k.s(32)),
    ]
