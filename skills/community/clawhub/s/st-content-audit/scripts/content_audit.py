#!/usr/bin/env python3
"""Content Audit — читаемость + плотность ключевых слов в одном отчёте.

Единый навык (заменил readability и keyword-density).
Вход: текст из файла или строки.
Выход: метрики читаемости, плотность ключевых слов, список проблем.
Работает офлайн, только стандартная библиотека Python 3.12.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import keyword_density as kd  # noqa: E402
import readability as rb  # noqa: E402

DEFAULT_KEYWORDS = ["недвижимость", "квартира", "цена", "ипотека"]


def self_test() -> int:
    checks = []
    text = "Квартира в Ялте. Цена квартиры известна. Ипотека подходит."
    a = rb.analyze(text)
    checks.append(a["words"] > 0)
    checks.append(a["sentences"] > 0)
    checks.append("difficulty_index" in a)
    checks.append(isinstance(rb.verdict(a["difficulty_index"]), str))
    k = kd.analyze(text, ["квартира"])
    checks.append(k["total_words"] > 0)
    checks.append(len(k["keywords"]) == 1)
    checks.append(k["keywords"][0]["count"] >= 1)
    checks.append(isinstance(k["unique_ratio"], float))
    out = audit(text, ["квартира"])
    checks.append(out["ok"] is True)
    checks.append("readability" in out["data"] and "keywords" in out["data"])
    checks.append(isinstance(out["data"]["issues"], list))
    print(f"self-test: {sum(checks)}/{len(checks)}")
    return 0 if all(checks) else 1


def audit(text: str, keywords: list[str], use_stem: bool = False,
          low: float = 0.5, high: float = 3.0) -> dict:
    r = rb.analyze(text)
    k = kd.analyze(text, keywords, use_stem, low, high)
    issues = list(k["issues"])
    if r["difficulty_index"] >= 60:
        issues.append({"keyword": "(текст)", "status": "сложно читается",
                       "density": r["difficulty_index"]})
    verdict = rb.verdict(r["difficulty_index"])
    return {
        "ok": True,
        "data": {
            "readability": {
                "words": r["words"],
                "sentences": r["sentences"],
                "avg_words_per_sentence": r["avg_words_per_sentence"],
                "difficulty_index": r["difficulty_index"],
                "verdict": verdict,
                "complex_words": r["complex_words"],
                "long_sentences": r["long_sentences"],
                "rare_words": r["rare_words"],
                "reading_minutes": r["reading_minutes"],
            },
            "keywords": k,
            "issues": issues,
        },
        "warnings": [],
        "errors": [],
    }


def render(res: dict) -> str:
    r = res["data"]["readability"]
    out = ["# Аудит контента", "",
           f"Слов: {r['words']}, предложений: {r['sentences']}, "
           f"средняя длина предложения: {r['avg_words_per_sentence']}",
           f"Индекс трудности: {r['difficulty_index']} ({r['verdict']})",
           f"Сложных слов: {r['complex_words']}, чтение ~{r['reading_minutes']} мин", ""]
    out.append("# Плотность ключевых слов")
    k = res["data"]["keywords"]
    out.append(f"Слов: {k['total_words']} (без стоп-слов: {k['content_words']}), "
               f"уникальность: {k['unique_ratio']:.0%}")
    out.append("")
    for row in k["keywords"]:
        out.append(f"- {row['keyword']}: {row['count']} ({row['density']}%) — {row['status']}")
    out.append("")
    out.append("# Проблемы")
    if res["data"]["issues"]:
        for i in res["data"]["issues"]:
            out.append(f"- {i['keyword']}: {i['status']}")
    else:
        out.append("- нет")
    return "\n".join(out)


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if "--self-test" in argv:
        return self_test()
    ap = argparse.ArgumentParser(description="Аудит контента: читаемость + плотность ключевых слов")
    ap.add_argument("--text", help="текст напрямую")
    ap.add_argument("--file", help="файл с текстом")
    ap.add_argument("--keywords", help="ключевые слова через запятую")
    ap.add_argument("--min", dest="low", type=float, default=0.5)
    ap.add_argument("--max", dest="high", type=float, default=3.0)
    ap.add_argument("--stem", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args(argv)

    if args.demo:
        text = ("Новая квартира в Ялте: светлые комнаты, вид на море. "
                "Цена квартиры известна заранее. Ипотека от застройщика, "
                "первоначальный взнос небольшой. Ипотека доступна.")
        keywords = DEFAULT_KEYWORDS
    else:
        if args.text:
            text = args.text
        elif args.file:
            p = Path(args.file)
            if not p.exists():
                print(f"Файл не найден: {args.file}", file=sys.stderr)
                return 1
            text = p.read_text(encoding="utf-8")
        else:
            ap.print_help()
            return 1
        if args.keywords:
            keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
        elif args.file:
            kf = Path(args.file).with_suffix(".keywords.txt")
            keywords = kd.read_keywords(str(kf)) if kf.exists() else DEFAULT_KEYWORDS
        else:
            keywords = DEFAULT_KEYWORDS

    res = audit(text, keywords, args.stem, args.low, args.high)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
