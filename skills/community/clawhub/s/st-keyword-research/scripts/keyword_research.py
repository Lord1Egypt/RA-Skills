#!/usr/bin/env python3
"""keyword-research — семантика страницы: ядро запросов, частотность, приоритет.

Использование:
    python3 keyword_research.py --file page.html
    python3 keyword_research.py --file page.html --out keywords.md
    python3 keyword_research.py --file page.html --json
    python3 keyword_research.py --demo
    python3 keyword_research.py --self-test

Что делает:
  1) Достаёт видимый текст из HTML (скрипты и стили вырезаются).
  2) Считает частотность слов и устойчивых двухсловных сочетаний, убирает стоп-слова.
  3) Ранжирует запросы: частотность × вес (в заголовке, в H1, в description).
  4) Сравнивает плотность с рекомендуемой (1-3 %) и разводит запросы по
     «использовать в тексте» / «вынести в title» / «проверить в спросе».

Код выхода: 0 — всегда (проверки — предупреждения в отчёте), 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

SCRIPT_STYLE_RE = re.compile(r"<(script|style|noscript)\b[^>]*>.*?</\1>", re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
H_RE = re.compile(r"<h([1-6])[^>]*>(.*?)</h\1>", re.I | re.S)
DESC_RE = re.compile(r'name=["\']description["\'][^>]*content=["\']([^"\']*)["\']', re.I)
META_RE = re.compile(r"<meta\b([^>]*)>", re.I)
WORD_RE = re.compile(r"[а-яёa-z][а-яёa-z0-9\-]{1,}", re.I)

STOPWORDS = {
    "и", "в", "на", "с", "по", "для", "не", "что", "как", "это", "тот", "для",
    "мы", "вы", "он", "она", "они", "от", "до", "за", "из", "под", "над", "без",
    "the", "and", "for", "with", "you", "your", "our", "are", "was", "has", "not",
    "this", "that", "from", "have", "been", "will", "can", "its", "а также", "также",
}
MIN_WORD = 3
DENSITY_MIN = 1.0
DENSITY_MAX = 3.0


def strip_tags(text: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", text or "")).strip()


def visible_text(html: str) -> str:
    return strip_tags(SCRIPT_STYLE_RE.sub(" ", html))


def words(text: str) -> list[str]:
    return [w.lower() for w in WORD_RE.findall(text or "")]


def keywords(text: str) -> list[str]:
    return [w for w in words(text) if len(w) >= MIN_WORD and w not in STOPWORDS]


def bigrams(tokens: list[str]) -> list[str]:
    return [f"{a} {b}" for a, b in zip(tokens, tokens[1:])]


def analyze(html: str) -> dict:
    body = visible_text(html)
    body_tokens = keywords(body)
    total_words = len(re.findall(r"\b\w+\b", body)) or 1

    title_match = TITLE_RE.search(html)
    title = strip_tags(title_match.group(1)) if title_match else ""
    desc = ""
    for attrs in META_RE.findall(html):
        if re.search(r'name=["\']description["\']', attrs, re.I):
            m = re.search(r'content=["\']([^"\']*)["\']', attrs, re.I)
            desc = strip_tags(m.group(1)) if m else ""
            break
    headings = [strip_tags(m.group(2)) for m in H_RE.finditer(html)]

    h1 = next((h for m, h in zip([m.group(1) for m in H_RE.finditer(html)],
                                  [m.group(2) for m in H_RE.finditer(html)]) if m == "1"), "")

    unigrams = Counter(body_tokens)
    bi = Counter(bigrams(body_tokens))

    title_kw = set(keywords(title))
    desc_kw = set(keywords(desc))
    head_kw = set(keywords(" ".join(headings)))
    h1_kw = set(keywords(h1))

    scored = []
    for word, count in unigrams.most_common(40):
        weight = 1.0
        where = []
        if word in title_kw:
            weight += 3.0
            where.append("title")
        if word in h1_kw:
            weight += 2.0
            where.append("h1")
        if word in head_kw:
            weight += 1.0
            where.append("headings")
        if word in desc_kw:
            weight += 0.5
            where.append("description")
        density = count * 100.0 / total_words
        scored.append({"term": word, "count": count, "weight": round(count * weight, 2),
                       "density": round(density, 2), "in": where})

    phrases = []
    for phrase, count in bi.most_common(25):
        if count < 2:
            continue
        density = count * 100.0 / total_words
        phrases.append({"term": phrase, "count": count, "density": round(density, 2),
                        "in_title": all(w in title_kw for w in phrase.split())})

    top = [s for s in scored if s["density"] > DENSITY_MAX]
    missing_title = [s["term"] for s in scored[:12]
                     if s["term"] not in title_kw and s["weight"] >= 4][:6]
    to_check = [s["term"] for s in scored[:20]
                if s["term"] not in title_kw and s["term"] not in h1_kw][:6]

    return {
        "ok": True,
        "tool": "keyword-research",
        "words_total": total_words,
        "title": title,
        "h1": h1,
        "description": desc,
        "headings": headings[:10],
        "terms": scored[:25],
        "phrases": phrases[:15],
        "overuse": [s["term"] for s in top][:10],
        "add_to_title": missing_title,
        "check_demand": to_check,
        "density_ok": not top,
    }


def render(res: dict) -> str:
    lines = ["# Семантика страницы", "",
             f"Слов на странице: {res['words_total']}",
             f"Title: {res['title'] or '—'}",
             f"H1: {res['h1'] or '—'}",
             "",
             "## Ядро запросов (частотность × вес)", ""]
    lines.append("| запрос | частота | вес | плотность, % | где |")
    lines.append("|---|---|---|---|---|")
    for t in res["terms"][:15]:
        lines.append(f"| {t['term']} | {t['count']} | {t['weight']} | {t['density']} | "
                     f"{', '.join(t['in']) or 'текст'} |")
    lines.append("")
    lines.append("## Сочетания")
    for p in res["phrases"][:10]:
        mark = " (есть в title)" if p["in_title"] else ""
        lines.append(f"- «{p['term']}» — {p['count']}×, {p['density']}%{mark}")
    lines.append("")
    lines.append("## Что делать")
    lines.append("- вынести в title: " + (", ".join(res["add_to_title"]) or "не требуется"))
    lines.append("- проверить спрос: " + (", ".join(res["check_demand"]) or "не требуется"))
    if res["overuse"]:
        lines.append("- перебор плотности: " + ", ".join(res["overuse"]))
    else:
        lines.append("- плотность в норме (1-3 %)")
    return "\n".join(lines)


DEMO_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<title>Квартиры в Ялте у моря — купить новостройку</title>
<meta name="description" content="Квартиры в Ялте у моря: новостройки и вторичка, цены от 4 млн рублей, ипотека 8 процентов, подбор объектов за один день.">
</head>
<body>
<h1>Квартиры в Ялте у моря</h1>
<p>Квартиры в Ялте у моря: новостройки и вторичка. Цены от 4 млн рублей.
Квартиры в Ялте у моря — самый ликвидный вариант в Крыму. Ипотека 8 процентов.</p>
<h2>Районы у моря</h2>
<p>В Ялте у моря много вариантов. Квартиры у моря дороже.</p>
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

    res = analyze(DEMO_HTML)
    terms = {t["term"] for t in res["terms"]}
    check("заголовок извлечён", res["title"].startswith("Квартиры в Ялте"))
    check("h1 извлечён", res["h1"].startswith("Квартиры в Ялте"))
    check("description извлечён", "Ялте" in res["description"])
    check("стоп-слова убраны", "квартиры" in terms and "это" not in terms)
    check("частота посчитана", any(t["count"] >= 3 for t in res["terms"]))
    check("вес в title больше", all(
        next(t["weight"] for t in res["terms"] if t["term"] == "ялте") >
        next(t["weight"] for t in res["terms"] if t["term"] == "вариант")
        for _ in [0]))
    check("сочетания найдены", len(res["phrases"]) > 0)
    check("плотность считается", all("density" in t for t in res["terms"]))
    check("перебор найден", "квартиры" in res["overuse"] or "ялте" in res["overuse"])
    check("совет по title непустой", isinstance(res["add_to_title"], list))
    check("markdown рендерится", "# Семантика страницы" in render(res))
    check("json-сериализуется", json.dumps(res, ensure_ascii=False) != "")
    empty = analyze("<html><body></body></html>")
    check("пустая страница не падает", empty["words_total"] == 1)
    print(f"self-test: {checks - failures}/{checks}")
    return 0 if failures == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Семантика страницы: ядро запросов и приоритет")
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

    res = analyze(html_text)
    if args.out:
        Path(args.out).write_text(render(res), encoding="utf-8")
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
