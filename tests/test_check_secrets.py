"""Тесты scripts/check_secrets.mjs: фальшивые ключи во временной папке, обманки, история git, хук pre-commit.

Ключи собираются из кусков во время теста (helpers.fake_keys) — в репозитории их нет (GitHub push protection).
Node 18+ нет — тесты пропускаются; git нет — пропускаются тесты истории и хука.
"""
import os
import re
import shutil
import unittest

from helpers import (CHECK_SECRETS, ROOT, TempGit, fake_keys, fake_secret_lines, find_powershell, find_sh,
                     git_skip_reason, key_of, node_skip_reason, run, sh_env)

NODE_SKIP = node_skip_reason()
GIT_SKIP = git_skip_reason()
FOUND_LINE = re.compile(r"^  (\S+?):(\d+): ", re.M)


def decoy_lines() -> list[tuple[str, str]]:
    """Похоже на ключ, но не ключ: пример из документации, заглушки, чтение из окружения, путь к файлу,
    слова test и placeholder в значении. check_secrets.mjs не должен их поднимать."""
    return [
        ("пример AWS из документации", 'AWS_ACCESS_KEY_ID = "' + "AK" + "IA" + "IOSFODNN7" + "EXAMPLE" + '"'),
        ("заглушка xxxx", 'API_TOKEN = "' + "x" * 32 + '"'),
        ("заглушка GitHub", 'GITHUB_TOKEN = "' + "gh" + "p_" + "x" * 36 + '"'),
        ("os.environ", 'SECRET_KEY = os.environ["SECRET_KEY"]'),
        ("process.env", "const STRIPE_SECRET_KEY = process.env.STRIPE_SECRET_KEY_FROM_SERVER;"),
        ("путь к файлу", 'PRIVATE_KEY_PATH = "/run/secrets/stripe_private_key_2024.pem"'),
        ("относительный путь", 'SERVICE_TOKEN_FILE = "./keys/service-token-2024-prod.json"'),
        ("слово test", 'AUTH_TOKEN = "test_token_value_1234567890abcdef"'),
        ("слово placeholder", 'OPENAI_API_KEY = "placeholder_api_key_1234567890"'),
        ("your-…", 'SECRET = "your-secret-goes-here-12345"'),
        ("вызов функции", "TOKEN = get_token_from_settings_storage()"),
        ("маска с многоточием", 'ANTHROPIC_API_KEY = "' + "sk-" + "ant-" + 'api03-..."'),
        ("короткое значение", 'SECRET = "abc123"'),
    ]


def write_fixture(tg: TempGit) -> set[str]:
    """Раскладывает настоящие (фальшивые) ключи по трём файлам вперемешку с обманками и обычным кодом.
    Возвращает ожидаемые места находок «файл:строка»."""
    files = {"src/config.py": [], "web/app.js": [], "deploy/settings.yaml": []}
    names = list(files)
    for n, (_what, line) in enumerate(fake_secret_lines()):
        files[names[n % 3]].append(line)
    expected: set[str] = set()
    decoys = [line for _, line in decoy_lines()]
    for i, name in enumerate(names):
        out = ["# обычный код", "DEBUG = False"]
        for j, line in enumerate(files[name]):
            out.append(line)
            expected.add(f"{name}:{len(out)}")
            out.append(decoys[(i * 5 + j) % len(decoys)])  # a decoy right after the key
        tg.write(name, "\n".join(out) + "\n")
    tg.write("src/decoys.py", "\n".join(decoys) + "\n")
    # A binary file (has a null byte) is not read, even if it contains a key.
    tg.write("assets/blob.bin", b"\x00\x01\x02" + key_of("GitHub classic").encode() + b"\x00")
    return expected


def found_places(out: str) -> set[str]:
    return {f"{f}:{n}" for f, n in FOUND_LINE.findall(out)}


