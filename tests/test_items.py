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



# The checklist is being translated: each label may be Russian or English.
LABELS = {"Должно быть": "Must be", "Как проверить": "How to check", "Как исправить": "How to fix", "Источник": "Source"}


def forms(ru: str) -> tuple[str, str]:
    return f"**{ru}:**", f"**{LABELS[ru]}:**"

class ItemsTest(unittest.TestCase):
    def test_audit_drops_fix_and_sources(self):
        code, out = run("audit", "03")
        self.assertEqual(code, 0)
        self.assertIn("### П1 · ", out)
        [self.assertNotIn(f, out) for f in forms("Должно быть")]  # требование — в заголовке
        self.assertTrue(any(f in out for f in forms("Как проверить")))
        [self.assertNotIn(f, out) for f in forms("Как исправить")]
        [self.assertNotIn(f, out) for f in forms("Источник")]
        # пункт только для staging не печатается целиком, а перечисляется в конце группы
        self.assertNotIn("### П9 · ", out)
        self.assertRegex(out, r"Без чтения кода.*П9 \(staging\)")
        self.assertNotIn("П14", out)  # слит в Л1 — не пункт

    def test_audit_is_much_shorter_than_files(self):
        code, out = run("audit", "all")
        self.assertEqual(code, 0)
        full = sum(len(text(os.path.join(CHECK, f))) for f in os.listdir(CHECK) if re.match(r"\d\d-", f))
        self.assertLess(len(out), full * 0.45)

    def test_audit_keeps_requirement_when_check_has_no_code_hints(self):
        code, out = run("audit", "06")
        self.assertEqual(code, 0)
        i2 = out.split("### И2 · ", 1)[1].split("\n### ", 1)[0]
        self.assertTrue(any(f in i2 for f in forms("Должно быть")))  # «Как проверить» у И2 — только staging

    def test_ids_lists_groups_by_who_checks(self):
        code, out = run("ids", "14", "19")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), 2)
        self.assertIn("человек — ВЛ1, ВЛ2, ВЛ3, ВЛ4, ВЛ5", out)
        code, out = run("ids", "all")
        self.assertNotIn("Д7", out)  # слит в Д1
        self.assertEqual(run("ids", "99")[0], 2)

    def test_fix_keeps_only_fix(self):
        code, out = run("fix", "П2", "Б1")
        self.assertEqual(code, 0)
        self.assertEqual(sum(out.count(f) for f in forms("Как исправить")), 2)
        [self.assertNotIn(f, out) for f in forms("Как проверить")]  # плану нужна только правка
        [self.assertNotIn(f, out) for f in forms("Должно быть")]
        [self.assertNotIn(f, out) for f in forms("Источник")]

    def test_show_whole_item_without_sources(self):
        code, out = run("show", "П1")
        self.assertEqual(code, 0)
        for part in ("Должно быть", "Как проверить", "Как исправить"):
            self.assertTrue(any(f in out for f in forms(part)), part)
        [self.assertNotIn(f, out) for f in forms("Источник")]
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

    def test_counts_in_texts_match_checklist(self):
        """Числа «245 пунктов» и «48 частых дыр» в текстах совпадают с чек-листом: добавил пункт — поправь тексты."""
        _, out = run("ids", "all")
        total = len(re.findall(r"[А-ЯЁ]{1,3}\d+", re.sub(r"(?m)^.*?\): ", "", out)))
        fast = len(re.findall(r"^\| [А-ЯЁ]{1,3}\d+ \|", text(os.path.join(CHECK, "fast.md")), re.M))
        places = {
            "README.md": (total, fast), "README.en.md": (total, fast), "AGENTS.md": (total, fast),
            ".claude-plugin/plugin.json": (total, fast), "skills/besecurity/SKILL.md": (total, fast),
            "skills/besecurity-audit/SKILL.md": (total, fast), "knowledge/checklist/fast.md": (total, fast),
            "knowledge/checklist/INDEX.md": (total, fast), "knowledge/templates/report.md": (total, fast),
        }
        num = re.compile(r"(?<![\w.,·-])(\d{2,3})[ -](?=(?:сам\w+ )?част\w+ дыр|пункт|(?:most )?common holes|item)")
        for name, allowed in places.items():
            body = text(os.path.join(ROOT, *name.split("/")))
            for n in allowed:
                self.assertRegex(body, rf"(?<!\d){n}(?!\d)", f"{name}: нет числа {n}")
            # «23 пункта» об оплате — не счёт чек-листа: проверяем только числа больше 30
            wrong = {int(m) for m in num.findall(body)} - set(allowed)
            self.assertEqual({n for n in wrong if n > 30}, set(), f"{name}: старое число пунктов")


if __name__ == "__main__":
    unittest.main()
