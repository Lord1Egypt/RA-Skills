#!/usr/bin/env python3
"""blog-outline-builder-builder — каркас статьи по теме и ключевым словам.

Использование:
    python3 blog_outline.py --topic "ремонт квартир" --keywords "цена,сроки,гарантия" --sections 5
    python3 blog_outline.py --input brief.json --out outline.md
    python3 blog_outline.py --demo
    python3 blog_outline.py --self-test
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BLOCKS = [
    ("Введение", "зачем читателю это, суть проблемы, обещание пользы"),
    ("Суть", "что такое, как работает, ключевые понятия"),
    ("Как выбрать", "критерии, на что смотреть, частые ошибки"),
    ("Практика", "пошагово, примеры, чек-лист"),
    ("Стоимость и сроки", "цифры, варианты, сравнение"),
    ("Частые вопросы", "короткие ответы на типовые вопросы"),
    ("Итог", "выводы и следующий шаг"),
]


def slug_words(topic: str) -> list[str]:
    return [w for w in re.split(r"[\s,;/—-]+", topic.lower()) if len(w) > 2]


def build_outline(topic: str, keywords: list[str], sections: int, total_words: int) -> dict:
    sections = max(3, min(sections, len(BLOCKS)))
    blocks = BLOCKS[:sections]
    kws = [k.strip() for k in keywords if k.strip()]
    per = max(60, total_words // sections)
    items = []
    for i, (name, hint) in enumerate(blocks):
        head = f"{i + 1}. {name}"
        subs = []
        if kws:
            if i == 0:
                subs = [f"Зачем нужен материал про {topic}", "Что вы получите после прочтения"]
            elif i == 1:
                subs = [f"Ключевое определение: {kws[0]}", f"Связь с темой: {topic}"]
            elif i == len(blocks) - 2:
                subs = [f"Сколько стоит {topic}", f"Сколько занимает {topic}"]
            else:
                kw = kws[i % len(kws)]
                subs = [f"{kw.capitalize()} — что учесть", "Типичные ошибки и как их избежать"]
            if i == len(blocks) - 1:
                subs = ["Главное в двух предложениях", "Что сделать прямо сейчас"]
        else:
            subs = [hint]
        items.append({"heading": head, "title": name, "hint": hint,
                      "subsections": subs, "words": per})
    return {"topic": topic, "sections": sections, "keywords": kws,
            "total_words": total_words, "blocks": items}


def render(o: dict) -> str:
    out = [f"# {o['topic']}: план статьи", "",
           f"Разделов: {o['sections']}. Ориентировочный объём: {o['total_words']} слов.",
           f"Ключевые слова: {', '.join(o['keywords']) if o['keywords'] else '—'}", ""]
    for b in o["blocks"]:
        out.append(f"## {b['heading']}  (~{b['words']} слов)")
        out.append(f"_{b['hint']}_")
        out.append("")
        for s in b["subsections"]:
            out.append(f"- {s}")
        out.append("")
    out.append("---")
    out.append("Проверка перед публикацией: каждый ключевой слова встречается в плане хотя бы раз.")
    return "\n".join(out) + "\n"


DEMO = {"topic": "ремонт квартир", "keywords": ["цена", "сроки", "гарантия"],
        "sections": 5, "total_words": 2000}


def self_test() -> int:
    checks = []

    def chk(name, cond):
        checks.append((name, bool(cond)))

    o = build_outline("ремонт квартир", ["цена", "сроки"], 5, 2000)
    chk("блоков столько, сколько разделов", len(o["blocks"]) == 5)
    chk("сумма слов близка к бюджету", sum(b["words"] for b in o["blocks"]) == 2000)
    chk("есть заголовки", all(b["heading"] for b in o["blocks"]))
    chk("есть подпункты", all(b["subsections"] for b in o["blocks"]))
    chk("тема в заголовке", "ремонт квартир" in render(o))
    chk("ключевые слова сохранены", o["keywords"] == ["цена", "сроки"])
    chk("минимум 3 раздела при 1", len(build_outline("x", [], 1, 500)["blocks"]) == 3)
    chk("максимум 7 разделов", len(build_outline("x", [], 99, 500)["blocks"]) == 7)
    chk("пустые ключевые слова не ломают", build_outline("тема", [], 4, 800)["keywords"] == [])
    chk("слова разбиваются", slug_words("цена, сроки и гарантия") == ["цена", "сроки", "гарантия"])
    chk("рендер — текст", render(o).startswith("# "))
    chk("последний блок — итог", build_outline("t", ["k"], 7, 700)["blocks"][-1]["title"] == "Итог")
    chk("json-сериализуется", bool(json.dumps(o, ensure_ascii=False)))
    ok = all(c[1] for c in checks)
    for name, good in checks:
        print(("PASS " if good else "FAIL ") + name)
    print(f"{'PASS' if ok else 'FAIL'} {sum(c[1] for c in checks)}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="blog-outline-builder-builder — план статьи по теме и ключевым словам")
    ap.add_argument("--topic", help="тема статьи")
    ap.add_argument("--keywords", default="", help="ключевые слова через запятую")
    ap.add_argument("--sections", type=int, default=6, help="число разделов (3-7)")
    ap.add_argument("--total-words", type=int, default=1800, help="объём статьи в словах")
    ap.add_argument("--input", help="JSON-файл с полями topic, keywords, sections, total_words")
    ap.add_argument("--out", help="файл для сохранения плана (md)")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", dest="self_test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        o = build_outline(DEMO["topic"], DEMO["keywords"], DEMO["sections"], DEMO["total_words"])
    else:
        if args.input:
            p = Path(args.input).expanduser()
            if not p.is_file():
                print(f"Файл не найден: {p}", file=sys.stderr)
                return 1
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                print(f"Некорректный JSON: {e}", file=sys.stderr)
                return 1
            topic = data.get("topic", "")
            kws = data.get("keywords", [])
            if isinstance(kws, str):
                kws = [k.strip() for k in kws.split(",") if k.strip()]
            sections = int(data.get("sections", 6))
            total = int(data.get("total_words", 1800))
        elif args.topic:
            topic = args.topic
            kws = [k.strip() for k in args.keywords.split(",") if k.strip()]
            sections, total = args.sections, args.total_words
        else:
            ap.print_help()
            return 1
        if not topic.strip():
            print("Тема не указана", file=sys.stderr)
            return 1
        o = build_outline(topic, kws, sections, total)

    text = json.dumps(o, ensure_ascii=False, indent=2) if args.json else render(o)
    print(text)
    if args.out:
        Path(args.out).expanduser().write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