@unittest.skipIf(NODE_SKIP, NODE_SKIP or "")
class SecretsInFiles(unittest.TestCase):
    def test_finds_every_format_without_git(self):
        with TempGit() as tg:
            expected = write_fixture(tg)
            p = tg.secrets()
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertIn("истории git нет", p.stdout)
            self.assertIn(f"✗ [К1] ключи в файлах проекта: {len(expected)}", p.stdout)
            self.assertEqual(found_places(p.stdout), expected, p.stdout)

    @unittest.skipIf(GIT_SKIP, GIT_SKIP or "")
    def test_finds_every_format_in_git_repo(self):
        with TempGit() as tg:
            tg.init()
            expected = write_fixture(tg)
            # .env in .gitignore is not a finding; .env.example is an example, not a finding.
            tg.write(".gitignore", ".env\n")
            tg.write(".env", "STRIPE_KEY=" + key_of("Stripe") + "\n")
            tg.write(".env.example", "STRIPE_SECRET_KEY=\nOPENAI_API_KEY=your-key-here\n")
            p = tg.secrets()
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertIn(f"✗ [К1] ключи в файлах репозитория: {len(expected)}", p.stdout)
            self.assertEqual(found_places(p.stdout), expected, p.stdout)
            self.assertNotRegex(p.stdout, r"(?m)^  \.env", "файл из .gitignore и .env.example — не находки")

    def test_only_decoys_is_clean(self):
        with TempGit() as tg:
            tg.write("src/decoys.py", "\n".join(line for _, line in decoy_lines()) + "\n")
            p = tg.secrets()
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("✓ [К1] ключей в файлах проекта нет", p.stdout)

    def test_each_decoy_alone_is_clean(self):
        with TempGit() as tg:
            for what, line in decoy_lines():
                with self.subTest(what):
                    tg.write("one.py", line + "\n")
                    p = tg.secrets()
                    self.assertEqual(p.returncode, 0, f"{line}\n{p.stdout}")

    def test_output_is_masked(self):
        # What is found is printed as a type and the first 4 characters - the key itself does not get into the output.
        with TempGit() as tg:
            keys = [k for _, k in fake_keys()]
            tg.write("all.txt", "\n".join(f'v = "{k}"' for k in keys) + "\n")
            p = tg.secrets()
            self.assertEqual(p.returncode, 1)
            for k in keys:
                self.assertNotIn(k[6:], p.stdout)

    def test_env_files_not_opened_without_git(self):
        with TempGit() as tg:
            tg.write(".env", "STRIPE_KEY=" + key_of("Stripe") + "\n")
            tg.write("server.key", key_of("AWS") + "\n")
            p = tg.secrets()
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertIn("не открывались по имени (.env, *.pem, *.key …): 2", p.stdout)

    @unittest.skipIf(GIT_SKIP, GIT_SKIP or "")
    def test_env_file_not_ignored_is_reported_by_name(self):
        with TempGit() as tg:
            tg.init()
            tg.write(".env.local", "DEBUG=1\n")
            tg.write(".env.example", "API_KEY=\n")
            p = tg.secrets()
            self.assertEqual(p.returncode, 1, p.stdout)
            self.assertIn(".env.local: такой файл в репозиторий не кладут", p.stdout)
            self.assertNotIn(".env.example:", p.stdout)

    @unittest.skipIf(GIT_SKIP, GIT_SKIP or "")
    def test_dangerous_files_reported_by_name(self):
        bad = ["infra/terraform.tfstate", "infra/prod.tfvars", ".git-credentials", ".pgpass", ".netrc",
               ".htpasswd", ".pypirc", ".s3cfg", "rclone.conf", "vault.kdbx", "deploy.ppk", "release.jks", "id_ecdsa"]
        with TempGit() as tg:
            tg.init()
            for f in bad:
                tg.write(f, "x\n")
            tg.write("android/app/debug.keystore", "x\n")
            p = tg.secrets()
            self.assertEqual(p.returncode, 1, p.stdout)
            for f in bad:
                self.assertIn(f"{f}: такой файл в репозиторий не кладут", p.stdout)
            self.assertNotIn("debug.keystore", p.stdout)

    def test_unknown_flag_exit_2(self):
        with TempGit() as tg:
            p = tg.secrets("--bogus")
            self.assertEqual(p.returncode, 2)
            self.assertIn("Неизвестный флаг --bogus", p.stdout)


