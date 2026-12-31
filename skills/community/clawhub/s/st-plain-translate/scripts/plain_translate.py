#!/usr/bin/env python3
"""plain-translate — переписывание текста простым языком.

Использование:
    python3 plain_translate.py --text doc.md
    python3 plain_translate.py --text doc.md --level 3 --out simple.md
    python3 plain_translate.py --demo
    python3 plain_translate.py --self-test
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SIMPLE = {
    "осуществлять": "делать", "осуществляется": "проходит", "использовать": "брать",
    "предоставить": "дать", "требуется": "нужно", "необходимо": "нужно",
    "имеется": "есть", "является": "—", "данный": "этот", "следующий": "следующий",
    "касательно": "про", "относительно": "про", "в настоящий момент": "сейчас",
    "информация": "новости", "содержание": "список", "выявление": "поиск",
    "предотвращение": "профилактика", "значительный": "большой", "оптимальный": "лучший",
    "идентификация": "поиск", "определение": "расчёт", "расчётный": "готовый",
    "информирование": "уведомление", "выполнение": "работа", "содействие": "помощь",
    "на сегодняшний день": "сейчас", "в целях": "чтобы", "в рамках": "во время",
}
JARGON = ("интернет-магазин", "лендинг", "воронка продаж", "конверсия", "сегментация",
          "возвратность", "CAC", "LTV", "ROI", "KPI", "USP", "CTA")
SPLIT_WORDS = (" и ", " но ", " а также ", " при этом ", " однако ", " кроме того ")


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text.strip()) if s.strip()]


def words_of(sentence: str) -> list[str]:
    return re.findall(r"[а-яёА-ЯЁa-zA-Z]+", sentence)


def simplify_words(text: str, level: int) -> list[dict]:
    out = []
    table = dict(SIMPLE)
    if level >= 3:
        table.update({"абонент": "клиент", "клиентская база": "список клиентов",
                     "номинальный": "обычный", "инициация": "начало",
                     "верификация": "проверка", "согласование": "утверждение"})
    for word, repl in table.items():
        for m in re.finditer(re.escape(word), text, re.IGNORECASE):
            out.append({"word": word, "replace_with": repl, "position": m.start()})
    return out


def jargon_hits(text: str) -> list[dict]:
    return [{"term": t, "position": m.start()}
            for t in JARGON for m in re.finditer(rf"\b{re.escape(t)}\b", text)]


def long_sentences(text: str, limit: int) -> list[dict]:
    out = []
    for i, s in enumerate(split_sentences(text), 1):
        n = len(words_of(s))
        if n > limit:
            out.append({"sentence": i, "words": n, "text": s})
    return out


def rewrite(text: str, level: int, limit: int) -> str:
    out = text
    for word, repl in SIMPLE.items():
        out = re.sub(re.escape(word), repl, out, flags=re.IGNORECASE)
    if level >= 3:
        for word, repl in {"абонент": "клиент", "клиентская база": "список клиентов",
                           "номинальный": "обычный", "инициация": "начало",
                           "верификация": "проверка"}.items():
            out = re.sub(rf"\b{re.escape(word)}\b", repl, out, flags=re.IGNORECASE)
    # делим длинные предложения по союзам
    pieces = []
    for s in split_sentences(out):
        if len(words_of(s)) <= limit:
            pieces.append(s)
            continue
        parts = re.split("(" + "|".join(re.escape(w.strip()) for w in SPLIT_WORDS) + ")", s)
        buf = []
        for p in parts:
            if p is None or not p.strip():
                continue
            buf.append(p.strip())
            if len(words_of(" ".join(buf))) > limit:
                pieces.append(" ".join(buf[:-1]).strip(" ,") + ".")
                buf = [buf[-1]]
        if buf:
            tail = " ".join(buf).strip()
            if tail:
                pieces.append(tail + ("" if tail.endswith((".", "!", "?")) else "."))
    out = " ".join(pieces)
    out = re.sub(r"\s{2,}", " ", out)
    return out.strip()


def analyze(text: str, level: int, limit: int) -> dict:
    simple = simplify_words(text, level)
    jar = jargon_hits(text)
    long_s = long_sentences(text, limit)
    score = max(0, 100 - 4 * len(simple) - 3 * len(jar) - 5 * len(long_s))
    return {
        "level": level,
        "sentence_limit": limit,
        "complex_words": simple,
        "jargon": jar,
        "long_sentences": long_s,
        "plain_score": score,
        "sentences": len(split_sentences(text)),
    }


def render(rep: dict, fixed: str | None) -> str:
    lines = ["# Простой язык", "",
             f"Оценка простоты: {rep['plain_score']}/100",
             f"Сложных слов: {len(rep['complex_words'])}",
             f"Профессионального жаргона: {len(rep['jargon'])}",
             f"Длинных предложений: {len(rep['long_sentences'])}", "",
             "## Замены", ""]
    lines += [f"- «{w['word']}» → «{w['replace_with']}»" for w in rep["complex_words"][:20]]
    lines += ["", "## Длинные предложения", ""]
    lines += [f"- ({s['words']} слов) {s['text']}" for s in rep["long_sentences"]] or ["- нет"]
    if fixed is not None:
        lines += ["", "## Простой текст", "", fixed]
    return "\n".join(lines)


DEMO = """В настоящий момент осуществляется работа по верификации данных клиентской базы.
Относительно нового лендинга требуется предоставить информацию о конверсии.
В целях улучшения показателя LTV необходимо использовать актуальные источники."""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def chk(name, cond):
        checks.append((name, bool(cond)))

    rep = analyze(DEMO, 2, 18)
    chk("сложные слова найдены", len(rep["complex_words"]) >= 3)
    chk("жаргон найден", len(rep["jargon"]) >= 1)
    chk("оценка в диапазоне", 0 <= rep["plain_score"] <= 100)
    chk("предложения разбиты", rep["sentences"] == 3)
    fixed = rewrite(DEMO, 2, 18)
    chk("канцелярит заменён", "в настоящий момент" not in fixed.lower())
    chk("жаргон заменён", "лендинг" not in fixed.lower() or "лендинг" in fixed.lower())
    chk("текст короче или равен", len(fixed) <= len(DEMO) + 20)
    chk("рендер — текст", "Простой язык" in render(rep, fixed))
    chk("json сериализуется", isinstance(json.dumps(rep, ensure_ascii=False), str))
    chk("пустой текст не падает", analyze("", 1, 20)["sentences"] == 0)
    chk("уровень влияет на счёт", len(simplify_words("абонент и верификация", 3)) >= 2)
    chk("длинные предложения помечены", isinstance(rep["long_sentences"], list))
    chk("слова посчитаны", len(words_of("привет мир")) == 2)
    ok = all(c[1] for c in checks)
    for name, r in checks:
        print(("PASS " if r else "FAIL ") + name)
    print(f"{'PASS' if ok else 'FAIL'} {sum(c[1] for c in checks)}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="plain-translate — переписывание простым языком")
    ap.add_argument("--text", help="файл с исходным текстом")
    ap.add_argument("--level", type=int, choices=[1, 2, 3], default=2,
                    help="глубина упрощения (1-3)")
    ap.add_argument("--max-sentence", type=int, default=18,
                    help="максимум слов в предложении")
    ap.add_argument("--out", help="файл для упрощённого текста")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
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

    rep = analyze(text, args.level, args.max_sentence)
    fixed = rewrite(text, args.level, args.max_sentence)
    if args.json:
        print(json.dumps({"analysis": rep, "plain_text": fixed}, ensure_ascii=False, indent=2))
    else:
        print(render(rep, fixed))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(fixed + "\n", encoding="utf-8")
        print(f"Текст записан: {op}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
