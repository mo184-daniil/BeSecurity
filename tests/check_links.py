"""Проверка ссылок в .md набора: файлы, на которые ведут ссылки, есть, и разделы, на которые они указывают, — тоже.

    python tests/check_links.py          # из корня набора; код выхода 1 — есть битые ссылки
    python tests/check_links.py <папка>

Что проверяется:
  • относительная ссылка [текст](путь.md) или на любой файл — файл существует (http, mailto и #якорь — пропуск);
  • [текст](файл.md#якорь) и [текст](#якорь) — в файле есть заголовок с таким якорем (как его строит GitHub);
  • «[файл.md](…), раздел 2.5», «разделы 1 и 13», «разделы 5, 6, 14» — в файле есть заголовок «## 2.5…»;
  • «[файл.md](…), «Зависимости»» и «[файл.md](…) … раздел «Этап 0»» — в файле есть заголовок, который
    начинается с этих слов.
Тест — tests/test_links.py (python -m unittest discover -s tests).
"""
import os
import re
import sys
from urllib.parse import unquote

LINK = re.compile(r"\]\(([^)\s]+)\)")
# "[file.md](file.md), раздел 2.5" / "разделы 1 и 13" / "разделы 5, 6, 14"
SECREF = re.compile(r"\]\(([^)\s]+\.md)\)\s*,\s*(?:раздел(?:ы)?|sections?)\s+([\d.]+(?:\s*(?:,|и|and|–)\s*[\d.]+)*)")
# "[file.md](file.md), «Название»" / "[file.md](file.md) и заполни раздел «Название»" (in the same phrase)
NAMEREF = re.compile(r"\]\(([^)\s#]+\.md)\)\)?(?:,\s*|[^\[\].;\n]{0,40}?\b(?:раздел[аеуы]?|sections?)\s+)«([^»]+)»")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$", re.M)


def skip_dirs(names: list[str]) -> None:
    names[:] = [d for d in names if not d.startswith(".") and d not in ("node_modules", "__pycache__")]


def md_files(root: str):
    for dp, dn, fn in os.walk(root):
        skip_dirs(dn)
        for f in sorted(fn):
            if f.endswith(".md"):
                yield os.path.join(dp, f)


def read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def headings(path: str) -> list[str]:
    return [m.group(2) for m in HEADING.finditer(read(path))]


def slug(title: str) -> str:
    """Якорь заголовка, как его строит GitHub: строчные буквы, без знаков препинания, пробелы → дефисы."""
    title = re.sub(r"[`*~]|<[^>]+>", "", title)
    return re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")


def anchors(path: str) -> set[str]:
    seen: dict[str, int] = {}
    out = set()
    for h in headings(path):
        base = slug(h)
        n = seen.get(base, 0)
        out.add(base if n == 0 else f"{base}-{n}")
        seen[base] = n + 1
    return out


def find_problems(root: str) -> tuple[list[tuple[str, str]], list[tuple[str, str, str]]]:
    """→ (битые ссылки [(файл, ссылка)], битые ссылки на разделы [(файл, цель, раздел)])."""
    bad: list[tuple[str, str]] = []
    secbad: list[tuple[str, str, str]] = []
    for p in md_files(root):
        dp = os.path.dirname(p)
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        text = read(p)
        for m in LINK.finditer(text):
            t = m.group(1)
            if t.startswith(("http://", "https://", "mailto:")):
                continue
            path, _, frag = t.partition("#")
            full = p if not path else os.path.normpath(os.path.join(dp, unquote(path)))
            if not os.path.exists(full):
                bad.append((rel, t))
            elif frag and full.endswith(".md") and unquote(frag).lower() not in anchors(full):
                secbad.append((rel, t, "#" + unquote(frag)))
        for m in SECREF.finditer(text):
            target = os.path.normpath(os.path.join(dp, m.group(1)))
            if not os.path.exists(target):
                continue  # already in the list of broken links
            heads = read(target)
            for n in re.findall(r"[\d.]+", m.group(2)):
                n = n.rstrip(".")
                if not re.search(r"^#{2,4}\s+" + re.escape(n) + r"[.\s]", heads, re.M):
                    secbad.append((rel, m.group(1), n))
        for m in NAMEREF.finditer(text):
            target = os.path.normpath(os.path.join(dp, m.group(1)))
            if not os.path.exists(target):
                continue
            name = m.group(2).strip()
            if not any(h.startswith(name) for h in headings(target)):
                secbad.append((rel, m.group(1), f"«{name}»"))
    return bad, secbad


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bad, secbad = find_problems(root)
    print("broken links:", len(bad))
    for b in bad:
        print("  ", b)
    print("bad section refs:", len(secbad))
    for b in secbad:
        print("  ", b)
    return 1 if bad or secbad else 0


if __name__ == "__main__":
    sys.exit(main())