@unittest.skipIf(NODE_SKIP, NODE_SKIP or "")
@unittest.skipIf(GIT_SKIP, GIT_SKIP or "")
class SecretsInHistory(unittest.TestCase):
    """--history смотрит `git log --all` (все ветки и теги) и журнал stash."""

    def setUp(self):
        self.tg = TempGit()
        self.addCleanup(self.tg.cleanup)
        self.tg.init()
        self.tg.write("app.py", "print('hello')\n")
        self.tg.commit_all("init")
        self.keys = dict(fake_keys(seed=7))

    def history(self):
        return self.tg.secrets("--history")

    def assert_found(self, p, key: str, where: str = "") -> None:
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("✗ [К2] ключи в истории git", p.stdout)
        self.assertIn(key[:4] + "…", p.stdout)
        if where:
            self.assertIn(where, p.stdout)

    def test_no_commits_yet(self):
        with TempGit() as tg:
            tg.init()
            p = tg.secrets("--history")
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertIn("коммитов пока нет", p.stdout)

    def test_clean_history(self):
        p = self.history()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("✓ [К2] ключей в истории git нет", p.stdout)

    def test_key_committed_then_deleted(self):
        key = self.keys["GitLab"]
        self.tg.write("config.py", f'value = "{key}"\n')
        self.tg.commit_all("add config")
        self.tg.git("rm", "-q", "config.py")
        self.tg.git("commit", "-q", "--no-verify", "-m", "remove config")
        files = self.tg.secrets()
        self.assertEqual(files.returncode, 0, files.stdout)  # the files no longer contain the key...
        self.assert_found(self.history(), key, "config.py")  # ...but it stayed in the history

    def test_key_only_in_other_branch(self):
        key = self.keys["npm"]
        self.tg.git("checkout", "-q", "-b", "feature")
        self.tg.write("feature.py", f'value = "{key}"\n')
        self.tg.commit_all("feature")
        self.tg.git("checkout", "-q", "main")
        self.assertFalse(os.path.exists(os.path.join(self.tg.path, "feature.py")))
        self.assert_found(self.history(), key, "feature.py")

    def test_key_only_in_tag(self):
        key = self.keys["Linear"]
        self.tg.git("checkout", "-q", "--detach")
        self.tg.write("tagged.py", f'value = "{key}"\n')
        self.tg.commit_all("tagged")
        self.tg.git("tag", "v-old")
        self.tg.git("checkout", "-q", "main")
        self.assert_found(self.history(), key, "tagged.py")

    def test_key_in_stash_without_git_add(self):
        # A plain `git stash`: the change is not in the index - it exists only in the stash log.
        key = self.keys["Groq"]
        self.tg.write("app.py", f'print("hello")\nvalue = "{key}"\n')
        self.tg.git("stash", "-q")
        self.assertEqual(self.tg.secrets().returncode, 0)
        self.assert_found(self.history(), key, "stash@{0} app.py")

    def test_key_in_staged_stash(self):
        key = self.keys["Hugging Face"]
        self.tg.write("app.py", f'print("hello")\nvalue = "{key}"\n')
        self.tg.git("add", "app.py")
        self.tg.git("stash", "-q")
        p = self.history()
        self.assert_found(p, key, "app.py")
        self.assertEqual(p.stdout.count(key[:4] + "…"), 1, p.stdout)  # one key - one line, no repeat

    def test_key_in_older_stash_and_untracked_stash(self):
        old, new_file = self.keys["Perplexity"], self.keys["Google API"]
        self.tg.write("app.py", f'print("hello")\nvalue = "{old}"\n')
        self.tg.git("stash", "-q")  # becomes stash@{2}
        self.tg.write("draft.py", f'value = "{new_file}"\n')
        self.tg.git("stash", "-q", "-u")  # a new file is in the third parent of the stash
        self.tg.write("app.py", "print('hello again')\n")
        self.tg.git("stash", "-q")  # one more on top, without keys
        p = self.history()
        self.assert_found(p, old, "stash@{2} app.py")
        self.assert_found(p, new_file, "draft.py")
        self.assertIn("ключи в истории git: 2", p.stdout)


def hook_snippet(kind: str) -> str:
    """Команды установки хука из шапки check_secrets.mjs (bash или PowerShell) — тест проверяет ровно их."""
    with open(CHECK_SECRETS, encoding="utf-8") as f:
        head = f.read().split("import ", 1)[0]
    m = re.search(r"//   bash:\n(.*?)//   PowerShell[^\n]*\n(.*?)// Если core\.hooksPath", head, re.S)
    if not m:
        raise AssertionError("в шапке check_secrets.mjs не нашлись команды установки хука")
    block = m.group(1) if kind == "bash" else m.group(2)
    return "\n".join(re.sub(r"^//\s{5}", "", line) for line in block.splitlines())


EXISTING_HOOK = "#!/bin/sh\necho existing-hook-ran\n"
SH = find_sh()
PWSH = find_powershell()


