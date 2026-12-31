#!/usr/bin/env python3
"""web-performance-auditor — чек-лист скорости страницы по готовому HTML.

Использование:
    python3 page_speed_checklist.py --file page.html
    python3 page_speed_checklist.py --file page.html --out checklist.md
    python3 page_speed_checklist.py --file page.html --json
    python3 page_speed_checklist.py --demo

Что делает:
  1) Разбирает HTML-страницу: размер, число запросов-ресурсов, вес картинок,
     наличие ленивой загрузки, alt у картинок, размеры width/height,
     мета-описание, viewport, счётчики скриптов, шрифтов и CSS.
  2) Проверяет страницу по чек-листу (каждый пункт — да/нет/предупреждение).
  3) Печатает чек-лист с приоритетами, при --out пишет Markdown, при --json — JSON.
  Код выхода: 0 — критичных замечаний нет, 2 — есть критичные, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
SCRIPT_RE = re.compile(r"<script\b[^>]*>", re.I)
LINK_CSS_RE = re.compile(r'<link\b[^>]+rel=["\']stylesheet["\'][^>]*>', re.I)
FONT_RE = re.compile(r"@font-face|\.woff2?\b|fonts\.googleapis", re.I)
VIEWPORT_RE = re.compile(r'name=["\']viewport["\']', re.I)
DESC_RE = re.compile(r'name=["\']description["\']', re.I)
LAZY_RE = re.compile(r'loading=["\']lazy["\']', re.I)
WIDTH_RE = re.compile(r'\bwidth=["\']?\d+', re.I)
HEIGHT_RE = re.compile(r'\bheight=["\']?\d+', re.I)
ALT_RE = re.compile(r'\balt=["\'][^"\']*["\']', re.I)
INLINE_STYLE_RE = re.compile(r"\bstyle=[""']", re.I)

CRITICAL_LIMIT = 800_000
IMAGE_COUNT_WARN = 12
SCRIPT_WARN = 8


def analyze(html: str) -> dict:
    size = len(html.encode("utf-8"))
    imgs = IMG_RE.findall(html)
    scripts = SCRIPT_RE.findall(html)
    css = LINK_CSS_RE.findall(html)
    items: list[dict] = []

    def add(name: str, ok: bool, detail: str, critical: bool = False) -> None:
        items.append({"name": name, "ok": ok, "detail": detail, "critical": critical})

    add("Размер HTML", size <= CRITICAL_LIMIT,
        f"{size:,} байт".replace(",", " ") + ("" if size <= CRITICAL_LIMIT
                                            else f" (порог {CRITICAL_LIMIT:,})".replace(",", " ")),
        critical=size > CRITICAL_LIMIT * 3)
    add("Мета-описание", bool(DESC_RE.search(html)), "meta description"
        + ("" if DESC_RE.search(html) else " не найдено"))
    add("Viewport", bool(VIEWPORT_RE.search(html)), "viewport"
        + ("" if VIEWPORT_RE.search(html) else " не найден"))
    add("Количество картинок", len(imgs) <= IMAGE_COUNT_WARN,
        f"{len(imgs)} шт." + ("" if len(imgs) <= IMAGE_COUNT_WARN else " — много"))
    no_lazy = [i for i in imgs if not LAZY_RE.search(i)]
    add("Ленивая загрузка", not no_lazy,
        f"без loading=lazy: {len(no_lazy)}" if no_lazy else "все картинки с loading=lazy",
        critical=bool(no_lazy))
    no_alt = [i for i in imgs if not ALT_RE.search(i)]
    add("alt у картинок", not no_alt,
        f"без alt: {len(no_alt)}" if no_alt else "у всех есть alt")
    no_size = [i for i in imgs if not (WIDTH_RE.search(i) and HEIGHT_RE.search(i))]
    add("Размеры картинок", not no_size,
        f"без width/height: {len(no_size)}" if no_size else "у всех заданы размеры")
    add("Число скриптов", len(scripts) <= SCRIPT_WARN,
        f"{len(scripts)} шт." + ("" if len(scripts) <= SCRIPT_WARN else " — много"))
    add("Число CSS-файлов", len(css) <= 4,
        f"{len(css)} шт." + ("" if len(css) <= 4 else " — лучше объединить"))
    add("Веб-шрифты", not FONT_RE.search(html),
        "используются веб-шрифты" if FONT_RE.search(html) else "системные шрифты")
    add("Инлайн-стили", not INLINE_STYLE_RE.search(html),
        "есть inline style" if INLINE_STYLE_RE.search(html) else "inline style нет")

    critical_items = [i for i in items if i["critical"] and not i["ok"]]
    warnings = [i for i in items if not i["ok"] and not i["critical"]]
    return {
        "size": size,
        "images": len(imgs),
        "scripts": len(scripts),
        "css": len(css),
        "items": items,
        "critical_count": len(critical_items),
        "warning_count": len(warnings),
        "ok": not critical_items,
    }


def render(res: dict) -> str:
    out = ["# Чек-лист скорости страницы", ""]
    out.append(f"HTML: {res['size']:,} байт, картинок: {res['images']}, "
               f"скриптов: {res['scripts']}, CSS: {res['css']}.".replace(",", " "))
    out.append("")
    out.append("| Проверка | Итог | Комментарий |")
    out.append("|---|---|---|")
    for it in res["items"]:
        mark = "OK" if it["ok"] else ("КРИТИЧНО" if it["critical"] else "ВНИМАНИЕ")
        out.append(f"| {it['name']} | {mark} | {it['detail']} |")
    out.append("")
    out.append(f"Критичных: {res['critical_count']}, предупреждений: {res['warning_count']}.")
    out.append("")
    return "\n".join(out)


DEMO_HTML = """<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Квартира 46,9 м2 в ЖК Крокус">
<link rel="stylesheet" href="/style.css">
</head><body>
<h1>Квартира 46,9 м2</h1>
<img src="/a.jpg" alt="Планировка" width="800" height="600" loading="lazy">
<img src="/b.jpg" alt="Интерьер" width="800" height="600" loading="lazy">
<script src="/app.js"></script>
</body></html>
"""


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def ck(name, cond):
        checks.append((name, bool(cond)))

    res = analyze(DEMO_HTML)
    ck("размер посчитан", res["size"] > 0)
    ck("картинок две", res["images"] == 2)
    ck("скрипт один", res["scripts"] == 1)
    ck("css один", res["css"] == 1)
    ck("мета-описание найдено", any(i["name"] == "Мета-описание" and i["ok"] for i in res["items"]))
    ck("viewport найден", any(i["name"] == "Viewport" and i["ok"] for i in res["items"]))
    ck("ленивая загрузка ок", any(i["name"] == "Ленивая загрузка" and i["ok"] for i in res["items"]))
    ck("alt ок", any(i["name"] == "alt у картинок" and i["ok"] for i in res["items"]))
    ck("размеры ок", any(i["name"] == "Размеры картинок" and i["ok"] for i in res["items"]))
    ck("критичных нет", res["critical_count"] == 0)
    ck("план валиден", res["ok"] is True)

    bad = analyze('<html><head></head><body><img src="a.jpg">'
                  '<img src="b.jpg"><img src="c.jpg"></body></html>')
    ck("нет meta description", any(i["name"] == "Мета-описание" and not i["ok"] for i in bad["items"]))
    ck("нет viewport", any(i["name"] == "Viewport" and not i["ok"] for i in bad["items"]))
    ck("нет lazy", any(i["name"] == "Ленивая загрузка" and not i["ok"] for i in bad["items"]))
    ck("нет alt", any(i["name"] == "alt у картинок" and not i["ok"] for i in bad["items"]))

    huge = analyze("<html><body>" + "x" * 3_000_000 + "</body></html>")
    ck("большой размер замечен", huge["size"] > CRITICAL_LIMIT)
    ck("критичный пункт есть", huge["critical_count"] >= 1)
    ck("план невалиден", huge["ok"] is False)

    ck("рендер работает", "Чек-лист скорости" in render(res))
    ck("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))
    ck("таблица в рендере", "| Размер HTML |" in render(res))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="web-performance-auditor — чек-лист скорости страницы")
    ap.add_argument("--file", help="HTML-файл страницы")
    ap.add_argument("--out", help="файл для Markdown-чек-листа")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        html = DEMO_HTML
    else:
        if not args.file:
            ap.print_help()
            return 1
        p = Path(args.file).expanduser()
        if not p.is_file():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        html = p.read_text(encoding="utf-8", errors="ignore")

    res = analyze(html)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(render(res), encoding="utf-8")
        print(f"Чек-лист записан: {op}")

    if args.demo:
        return 0
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
