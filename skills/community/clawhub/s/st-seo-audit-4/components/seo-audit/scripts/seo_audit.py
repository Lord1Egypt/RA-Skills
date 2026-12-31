#!/usr/bin/env python3
"""seo-audit — технический SEO-аудит HTML-страницы с приоритетами.

Использование:
    python3 seo_audit.py --file page.html
    python3 seo_audit.py --file page.html --out audit.md
    python3 seo_audit.py --file page.html --json
    python3 seo_audit.py --demo
    python3 seo_audit.py --self-test

Что делает:
  1) Разбирает HTML: title, meta description, canonical, robots, lang, viewport,
     h1-h6, og-теги, alt у картинок, дубли заголовков, ссыл��и без anchor-текста.
  2) Оценивает каждое замечание по критичности (critical / warning / info) и
     переводит его в приоритет P0-P3.
  3) Печатает отчёт с приоритетами, при --out пишет Markdown, при --json — JSON.

Код выхода: 0 — критичных замечаний нет, 2 — есть критичные, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
H_RE = re.compile(r"<h([1-6])[^>]*>(.*?)</h\1>", re.I | re.S)
IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
LINK_RE = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.I | re.S)
META_RE = re.compile(r"<meta\b([^>]*)>", re.I)
HTML_RE = re.compile(r"<html\b([^>]*)>", re.I)
ROBOTS_RE = re.compile(r"<meta\b[^>]*name=[\"']robots[\"'][^>]*>", re.I)
CANON_RE = re.compile(r"<link\b[^>]*rel=[\"']canonical[\"'][^>]*>", re.I)
OG_RE = re.compile(r"<meta\b[^>]*property=[\"']og:", re.I)
VIEWPORT_RE = re.compile(r'name=["\']viewport["\']', re.I)
DESC_RE = re.compile(r'name=["\']description["\']', re.I)
HREF_RE = re.compile(r'href=["\']([^"\']*)["\']', re.I)
ALT_RE = re.compile(r'\balt=["\'][^"\']*["\']', re.I)
TAGS_RE = re.compile(r"<[^>]+>")

TITLE_MIN, TITLE_MAX = 30, 65
DESC_MIN, DESC_MAX = 70, 160
H1_MAX = 1

PRIORITY = {"critical": "P0", "warning": "P1", "info": "P2"}


def strip_tags(text: str) -> str:
    return re.sub(r"\s+", " ", TAGS_RE.sub(" ", text or "")).strip()


def meta_content(attrs: str, key: str) -> str:
    m = re.search(key + r"=[\"']([^\"']*)[\"']", attrs, re.I)
    return m.group(1).strip() if m else ""


def audit(html: str) -> dict:
    """Проверить HTML и вернуть список замечаний с приоритетами."""
    issues: list[dict] = []

    def add(level: str, code: str, title: str, fix: str, detail: str = ""):
        issues.append({"code": code, "level": level, "priority": PRIORITY[level],
                       "title": title, "fix": fix, "detail": detail})

    title_match = TITLE_RE.search(html)
    title = strip_tags(title_match.group(1)) if title_match else ""
    if not title:
        add("critical", "no_title", "Нет <title>", "Добавить title с ключевым запросом")
    elif len(title) > TITLE_MAX:
        add("warning", "title_long", f"title длиннее {TITLE_MAX} символов",
            "Сократить title до 30-65 символов", f"{len(title)} символов")
    elif len(title) < TITLE_MIN:
        add("info", "title_short", f"title короче {TITLE_MIN} символов",
            "Дописать релевантные слова в title", f"{len(title)} символов")

    desc = ""
    for attrs in META_RE.findall(html):
        if re.search(r'name=["\']description["\']', attrs, re.I):
            desc = meta_content(attrs, r"content") or strip_tags(attrs)
            break
    if not desc:
        add("critical", "no_description", "Нет meta description",
            "Добавить description со сниппетом и ключевым запросом")
    elif len(desc) > DESC_MAX:
        add("warning", "description_long", f"description длиннее {DESC_MAX} символов",
            "Сократить description до 70-160 символов", f"{len(desc)} символов")
    elif len(desc) < DESC_MIN:
        add("info", "description_short", f"description короче {DESC_MIN} символов",
            "Расширить description конкретикой", f"{len(desc)} символов")

    if not CANON_RE.search(html):
        add("warning", "no_canonical", "Нет canonical",
            "Добавить <link rel=\"canonical\"> на основной адрес страницы")
    if not VIEWPORT_RE.search(html):
        add("warning", "no_viewport", "Нет viewport",
            "Добавить <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">")
    if not ROBOTS_RE.search(html):
        add("info", "no_robots_meta", "Нет meta robots",
            "Уточнить индексацию правилом robots meta")
    if not OG_RE.search(html):
        add("info", "no_og", "Нет Open Graph тегов",
            "Добавить og:title, og:description, og:image для расшара")

    html_attrs = HTML_RE.search(html)
    lang = meta_content(html_attrs.group(1), "lang") if html_attrs else ""
    if not lang:
        add("info", "no_lang", "Не указан lang у <html>",
            "Указать lang на корневой элемент — значение по фактическому языку страницы")

    headings = [(int(m.group(1)), strip_tags(m.group(2))) for m in H_RE.finditer(html)]
    h1s = [t for lvl, t in headings if lvl == 1]
    if not h1s:
        add("critical", "no_h1", "Нет H1", "Добавить один H1 с главным ключевым запросом")
    elif len(h1s) > H1_MAX:
        add("warning", "many_h1", f"H1 встречается {len(h1s)} раз",
            "Оставить один H1, остальные перевести в H2", ", ".join(h1s[:3]))
    titles = Counter(t.lower() for _, t in headings if t)
    dupes = [t for t, c in titles.items() if c > 1]
    if dupes:
        add("warning", "duplicate_headings", "Повторяющиеся заголовки",
            "Сделать заголовки уникальными", "; ".join(dupes[:3]))

    imgs = IMG_RE.findall(html)
    no_alt = [i for i in imgs if not ALT_RE.search(i)]
    if no_alt:
        add("warning", "img_no_alt", f"Картинок без alt: {len(no_alt)}",
            "Добавить описательный alt ко всем изображениям",
            f"{len(no_alt)} из {len(imgs)} картинок")
    empty_alt = [i for i in imgs if re.search(r'\balt=["\']\s*["\']', i)]
    if empty_alt:
        add("info", "img_empty_alt", f"Пустой alt у {len(empty_alt)} картинок",
            "Заполнить alt или пометить декоративные как alt=\"\"")

    anchors = [(a, strip_tags(t)) for a, t in LINK_RE.findall(html)]
    empty_anchor = [a for a, t in anchors if not t and not re.search(r"\bimg\b", t, re.I)]
    if empty_anchor:
        add("warning", "link_no_anchor", f"Ссылок без anchor-текста: {len(empty_anchor)}",
            "Описать текст каждой ссылки", f"{len(empty_anchor)} ссылок")

    order = []
    for m in re.finditer(r"<h([1-6])\b", html, re.I):
        order.append(int(m.group(1)))
    skips = sum(1 for a, b in zip(order, order[1:]) if b - a > 1)
    if skips:
        add("info", "heading_skip", "Пропуск уровней заголовков",
            "Не перескакивать уровни h2→h4", f"{skips} переходов")

    counts = Counter(i["priority"] for i in issues)
    return {
        "ok": True,
        "tool": "seo-audit",
        "title": title,
        "title_length": len(title),
        "description_length": len(desc),
        "headings": len(headings),
        "images": len(imgs),
        "links": len(anchors),
        "issues": issues,
        "critical": counts["P0"],
        "warnings": counts["P1"],
        "info": counts["P2"],
        "total": len(issues),
    }


def render(res: dict) -> str:
    lines = ["# Технический SEO-аудит", "",
             f"Заголовок: {res['title'] or '—'} ({res['title_length']} символов)",
             f"Description: {res['description_length']} символов · "
             f"заголовков {res['headings']} · картинок {res['images']} · ссылок {res['links']}",
             "",
             f"Итого замечаний: {res['total']} "
             f"(P0 — {res['critical']}, P1 — {res['warnings']}, P2 — {res['info']})",
             ""]
    if not res["issues"]:
        lines.append("Критичных замечаний нет.")
        return "\n".join(lines)
    order = {"P0": 0, "P1": 1, "P2": 2}
    for it in sorted(res["issues"], key=lambda x: order[x["priority"]]):
        lines.append(f"## [{it['priority']}] {it['title']}")
        lines.append(f"- код: {it['code']}")
        lines.append(f"- что исправить: {it['fix']}")
        if it["detail"]:
            lines.append(f"- детали: {it['detail']}")
        lines.append("")
    return "\n".join(lines)


DEMO_HTML = """<!DOCTYPE html>
<html>
<head>
<title>Купить квартиру в Ялте у моря — агентство недвижимости</title>
<meta name="description" content="Квартиры в Ялте у моря: новостройки, вторичка, цены от 4 млн ₽, ипотека 8%. Подбор и показ за один день.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="https://example.com/yalta/">
<meta property="og:title" content="Квартиры в Ялте">
</head>
<body>
<h1>Квартиры в Ялте</h1>
<h3>Подбор объектов</h3>
<h2>Районы у моря</h2>
<img src="a.jpg">
<img src="b.jpg" alt="Вид на море из окна">
<a href="/contacts/"><img src="c.jpg" alt=""></a>
<a href="/blog/">Что выбрать</a>
</body>
</html>
"""


def selftest() -> int:
    checks = 0
    failures = 0

    def check(name: str, cond: bool):
        nonlocal checks, failures
        checks += 1
        if not cond:
            failures += 1
            print(f"FAIL: {name}")

    res = audit(DEMO_HTML)
    codes = {i["code"] for i in res["issues"]}
    check("title найден", res["title"].startswith("Купить квартиру"))
    check("h1 найден", "no_h1" not in codes)
    check("canonical найден", "no_canonical" not in codes)
    check("img без alt помечен", "img_no_alt" in codes)
    check("пустой alt помечен", "img_empty_alt" in codes)
    check("пропуск уровней h1->h3", "heading_skip" in codes)
    check("description посчитан", res["description_length"] > 0)
    check("всего замечаний > 0", res["total"] > 0)
    check("приоритеты из P0-P2", all(i["priority"] in ("P0", "P1", "P2") for i in res["issues"]))
    check("severity соответствует priority",
          all((i["priority"] == "P0") == (i["level"] == "critical") for i in res["issues"]))
    check("чистая страница без critical", audit(
        "<html lang=\"ru\"><head><title>Точное название страницы для поиска</title>"
        "<meta name=\"description\" content=\"" + "Описание страницы на сто сорок символов. " * 2 + "\">"
        "<meta name=\"viewport\" content=\"width=device-width\">"
        "<meta name=\"robots\" content=\"index\">"
        "<link rel=\"canonical\" href=\"/x\"><meta property=\"og:title\" content=\"t\">"
        "</head><body><h1>Заголовок</h1><h2>Подзаголовок</h2>"
        "<img src=\"a.jpg\" alt=\"a\"><a href=\"/b\">Текст ссылки</a></body></html>"
    )["critical"] == 0)
    check("markdown рендерится", "# Технический SEO-аудит" in render(res))
    check("json-сериализуется", json.dumps(res, ensure_ascii=False) != "")
    print(f"self-test: {checks - failures}/{checks}")
    return 0 if failures == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Технический SEO-аудит HTML-страницы с приоритетами")
    ap.add_argument("--file", help="HTML-файл страницы")
    ap.add_argument("--out", help="куда записать Markdown-отчёт")
    ap.add_argument("--json", action="store_true", help="JSON вместо текста")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    ap.add_argument("--self-test", action="store_true", help="самотестирование")
    args = ap.parse_args()

    if args.self_test:
        return selftest()
    if args.demo:
        html_text = DEMO_HTML
    elif args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        html_text = p.read_text(encoding="utf-8", errors="replace")
    else:
        ap.print_help()
        return 1

    res = audit(html_text)
    if args.out:
        Path(args.out).write_text(render(res), encoding="utf-8")
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    return 2 if res["critical"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
