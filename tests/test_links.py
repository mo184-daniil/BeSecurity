"""Ссылки в .md набора: файлы и разделы, на которые они ведут, существуют (логика — tests/check_links.py)."""
import os
import tempfile
import unittest

from check_links import find_problems
from helpers import ROOT


class MarkdownLinks(unittest.TestCase):
    def test_links_in_repository(self):
        bad, secbad = find_problems(ROOT)
        self.assertEqual(bad, [], "битые ссылки (файл, ссылка)")
        self.assertEqual(secbad, [], "ссылки на несуществующие разделы (файл, цель, раздел)")

    def test_checker_finds_broken_links(self):
        # The checker itself must catch errors, otherwise the first test means nothing.
        good = "\n".join([
            "# Цель", "## 1. Первый", "## 2. Второй", "### 2.5 Подраздел", "## Зависимости",
            "### Где можно атаковать: localhost и staging", "## Этап 0 · скрипты",
        ])
        links = "\n".join([
            "[ok](b.md) [ok](b.md#где-можно-атаковать-localhost-и-staging) [ok](#цель-здесь)",
            "[b.md](b.md), раздел 2.5 и [b.md](b.md), разделы 1 и 2",
            "[b.md](b.md), «Зависимости»; [b.md](b.md) и заполни раздел «Этап 0»",
            "[http](https://example.invalid/x.md) [mail](mailto:a@example.invalid)",
            "## Цель здесь",
            "[нет файла](missing.md) [нет якоря](b.md#нет-такого) [нет раздела](b.md), раздел 7",
            "[b.md](b.md), «Нет такого»",
        ])
        with tempfile.TemporaryDirectory() as d:
            for name, text in (("a.md", links), ("b.md", good)):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write(text + "\n")
            bad, secbad = find_problems(d)
        self.assertEqual(bad, [("a.md", "missing.md")])
        self.assertEqual(sorted(secbad), sorted([
            ("a.md", "b.md#нет-такого", "#нет-такого"),
            ("a.md", "b.md", "7"),
            ("a.md", "b.md", "«Нет такого»"),
        ]))


if __name__ == "__main__":
    unittest.main()
