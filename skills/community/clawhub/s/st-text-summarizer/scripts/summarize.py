#!/usr/bin/env python3
"""summarizer — выжимка длинного текста без внешних библиотек.

Использование:
    python3 summarizer.py --text article.md --sentences 5
    python3 summarizer.py --text article.md --outline
    python3 summarizer.py --text article.md --out brief.md
    python3 summarizer.py --demo

Что делает:
  1) Делит текст на предложения (по ., !, ?, … и переносам строк).
  2) Оценивает каждое предложение: частота значимых слов (без стоп-слов),
     бонус за позицию (первые и последние предложения важнее) и штраф за длину.
  3) Выбирает N лучших предложений и печатает их как тезисы в порядке исходника.
  4) Строит оглавление по markdown-заголовкам (--outline).
  5) При --out пишет Markdown-выжимку: тезисы + оглавление + статистика.
  Код выхода: 0 — успех, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

STOP = {
    "и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то",
    "все", "она", "так", "его", "но", "да", "ты", "к", "у", "же", "вы", "за",
    "бы", "по", "или", "если", "это", "того", "от", "до", "для", "при", "их",
    "мы", "был", "чтобы", "еще", "нет", "о", "из", "ему", "теперь", "когда",
    "даже", "лишь", "после", "перед", "через", "очень", "может", "быть",
    "является", "также", "более", "менее", "этот", "эта", "эти", "который",
    "которая", "которые", "свой", "свои", "также", "вот", "там", "тут",
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "have",
}
WORD_RE = re.compile(r"[a-zA-Zа-яА-ЯёЁ]{3,}")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def split_sentences(text: str) -> list[str]:
    out: list[str] = []
    for block in text.split("\n"):
        block = block.strip()
        if not block:
            continue
        if block.startswith(("#", "|", ">", "-", "*", "```")):
            out.append(block)
            continue
        parts = re.split(r"(?<=[.!?…])\s+", block)
        for p in parts:
            p = p.strip()
            if p:
                out.append(p)
    return out


def tokens(sentence: str) -> list[str]:
    return [w.lower() for w in WORD_RE.findall(sentence) if w.lower() not in STOP]


def score_sentences(sentences: list[str]) -> list[tuple[int, float, str]]:
    freq: dict[str, int] = {}
    for s in sentences:
        for w in tokens(s):
            freq[w] = freq.get(w, 0) + 1
    total = len(sentences) or 1
    scored: list[tuple[int, float, str]] = []
    for i, s in enumerate(sentences):
        ts = tokens(s)
        if not ts:
            scored.append((i, 0.0, s))
            continue
        base = sum(freq.get(w, 0) for w in ts) / len(ts)
        position = 1.0
        if i < 3:
            position += 0.6
        if i >= total - 2:
            position += 0.3
        length_penalty = 1.0 if len(s) <= 220 else max(0.5, 220 / len(s))
        scored.append((i, base * position * length_penalty, s))
    return scored


def summarizer(text: str, n: int) -> dict:
    sentences = split_sentences(text)
    scored = score_sentences(sentences)
    picked = sorted(scored, key=lambda t: -t[1])[:max(1, n)]
    picked.sort(key=lambda t: t[0])
    words = len(WORD_RE.findall(text))
    return {
        "sentences_total": len(sentences),
        "selected": [{"index": i, "score": round(sc, 3), "text": s} for i, sc, s in picked],
        "words_total": words,
        "words_selected": sum(len(tokens(s)) for _, _, s in picked),
        "compression": round(
            1 - sum(len(tokens(s)) for _, _, s in picked) / max(1, words), 3),
    }


def outline(text: str) -> list[dict]:
    out: list[dict] = []
    for i, line in enumerate(text.splitlines(), 1):
        m = HEADING_RE.match(line.strip())
        if m:
            out.append({"level": len(m.group(1)), "title": m.group(2), "line": i})
    return out


def render(res: dict, head: list[dict]) -> str:
    out = ["# Выжимка текста", ""]
    out.append(f"Предложений в исходнике: {res['sentences_total']}, "
               f"слов: {res['words_total']}, выбрано: {len(res['selected'])} "
               f"(сжатие {int(res['compression'] * 100)} %).")
    out.append("")
    out.append("## Тезисы")
    out.append("")
    for i, item in enumerate(res["selected"], 1):
        out.append(f"{i}. {item['text']} _(предложение {item['index'] + 1})_")
    out.append("")
    if head:
        out.append("## Оглавление")
        out.append("")
        for h in head:
            out.append(f"{'  ' * (h['level'] - 1)}- {h['title']}")
        out.append("")
    return "\n".join(out)


DEMO_TEXT = """# Новостройки на юге города

Квартиры в новых жилых комплексах стали доступнее. По данным за прошлый год
средняя цена за квадратный метр выросла на четыре процента.
Спрос на квартиры в снятой крыше остаётся стабильным.
Покупатели выбирают дома с отделкой и рядом с метро.
Отделка под ключ добавляет к стоимости от восьми до пятнадцати процентов.
Сдача новостроек сдвинулась на второй квартал следующего года.
Ипотека остаётся главным инструментом покупки для большинства семей.
Скидки на первые этажи предлагают до пятнадцати процентов.
Высотки теряют привлекательность из-за вида и дорогого обслуживания.
"""


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    sents = split_sentences(DEMO_TEXT)
    check("текст разбит на предложения", len(sents) >= 8)
    check("заголовок не разорван", sents[0].startswith("#"))
    check("стоп-слова отфильтрованы", "the" not in tokens("the price of flat"))
    check("токены извлечены", "квартиры" in tokens("Квартиры в комплексе дорогие"))

    res = summarizer(DEMO_TEXT, 3)
    check("выбрано 3 тезиса", len(res["selected"]) == 3)
    check("индексы в порядке исходника",
          res["selected"] == sorted(res["selected"], key=lambda t: t["index"]))
    check("есть счётчик слов", res["words_total"] > 20)
    check("сжатие посчитано", 0 <= res["compression"] < 1)

    head = outline(DEMO_TEXT)
    check("оглавление построено", len(head) == 1 and head[0]["level"] == 1)
    check("уровень заголовка", outline("## Под\n# Верх")[0]["level"] == 2)

    check("рендер работает", "Тезисы" in render(res, head))
    check("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))

    one = summarizer(DEMO_TEXT, 1)
    check("один тезис выбран", len(one["selected"]) == 1)
    many = summarizer(DEMO_TEXT, 99)
    check("не больше, чем предложений", len(many["selected"]) <= res["sentences_total"])
    check("пустой текст не падает", summarizer("", 3)["sentences_total"] == 0)

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="summarizer — выжимка текста")
    ap.add_argument("--text", help="файл с исходным текстом")
    ap.add_argument("--sentences", type=int, default=5, help="сколько тезисов оставить")
    ap.add_argument("--outline", action="store_true", help="показать оглавление по заголовкам")
    ap.add_argument("--out", help="файл для Markdown-выжимки")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        text = DEMO_TEXT
    else:
        if not args.text:
            ap.print_help()
            return 1
        p = Path(args.text).expanduser()
        if not p.is_file():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")

    res = summarizer(text, args.sentences)
    head = outline(text)
    if args.json:
        print(json.dumps({"summary": res, "outline": head}, ensure_ascii=False, indent=2))
    else:
        print(render(res, head))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(render(res, head), encoding="utf-8")
        print(f"Выжимка записана: {op}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
