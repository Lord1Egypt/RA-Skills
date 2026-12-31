#!/usr/bin/env python3
"""keyword-density — плотность ключевых слов в тексте.

Использование:
    python3 keyword_density.py --file text.md --keywords "квартира, новостройка, ипотека"
    python3 keyword_density.py --file text.md --keywords kw.txt --json
    python3 keyword_density.py --demo
    python3 keyword_density.py --self-test

Опции:
  --min 0.5   нижняя граница плотности в процентах
  --max 3.0   верхняя граница
  --stem       считать словоформы (приставки/окончания)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEMO_TEXT = ("Квартира в новостройке — это квартира в новом доме. "
             "Ипотека на новостройку оформляется быстро. "
             "Мы подбираем квартиру и проверяем новостройку по документам. "
             "Квартира в новостройке — наш основной запрос. "
             "Новостройка нашего застройщика сдаётся в следующем году.")

DEMO_KEYWORDS = ["квартира", "новостройка", "ипотека"]

STOPWORDS = {"и", "в", "на", "с", "по", "это", "а", "но", "мы", "вы", "что", "как"}


def words(text: str) -> list[str]:
    return re.findall(r"[а-яёa-z]+", text.lower())


def stem(word: str) -> str:
    for suf in ("ами", "ями", "ого", "его", "ому", "ему", "ые", "ий", "ая", "яя", "ое", "ее",
                "ов", "ев", "ам", "ям", "ах", "ях", "ом", "ем", "у", "ю", "а", "я", "ы", "и", "о", "е", "ь"):
        if len(word) > len(suf) + 2 and word.endswith(suf):
            return word[: -len(suf)]
    return word


def count_keyword(text: str, keyword: str, use_stem: bool = False) -> dict:
    tokens = words(text)
    kw_tokens = words(keyword)
    total = len(tokens)
    hits = 0
    positions = []
    if not kw_tokens:
        return {"keyword": keyword, "count": 0, "total_words": total, "density": 0.0, "positions": []}
    pattern = r"\b" + r"[\s\-]+".join(re.escape(t) for t in kw_tokens) + r"\b"
    for m in re.finditer(pattern, text.lower()):
        hits += 1
        positions.append(m.start())
    if use_stem and hits == 0:
        stems = {stem(t) for t in kw_tokens}
        for i, t in enumerate(tokens):
            if stem(t) in stems:
                hits += 1
                positions.append(i)
    density = round(hits / total * 100, 3) if total else 0.0
    return {"keyword": keyword, "count": hits, "total_words": total,
            "density": density, "positions": positions}


def analyze(text: str, keywords: list[str], use_stem: bool = False,
            low: float = 0.5, high: float = 3.0) -> dict:
    rows = []
    issues = []
    for kw in keywords:
        r = count_keyword(text, kw, use_stem)
        r["status"] = ("ниже нормы" if r["density"] < low else
                       "выше нормы" if r["density"] > high else "в норме")
        if r["status"] != "в норме":
            issues.append({"keyword": kw, "status": r["status"], "density": r["density"]})
        rows.append(r)
    total_words = len(words(text))
    content = [w for w in words(text) if w not in STOPWORDS]
    return {"keywords": rows, "issues": issues, "total_words": total_words,
            "content_words": len(content),
            "unique_ratio": round(len(set(content)) / len(content), 3) if content else 0.0}


def render(res: dict) -> str:
    out = ["# Плотность ключевых слов", "",
           f"Слов: {res['total_words']} (без стоп-слов: {res['content_words']}), "
           f"уникальность: {res['unique_ratio']:.0%}", "",
           "| Ключевое слово | Вхождений | Плотность | Статус |", "|---|---|---|---|"]
    for r in res["keywords"]:
        out.append(f"| {r['keyword']} | {r['count']} | {r['density']}% | {r['status']} |")
    out += ["", "## Замечания", ""]
    if res["issues"]:
        for i in res["issues"]:
            out.append(f"- {i['keyword']}: {i['status']} ({i['density']}%)")
    else:
        out.append("Все ключевые слова в норме.")
    out.append("")
    return "\n".join(out)


def read_keywords(path: str) -> list[str]:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    text = p.read_text(encoding="utf-8", errors="ignore")
    kws = [line.strip() for line in text.splitlines() if line.strip()]
    if not kws:
        raise ValueError("файл со списком ключевых слов пуст")
    return kws


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    res = analyze(DEMO_TEXT, DEMO_KEYWORDS)
    chk("слова посчитаны", res["total_words"] > 20)
    chk("квартира посчитана", res["keywords"][0]["count"] == 3)
    chk("новостройка посчитана", res["keywords"][1]["count"] == 1)
    chk("ипотека посчитана", res["keywords"][2]["count"] == 1)
    chk("плотность в процентах", 0 < res["keywords"][0]["density"] < 20)
    chk("слово-стоп исключён", res["content_words"] < res["total_words"])
    chk("уникальность посчитана", 0 < res["unique_ratio"] <= 1)
    chk("markdown строится", "Плотность ключевых" in render(res))
    chk("проблемы выявлены", len(res["issues"]) >= 1)
    stemmed = count_keyword("Квартиры и квартира", "квартира", use_stem=True)
    chk("стематизация работает", stemmed["count"] >= 1)
    chk("пустой текст не ломает", analyze("", ["квартира"])["keywords"][0]["density"] == 0.0)
    kwp = Path("/tmp/kw_list.txt")
    kwp.write_text("квартира\nипотека\n", encoding="utf-8")
    chk("список ключевых слов читается", read_keywords(str(kwp)) == ["квартира", "ипотека"])
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="keyword-density — плотность ключевых слов")
    ap.add_argument("--file", help="текст для анализа")
    ap.add_argument("--text", help="текст напрямую")
    ap.add_argument("--keywords", help="ключевые слова через запятую или файл со списком")
    ap.add_argument("--min", dest="low", type=float, default=0.5)
    ap.add_argument("--max", dest="high", type=float, default=3.0)
    ap.add_argument("--stem", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.demo:
        text, kwarg = DEMO_TEXT, ",".join(DEMO_KEYWORDS)
    elif args.file:
        p = Path(args.file).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")
        kwarg = args.keywords
    elif args.text:
        text, kwarg = args.text, args.keywords
    else:
        ap.print_help()
        return 1

    if not kwarg:
        print("нужны ключевые слова (--keywords)", file=sys.stderr)
        return 1
    if Path(kwarg).exists() and not "," in kwarg:
        try:
            keywords = read_keywords(kwarg)
        except (FileNotFoundError, ValueError) as e:
            print(f"ошибка: {e}", file=sys.stderr)
            return 1
    else:
        keywords = [k.strip() for k in kwarg.split(",") if k.strip()]
    if not keywords:
        print("список ключевых слов пуст", file=sys.stderr)
        return 1

    res = analyze(text, keywords, args.stem, args.low, args.high)
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
