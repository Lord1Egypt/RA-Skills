#!/usr/bin/env python3
"""style-guide — сборка гайда по стилю и проверка текстов по нему.

Использование:
    python3 style_guide.py --build rules.json --out style-guide.md
    python3 style_guide.py --check text.md --rules rules.json
    python3 style_guide.py --demo
    python3 style_guide.py --self-test

Формат rules.json:
{
  "brand": "S.T.",
  "tone": ["просто", "по делу"],
  "banned_words": ["пафос", "всемогущий"],
  "banned_patterns": ["\\bк сожалению\\b"],
  "max_paragraph_words": 60,
  "max_sentence_words": 20,
  "numbers_as_words": false,
  "cta_words": ["пишите", "звоните"]
}
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_RULES = {
    "brand": "S.T.",
    "tone": ["просто", "по делу", "без канцелярита"],
    "banned_words": ["пафос", "эксклюзивный", "уникальный", "всемогущий"],
    "banned_patterns": [r"\bк сожалению\b", r"\bв первую очередь\b"],
    "max_paragraph_words": 60,
    "max_sentence_words": 20,
    "numbers_as_words": False,
    "cta_words": ["пишите", "звоните", "напишите"],
}

DEMO_RULES = json.loads(json.dumps(DEFAULT_RULES))

DEMO_TEXT = (
    "Всемогущий пафосный проект — это уникальный жилой комплекс.\n"
    "К сожалению, мы не сможем показать объект в первую очередь, "
    "но цена 1200000 рублей остаётся прежней.\n"
    "Звоните и приезжайте на просмотр в удобное время."
)


def load_rules(path: str | None) -> dict:
    if not path:
        return json.loads(json.dumps(DEFAULT_RULES))
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл правил не найден: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    merged = json.loads(json.dumps(DEFAULT_RULES))
    merged.update(data)
    return merged


def paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text) if s.strip()]


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-zА-Яа-яЁё0-9]+", text)


def check_text(text: str, rules: dict) -> dict:
    issues: list[dict] = []

    def add(kind: str, detail: str, excerpt: str) -> None:
        issues.append({"kind": kind, "detail": detail, "excerpt": excerpt})

    for w in rules.get("banned_words", []):
        for m in re.finditer(re.escape(w), text, re.I):
            add("stop-word", f"запрещённое слово «{w}»", excerpt(text, m.start(), m.end()))
    for pat in rules.get("banned_patterns", []):
        try:
            rx = re.compile(pat, re.I)
        except re.error:
            add("bad-pattern", f"невалидная регулярка {pat!r}", pat)
            continue
        for m in rx.finditer(text):
            add("stop-pattern", f"запрещённая конструкция {pat!r}", excerpt(text, m.start(), m.end()))
    max_p = int(rules.get("max_paragraph_words", 60))
    for p in paragraphs(text):
        n = len(words(p))
        if n > max_p:
            add("long-paragraph", f"абзац {n} слов (лимит {max_p})", p[:120])
    max_s = int(rules.get("max_sentence_words", 20))
    for s in sentences(text):
        n = len(words(s))
        if n > max_s:
            add("long-sentence", f"предложение {n} слов (лимит {max_s})", s[:120])
    if rules.get("numbers_as_words"):
        for m in re.finditer(r"\b\d+\b", text):
            add("digit", "число цифрами вместо слов", excerpt(text, m.start(), m.end()))
    cta = rules.get("cta_words", [])
    if cta and not any(w.lower() in text.lower() for w in cta):
        add("no-cta", "не найдено ни одного призыва к действию", "")
    kinds: dict[str, int] = {}
    for i in issues:
        kinds[i["kind"]] = kinds.get(i["kind"], 0) + 1
    return {
        "issues": issues,
        "kinds": kinds,
        "ok": not issues,
        "stats": {
            "paragraphs": len(paragraphs(text)),
            "sentences": len(sentences(text)),
            "words": len(words(text)),
        },
    }


def excerpt(text: str, start: int, end: int, width: int = 30) -> str:
    return text[max(0, start - width):min(len(text), end + width)].replace("\n", " ")


def build_guide(rules: dict) -> str:
    out = [f"# Гайд по стилю — {rules.get('brand', 'бренд')}", ""]
    out += ["## Тон", ""]
    for t in rules.get("tone", []):
        out.append(f"- {t}")
    out += ["", "## Правила", "",
            "| Правило | Значение |", "|---|---|"]
    out.append(f"| Запрещённые слова | {', '.join(rules.get('banned_words', [])) or '—'} |")
    out.append(f"| Запрещённые конструкции | {', '.join(rules.get('banned_patterns', [])) or '—'} |")
    out.append(f"| Максимум слов в абзаце | {rules.get('max_paragraph_words')} |")
    out.append(f"| Максимум слов в предложении | {rules.get('max_sentence_words')} |")
    out.append(f"| Числа словами | {'да' if rules.get('numbers_as_words') else 'нет'} |")
    out.append(f"| Призывы к действию | {', '.join(rules.get('cta_words', [])) or '—'} |")
    out += ["", "## Примеры замен", "", "| Не пишем | Пишем |", "|---|---|"]
    replacements = {
        "осуществлять": "делать",
        "данный": "этот",
        "в настоящее время": "сейчас",
        "к сожалению": "—",
    }
    for a, b in replacements.items():
        out.append(f"| {a} | {b} |")
    out += ["", "## Проверка текста", "", "```bash",
            "python3 scripts/style_guide.py --check text.md --rules rules.json", "```", ""]
    return "\n".join(out)


def render_check(res: dict, rules: dict) -> str:
    out = ["# Проверка по гайду", "", "| Метрика | Значение |", "|---|---|"]
    for k, v in res["stats"].items():
        out.append(f"| {k} | {v} |")
    out += ["", "## Нарушения", ""]
    if res["issues"]:
        out += ["| Тип | Описание | Фрагмент |", "|---|---|---|"]
        for i in res["issues"]:
            out.append(f"| {i['kind']} | {i['detail']} | {i['excerpt']} |")
    else:
        out.append("Нарушений не найдено.")
    out += ["", f"**Вердикт: {'соответствует гайду' if res['ok'] else 'нужно доработать'}**", ""]
    return "\n".join(out)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    rules = load_rules(None)
    chk("правила по умолчанию загружены", rules["brand"] == "S.T.")
    res = check_text(DEMO_TEXT, rules)
    chk("найдено запрещённое слово", any(i["kind"] == "stop-word" for i in res["issues"]))
    chk("найдена запрещённая конструкция", any(i["kind"] == "stop-pattern" for i in res["issues"]))
    chk("посчитаны статистики", res["stats"]["words"] > 0)
    chk("чистый текст проходит", check_text("Квартира 46 м2. Звоните.", rules)["ok"])
    chk("гайд строится", "# Гайд по стилю" in build_guide(rules))
    chk("гайд содержит таблицу правил", "| Правило | Значение |" in build_guide(rules))
    chk("отчёт содержит вердикт", "Вердикт" in render_check(res, rules))
    chk("невалидная регулярка не роняет", check_text("текст", {"banned_patterns": ["["]})["issues"][0]["kind"] == "bad-pattern")
    chk("лимит абзаца работает", any(i["kind"] == "long-paragraph" for i in check_text(" ".join(["слово"] * 80), rules)["issues"]))
    chk("лимит предложения работает", any(i["kind"] == "long-sentence" for i in check_text(" ".join(["слово"] * 30) + ".", rules)["issues"]))
    chk("пустой текст не падает", check_text("", rules)["stats"]["words"] == 0)
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="style-guide — гайд по стилю и проверка текста")
    ap.add_argument("--build", help="JSON с правилами: собрать гайд")
    ap.add_argument("--check", help="файл с текстом: проверить по гайду")
    ap.add_argument("--rules", help="JSON с правилами")
    ap.add_argument("--out", help="файл для записи результата")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        rules = DEMO_RULES
        text = DEMO_TEXT
    else:
        try:
            rules = load_rules(args.rules)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"ошибка правил: {e}", file=sys.stderr)
            return 1
        text = ""
        if args.check:
            p = Path(args.check).expanduser()
            if not p.exists():
                print(f"файл не найден: {p}", file=sys.stderr)
                return 1
            text = p.read_text(encoding="utf-8", errors="ignore")
        if not args.build and not args.check:
            ap.print_help()
            return 1

    if args.build:
        guide = build_guide(rules)
        if args.json:
            print(json.dumps({"guide": guide}, ensure_ascii=False, indent=2))
        else:
            print(guide)
        if args.out:
            Path(args.out).expanduser().write_text(guide, encoding="utf-8")
        return 0

    res = check_text(text, rules)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_check(res, rules))
    if args.out:
        Path(args.out).expanduser().write_text(render_check(res, rules), encoding="utf-8")
    if args.demo:
        return 0
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
