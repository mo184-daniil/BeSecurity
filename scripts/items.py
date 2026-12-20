#!/usr/bin/env python3
"""BeSecurity: пункты чек-листа без лишнего — чтобы агент не читал файлы групп целиком.

Только чтение, в сеть не ходит, токенов не тратит.

    python scripts/items.py audit 01 03 05     # этап 1: пункты «агент» нужных групп, без «Как исправить» и источников
    python scripts/items.py fix П1 П2 Б1        # план: только «Как исправить» выбранных пунктов
    python scripts/items.py show П1             # правка: пункт целиком, без источников
    python scripts/items.py ids 04 14 18        # ID групп, которые не выводишь, по колонке «Чем» — для счёта

Группы — номера файлов: 01…21; «audit all» и «ids all» — все группы.
В audit нет и «Должно быть» (требование — в заголовке пункта); остаётся, только если в «Как проверить» нет подсказок для кода.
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
LIMIT = 28000  # the agent terminal truncates output longer than ~30 000 characters
# Labels in Russian and in English: the checklist is being translated, both forms must work.
FIX = ("Как исправить", "How to fix")
CHECK_LABEL = ("Как проверить", "How to check")
SOURCE = ("Источник", "Source")
DROP_ALWAYS = FIX + SOURCE
DROP_IN_AUDIT = DROP_ALWAYS + ("Должно быть", "Must be")  # the requirement is in the heading, the check is in «Как проверить»


def merged(head: str) -> bool:
    """Item merged into another one: «— слит в Л1» or «— merged into Л1»."""
    return "слит в" in head or "merged into" in head


def by_agent(how: str) -> bool:
    """Column «Чем» / "By" of INDEX.md says the agent checks the item."""
    return "агент" in how or "agent" in how.lower()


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
        print(pre.split("\n", 1)[0])  # group heading
        rest = pre.split("\n", 1)[1].strip() if "\n" in pre else ""
        rest = "\n".join(l for l in rest.splitlines() if not l.startswith(tuple("> " + s for s in SOURCE)))
        if rest:
            print(rest)
        other = []
        for iid, lines in items:
            if merged(lines[0]):
                continue
            how = chem.get(iid, "агент")
            if by_agent(how):
                check = "\n".join(sections(lines, keep=CHECK_LABEL)[1:])
                hints = "`" in check or "гент" in check or "agent" in check.lower()
                print()
                print("\n".join(sections(lines, drop=DROP_IN_AUDIT if hints else DROP_ALWAYS)))
            else:
                other.append(f"{iid} ({how})")
        if other:
            print(f"\nБез чтения кода (статус — из этапа 0, «?» человеку или n/a): {', '.join(other)}")
        print()
    if bad:
        print(f"нет таких групп: {', '.join(bad)} (есть {', '.join(sorted(files))})")
        return 2
    return 0


def cmd_list(args: list[str]) -> int:
    """ID групп одной строкой на группу, разложенные по колонке «Чем»; слитые пункты пропускаются."""
    files = group_files()
    want = sorted(files) if args == ["all"] else [a.zfill(2) for a in args]
    bad = [g for g in want if g not in files]
    chem = index_rows()
    for g in want:
        if g not in files:
            continue
        pre, items = split(files[g])
        by: dict[str, list[str]] = {}
        for iid, lines in items:
            if not merged(lines[0]):
                by.setdefault(chem.get(iid, "агент"), []).append(iid)
        title = pre.split("\n", 1)[0].lstrip("# ")
        print(f"{title}: " + "; ".join(f"{how} — {', '.join(ids)}" for how, ids in by.items()))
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
    if len(argv) < 2 or argv[0] not in ("audit", "fix", "show", "ids"):
        print(__doc__.strip())
        return 2
    ids = [a.strip(",") for a in argv[1:] for a in a.split(",") if a.strip(",")]
    if argv[0] == "audit":
        return cmd_audit(ids)
    if argv[0] == "ids":
        return cmd_list(ids)
    if argv[0] == "fix":
        return cmd_ids(ids, keep=FIX)
    return cmd_ids(ids, drop=SOURCE)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