@unittest.skipIf(NODE_SKIP, NODE_SKIP or "")
@unittest.skipIf(GIT_SKIP, GIT_SKIP or "")
class PreCommitHook(unittest.TestCase):
    """Строка хука дописывается в существующий pre-commit, не затирая его, и не дублируется при повторе."""

    def setUp(self):
        self.tg = TempGit()
        self.addCleanup(self.tg.cleanup)
        self.tg.init()
        self.tg.write(".githooks/pre-commit", EXISTING_HOOK)
        shutil.copy(CHECK_SECRETS, os.path.join(self.tg.path, ".githooks", "check_secrets.mjs"))

    def hook_text(self) -> str:
        with open(os.path.join(self.tg.path, ".githooks", "pre-commit"), encoding="utf-8", newline="") as f:
            return f.read()

    def assert_hook_ok(self) -> None:
        text = self.hook_text()
        self.assertTrue(text.startswith(EXISTING_HOOK), f"старый хук затёрт:\n{text}")
        self.assertEqual(text.count("check_secrets.mjs --staged"), 1, text)
        self.assertNotIn("\r", text, "в хуке для sh не должно быть \\r")
        self.assertEqual(self.tg.git("config", "core.hooksPath").stdout.strip(), ".githooks")

    def assert_hook_blocks_key(self) -> None:
        self.tg.write("ok.py", "print('ok')\n")
        self.tg.git("add", "ok.py")
        ok = self.tg.git("commit", "-q", "-m", "ok", check=False)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("existing-hook-ran", ok.stdout + ok.stderr)  # the old hook works too
        self.tg.write("leak.py", f'value = "{key_of("OpenAI", seed=11)}"\n')
        self.tg.git("add", "leak.py")
        bad = self.tg.git("commit", "-q", "-m", "leak", check=False)
        self.assertNotEqual(bad.returncode, 0, "коммит с ключом прошёл")
        self.assertIn("✗ [К6]", bad.stdout + bad.stderr)

    @unittest.skipUnless(SH, "нет POSIX sh (в Windows — sh из Git for Windows)")
    def test_bash_commands_append_once(self):
        snippet = hook_snippet("bash")
        for _ in range(2):
            p = run([SH, "-c", snippet], cwd=self.tg.path, env=sh_env(self.tg.env, SH))
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assert_hook_ok()
        self.assert_hook_blocks_key()

    @unittest.skipUnless(PWSH, "нет PowerShell (pwsh или powershell)")
    def test_powershell_commands_append_once(self):
        snippet = hook_snippet("powershell")
        for _ in range(2):
            p = run([PWSH, "-NoProfile", "-NonInteractive", "-Command", snippet], cwd=self.tg.path, env=self.tg.env)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assert_hook_ok()


class NoWholeKeysInTests(unittest.TestCase):
    """В tests/ и .github/ нет ни одной цельной строки формата ключа: иначе GitHub не примет пуш."""

    def scanned_files(self):
        for top in ("tests", ".github"):
            for dp, dn, fn in os.walk(os.path.join(ROOT, top)):
                dn[:] = [d for d in dn if d != "__pycache__"]
                for f in fn:
                    yield os.path.join(dp, f)

    def test_patterns_of_check_secrets_do_not_match(self):
        # Prefix patterns are taken from check_secrets.mjs itself and converted to Python syntax.
        with open(CHECK_SECRETS, encoding="utf-8") as f:
            src = f.read()
        block = src.split("const PATTERNS = [", 1)[1].split("\n];", 1)[0]
        patterns = []
        for what, body, flags in re.findall(r"^\s*\['([^']+)',\s*/(.+)/g(i?)\],?\s*$", block, re.M):
            body = body.replace("(?<", "(?P<").replace("(?P<=", "(?<=").replace("(?P<!", "(?<!")
            patterns.append((what, re.compile(body, re.I if flags else 0)))
        self.assertGreater(len(patterns), 20, "шаблоны check_secrets.mjs не прочитались")
        for path in self.scanned_files():
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            for what, rx in patterns:
                m = rx.search(text)
                self.assertIsNone(m, f"{os.path.relpath(path, ROOT)}: цельная строка формата «{what}» "
                                     f"({m.group(0)[:4] if m else ''}…) — собирай ключ из кусков во время теста")

    @unittest.skipIf(NODE_SKIP, NODE_SKIP or "")
    def test_check_secrets_on_tests_dir_is_clean(self):
        with TempGit() as tg:
            for path in self.scanned_files():
                rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
                with open(path, "rb") as f:
                    tg.write(rel, f.read())
            p = tg.secrets()
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
