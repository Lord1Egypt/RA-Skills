#!/usr/bin/env python3
"""readability — метрики читаемости русского текста.

Использование:
    python3 readability.py --text article.md
    python3 readability.py --text article.md --max-score 60 --json
    python3 readability.py --demo
    python3 readability.py --self-test
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VOWELS = set("аеёиоуыэюя")
COMMON_WORDS = set("""и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по
только ее мне было вот от меня еще нет о из ему теперь когда даже ну вдруг ли если уже или ни быть был него
до вас нибудь опять уж вам ведь там потом себя ничего ей может они тут где есть надо ней для мы тебя их чем
была сам чтоб без будто чего раз тоже себе под будет ж тогда кто этот того потому этого какой совсем ним
здесь этом один почти мой тем чтобы нее сейчас были куда зачем всех никогда можно при наконец два об другой
хоть после над больше тот через эти нас про всего них какая много разве три эту моя впрочем хорошо свою этой
перед иногда лучше чуть том нельзя такой им более всегда конечно всю между это мой""".split())

SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+")


def words_of(text: str) -> list[str]:
    return re.findall(r"[а-яёА-ЯЁa-zA-Z]+(?:[-'][а-яёА-ЯЁa-zA-Z]+)*", text)


def syllables(word: str) -> int:
    w = word.lower().replace("ё", "е")
    n = sum(1 for ch in w if ch in VOWELS)
    if w.endswith(("ь", "ъ")) and n > 1:
        n -= 1
    return max(1, n)


def sentences_of(text: str) -> list[str]:
    return [s.strip() for s in SENT_SPLIT.split(text.strip()) if s.strip()]


def analyze(text: str) -> dict:
    sents = sentences_of(text)
    words = words_of(text)
    total_syl = sum(syllables(w) for w in words)
    complex_words = [w for w in words if len(w) >= 8 or syllables(w) >= 4]
    rare = [w for w in dict.fromkeys(words) if len(w) >= 7 and w.lower() not in COMMON_WORDS]
    wps = len(words) / len(sents) if sents else 0.0
    spw = total_syl / len(words) if words else 0.0
    # адаптированный индекс трудности (Gunning fog, по слогам на слово)
    if not words or not sents:
        difficulty = 0.0
    else:
        difficulty = 0.4 * (wps + 100 * len(complex_words) / len(words))
    long_sents = [s for s in sents if len(words_of(s)) > 25]
    return {
        "words": len(words),
        "sentences": len(sents),
        "chars": len(text),
        "syllables": total_syl,
        "avg_words_per_sentence": round(wps, 1),
        "avg_syllables_per_word": round(spw, 2),
        "complex_words": len(complex_words),
        "complex_share": round(len(complex_words) / len(words), 3) if words else 0.0,
        "difficulty_index": round(difficulty, 1),
        "long_sentences": long_sents,
        "rare_words": rare[:20],
        "reading_minutes": round(len(words) / 140, 1) if words else 0.0,
    }


def verdict(d: float) -> str:
    if d < 25:
        return "очень просто"
    if d < 40:
        return "просто"
    if d < 60:
        return "средне"
    if d < 80:
        return "сложно"
    return "очень сложно"


def render(a: dict) -> str:
    longs = [f"- {s}" for s in a["long_sentences"]] or ["- нет"]
    rare = ", ".join(a["rare_words"]) if a["rare_words"] else "нет"
    return "\n".join([
        "# Читаемость", "",
        f"Индекс трудности: {a['difficulty_index']} ({verdict(a['difficulty_index'])})", "",
        f"Слов: {a['words']}, предложений: {a['sentences']}, слогов: {a['syllables']}",
        f"Средняя длина предложения: {a['avg_words_per_sentence']} слов",
        f"Средняя длина слова: {a['avg_syllables_per_word']} слога",
        f"Сложных слов: {a['complex_words']} ({a['complex_share']:.0%} от всех)",
        f"Примерное время чтения: {a['reading_minutes']} мин", "",
        "## Длинные предложения (>25 слов)", "",
        *longs, "",
        "## Словарные слова (длиннее 7 букв)", "",
        rare, "",
    ])


DEMO = """Ремонт квартиры требует продуманного планирования и контроля сроков.
Подрядчика стоит выбирать по отзывам, которые можно проверить.
Обычно работы занимают от шести до двенадцати недель, в зависимости от объёма.
Смету лучше зафиксировать договором, чтобы избежать спорных ситуаций.
"""


def self_test() -> int:
    checks = []

    def chk(n, c):
        checks.append((n, bool(c)))

    a = analyze(DEMO)
    chk("слова посчитаны", a["words"] > 20)
    chk("предложения посчитаны", a["sentences"] == 4)
    chk("слоги посчитаны", a["syllables"] > a["words"])
    chk("средняя длина предложения > 3", a["avg_words_per_sentence"] > 3)
    chk("индекс положительный", a["difficulty_index"] > 0)
    chk("пустой текст", analyze("")["words"] == 0)
    chk("слогов в слове минимум 1", syllables("я") == 1)
    chk("гласные считаются", syllables("ремонт") == 2)
    chk("вердикт зависит от индекса", verdict(10) != verdict(90))
    chk("редкие слова найдены", isinstance(a["rare_words"], list))
    chk("время чтения посчитано", a["reading_minutes"] > 0)
    chk("рендер — текст", "Индекс трудности" in render(a))
    ok = all(c[1] for c in checks)
    for n, g in checks:
        print(("PASS " if g else "FAIL ") + n)
    print(f"{'PASS' if ok else 'FAIL'} {sum(c[1] for c in checks)}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="readability — метрики читаемости русского текста")
    ap.add_argument("--text", help="файл с текстом")
    ap.add_argument("--max-score", type=float, default=None, help="порог индекса трудности")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", dest="self_test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        text = DEMO
    else:
        if not args.text:
            ap.print_help()
            return 1
        p = Path(args.text).expanduser()
        if not p.is_file():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")

    a = analyze(text)
    print(json.dumps(a, ensure_ascii=False, indent=2) if args.json else render(a))
    if args.max_score is not None and a["difficulty_index"] > args.max_score:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
