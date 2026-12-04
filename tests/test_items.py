"""items.py: вывод пунктов чек-листа без лишнего."""
import os
import re
import subprocess
import sys
import unittest

from helpers import ROOT, SCRIPTS

ITEMS = os.path.join(SCRIPTS, "items.py")
CHECK = os.path.join(ROOT, "knowledge", "checklist")


def text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def run(*args):
    r = subprocess.run([sys.executable, ITEMS, *args], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


class ItemsTest(unittest.TestCase):
    def test_audit_drops_fix_and_sources(self):
        code, out = run("audit", "03")
        self.assertEqual(code, 0)
        self.assertIn("### П1 · ", out)
        self.assertIn("**Должно быть:**", out)
        self.assertIn("**Как проверить:**", out)
        self.assertNotIn("**Как исправить:**", out)
        self.assertNotIn("**Источник:**", out)
        # пункт только для staging не печатается целиком, а перечисляется в конце группы
        self.assertNotIn("### П9 · ", out)
        self.assertRegex(out, r"Без чтения кода.*П9 \(staging\)")

    def test_audit_is_much_shorter_than_files(self):
        code, out = run("audit", "all")
        self.assertEqual(code, 0)
        full = sum(len(text(os.path.join(CHECK, f))) for f in os.listdir(CHECK) if re.match(r"\d\d-", f))
        self.assertLess(len(out), full * 0.7)

    def test_fix_keeps_fix_and_check(self):
        code, out = run("fix", "П2", "Б1")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("**Как исправить:**"), 2)
        self.assertIn("**Как проверить:**", out)
        self.assertNotIn("**Должно быть:**", out)
        self.assertNotIn("**Источник:**", out)

    def test_show_whole_item_without_sources(self):
        code, out = run("show", "П1")
        self.assertEqual(code, 0)
        for part in ("**Должно быть:**", "**Как проверить:**", "**Как исправить:**"):
            self.assertIn(part, out)
        self.assertNotIn("**Источник:**", out)
        self.assertNotIn("### П2 · ", out)

    def test_unknown_id_and_group(self):
        self.assertEqual(run("show", "Х99")[0], 2)
        self.assertEqual(run("audit", "99")[0], 2)
        self.assertEqual(run("nonsense")[0], 2)

    def test_every_index_id_has_item(self):
        """Каждая строка INDEX.md есть в файле группы, кроме слитых пунктов («→» или «бывший» в названии)."""
        ids = []
        for line in text(os.path.join(CHECK, "INDEX.md")).splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 4 and re.fullmatch(r"[А-ЯЁA-Z]{1,3}\d+", cells[0]) and "→" not in cells[1]:
                ids.append(cells[0])
        self.assertGreater(len(ids), 200)
        code, out = run("show", *ids)
        missing = re.findall(r"нет таких пунктов: (.*?) \(", out)
        self.assertEqual(code, 0, f"нет в файлах групп: {missing}")


if __name__ == "__main__":
    unittest.main()
