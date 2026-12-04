#!/usr/bin/env python3
"""BeSecurity: пункты чек-листа без лишнего — чтобы агент не читал файлы групп целиком.

Только чтение, в сеть не ходит, токенов не тратит.

    python scripts/items.py audit 01 03 05     # этап 1: пункты «агент» нужных групп, без «Как исправить» и источников
    python scripts/items.py fix П1 П2 Б1        # план: «Как исправить» и «Как проверить» выбранных пунктов
    python scripts/items.py show П1             # правка: пункт целиком, без источников

Группы — номера файлов: 01…21; «audit all» — все группы.
Код выхода: 0 — всё найдено; 2 — неизвестная команда, группа или ID (что не нашлось — в выводе).
"""
from __future__ import annotations

import contextlib
import glob
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK = os.path.join(KIT, "knowledge", "checklist")
HEAD = re.compile(r"^### (\S+) · ")
LABEL = re.compile(r"^- \*\*([^*]+?)[.:]?\*\*")
LIMIT = 28000  # терминал агента обрезает вывод длиннее ~30 000 знаков
DROP_IN_AUDIT = ("Как исправить", "Источник")


def read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def index_rows() -> dict[str, str]:
    """ID → колонка «Чем» из INDEX.md."""
    rows = {}
    for line in read(os.path.join(CHECK, "INDEX.md")).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and re.fullmatch(r"[А-ЯЁA-Z]{1,3}\d+", cells[0]):
            rows[cells[0]] = cells[-1]
    return rows


def group_files() -> dict[str, str]:
    """«01» → путь к файлу группы."""
    out = {}
    for p in sorted(glob.glob(os.path.join(CHECK, "[0-9][0-9]-*.md"))):
        out[os.path.basename(p)[:2]] = p
    return out


def split(path: str) -> tuple[str, list[tuple[str, list[str]]]]:
    """Текст до первого пункта и список (ID, строки пункта)."""
    pre, items, cur = [], [], None
    for line in read(path).splitlines():
        m = HEAD.match(line)
        if m:
            cur = (m.group(1), [line])
            items.append(cur)
        elif line.startswith("## ") and cur:
            cur = None
            pre.append(line)
        elif cur:
            cur[1].append(line)
        else:
            pre.append(line)
    return "\n".join(pre).strip(), items


def sections(lines: list[str], drop: tuple[str, ...] = (), keep: tuple[str, ...] = ()) -> list[str]:
    """Строки пункта без разделов из drop (или только разделы из keep); заголовок остаётся всегда."""
    out, skip = [lines[0]], False
    for line in lines[1:]:
        m = LABEL.match(line)
        if m:
            name = m.group(1).strip()
            skip = (keep and not name.startswith(keep)) or (drop and name.startswith(drop))
        elif not line.strip():
            skip = False if not keep else skip
        if not skip:
            out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return out


def all_items() -> dict[str, list[str]]:
    items = {}
    for path in group_files().values():
        for iid, lines in split(path)[1]:
            items[iid] = lines
    return items


def cmd_audit(args: list[str]) -> int:
    files = group_files()
    want = sorted(files) if args == ["all"] else [a.zfill(2) for a in args]
    bad = [g for g in want if g not in files]
    chem = index_rows()
    for g in want:
        if g not in files:
            continue
        pre, items = split(files[g])
        print(pre.split("\n", 1)[0])  # заголовок группы
        rest = pre.split("\n", 1)[1].strip() if "\n" in pre else ""
        rest = "\n".join(l for l in rest.splitlines() if not l.startswith("> Источник"))
        if rest:
            print(rest)
        other = []
        for iid, lines in items:
            how = chem.get(iid, "агент")
            if "агент" in how:
                print()
                print("\n".join(sections(lines, drop=DROP_IN_AUDIT)))
            else:
                other.append(f"{iid} ({how})")
        if other:
            print(f"\nБез чтения кода (статус — из этапа 0, «?» человеку или n/a): {', '.join(other)}")
        print()
    if bad:
        print(f"нет таких групп: {', '.join(bad)} (есть {', '.join(sorted(files))})")
        return 2
    return 0


def cmd_ids(args: list[str], keep: tuple[str, ...] = (), drop: tuple[str, ...] = ()) -> int:
    items = all_items()
    missing = []
    for iid in args:
        lines = items.get(iid)
        if not lines:
            missing.append(iid)
            continue
        print("\n".join(sections(lines, keep=keep, drop=drop)))
        print()
    if missing:
        print(f"нет таких пунктов: {', '.join(missing)} (слитые пункты ищи в INDEX.md)")
        return 2
    return 0


def main(argv: list[str]) -> int:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = run(argv)
    out = buf.getvalue()
    sys.stdout.write(out)
    if len(out) > LIMIT:
        print()
        print(f"⚠ вывод {len(out)} знаков: терминал агента может обрезать его. Дели на части по ~25 тыс. знаков "
              "(группы — по 2–3 за вызов, 03 — отдельно; ID — по 25) и запускай вызовы параллельно в одном шаге.")
    return code


def run(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("audit", "fix", "show"):
        print(__doc__.strip())
        return 2
    ids = [a.strip(",") for a in argv[1:] for a in a.split(",") if a.strip(",")]
    if argv[0] == "audit":
        return cmd_audit(ids)
    if argv[0] == "fix":
        return cmd_ids(ids, keep=("Как исправить", "Как проверить"))
    return cmd_ids(ids, drop=("Источник",))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
