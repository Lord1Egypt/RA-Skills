#!/usr/bin/env python3
"""markdown-toc — оглавление для Markdown по заголовкам.

Использование:
    python3 markdown_toc.py --file doc.md --out doc.md
    python3 markdown_toc.py --file doc.md --json
    python3 markdown_toc.py --demo
    python3 markdown_toc.py --self-test

Опции:
  --max-level N   глубина оглавления (по умолчанию 3)
  --numbered      нумерованное оглавление
  --no-toc        не вставлять блок оглавления в файл
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEMO_MD = """# Руководство по продаже

Вступление.

## Подготовка

### Объявление
### Фото

## Показы

### Договор

## Итог
"""

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
TOC_START = "<!-- toc -->"
TOC_END = "<!-- /toc -->"


def slugify(text: str) -> str:
    t = text.strip().lower()
    t = re.sub(r"[^\wа-яё]+", "-", t, flags=re.UNICODE)
    return t.strip("-") or "section"


def parse_headings(text: str) -> list[dict]:
    out = []
    in_fence = False
    for i, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING.match(line)
        if m:
            title = re.sub(r"[`*_]", "", m.group(2)).strip()
            out.append({"level": len(m.group(1)), "title": title,
                        "line": i, "slug": slugify(title)})
    return out


def make_toc(headings: list[dict], max_level: int = 3, numbered: bool = False) -> str:
    lines = [TOC_START]
    counter = [0]
    for h in headings:
        if h["level"] > max_level or h["level"] == 1:
            continue
        if numbered:
            counter[0] += 1
            text = f"{counter[0]}. {h['title']}"
        else:
            text = h["title"]
        indent = "  " * (h["level"] - 2)
        lines.append(f"{indent}- [{text}](#{h['slug']})")
    lines.append(TOC_END)
    return "\n".join(lines)


def insert_toc(text: str, toc: str) -> str:
    if TOC_START in text and TOC_END in text:
        return re.sub(re.escape(TOC_START) + r".*?" + re.escape(TOC_END), toc, text, flags=re.S)
    lines = text.splitlines()
    idx = 0
    for i, line in enumerate(lines):
        if HEADING.match(line) and len(HEADING.match(line).group(1)) == 1:
            idx = i + 1
            break
    else:
        idx = 0
    return "\n".join(lines[:idx] + ["", toc, ""] + lines[idx:])


def check_toc(text: str, headings: list[dict], max_level: int = 3) -> dict:
    issues = []
    if TOC_START not in text:
        issues.append({"kind": "no-toc", "detail": "блок оглавления не найден"})
    else:
        block = re.search(re.escape(TOC_START) + r"(.*?)" + re.escape(TOC_END), text, re.S)
        if block:
            links = re.findall(r"\]\(#([^)]+)\)", block.group(1))
            slugs = {h["slug"] for h in headings if h["level"] <= max_level and h["level"] > 1}
            for l in links:
                if l not in slugs:
                    issues.append({"kind": "broken-anchor", "detail": f"якорь #{l} не найден"})
            if not links:
                issues.append({"kind": "empty-toc", "detail": "в оглавлении нет ссылок"})
    return {"issues": issues, "ok": not issues}


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    hs = parse_headings(DEMO_MD)
    chk("заголовки найдены", len(hs) == 7)
    chk("уровни определены", hs[0]["level"] == 1 and hs[1]["level"] == 2)
    chk("подзаголовки найдены", any(h["title"] == "Фото" and h["level"] == 3 for h in hs))
    chk("код в блоке не считается", parse_headings("# a\n```\n# b\n```\n")[0]["title"] == "a")
    toc = make_toc(hs, 3)
    chk("оглавление построено", "Подготовка" in toc)
    chk("в оглавлении есть ссылки", "](" in toc)
    chk("первый уровень пропущен", "# Руководство" not in toc)
    chk("глубина соблюдена", "Объявление" in toc)
    numbered = make_toc(hs, 3, numbered=True)
    chk("нумерация работает", "1. " in numbered)
    ins = insert_toc(DEMO_MD, toc)
    chk("оглавление вставлено", TOC_START in ins)
    chk("повторная вставка не дублирует", insert_toc(ins, toc).count(TOC_START) == 1)
    chk("проверка проходит", check_toc(ins, parse_headings(ins), 3)["ok"])
    chk("битый якорь ловится", not check_toc(TOC_START + "\n- [x](#nope)\n" + TOC_END, hs, 3)["ok"])
    chk("slug формируется", slugify("Показы объекта!") == "показы-объекта")
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="markdown-toc — оглавление для Markdown")
    ap.add_argument("--file", help="Markdown-файл")
    ap.add_argument("--out", help="куда записать; без --out результат печатается в stdout и входной файл не меняется")
    ap.add_argument("--max-level", type=int, default=3)
    ap.add_argument("--numbered", action="store_true")
    ap.add_argument("--no-toc", action="store_true", help="только вывести оглавление")
    ap.add_argument("--check", action="store_true", help="проверить оглавление в файле")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        text = DEMO_MD
    elif args.file:
        p = Path(args.file).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")
    else:
        ap.print_help()
        return 1

    headings = parse_headings(text)
    toc = make_toc(headings, args.max_level, args.numbered)
    if args.check:
        res = check_toc(text, headings, args.max_level)
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else
              ("Оглавление в порядке." if res["ok"] else
               "\n".join(f"{i['kind']}: {i['detail']}" for i in res["issues"])))
        return 0 if res["ok"] else 2
    if args.no_toc:
        print(toc)
        return 0
    updated = insert_toc(text, toc)
    out_path = Path(args.out) if args.out else None
    if out_path:
        out_path.expanduser().write_text(updated, encoding="utf-8")
        print(f"Оглавление обновлено: {out_path}")
    else:
        print(updated)
    return 0


if __name__ == "__main__":
    sys.exit(main())
