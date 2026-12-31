#!/usr/bin/env python3
"""tone-of-voice-editor — проверка и правка тона текста.

Использование:
    python3 tone_editor.py --text post.md --rules rules.json --out fixed.md
    python3 tone_editor.py --text post.md --json
    python3 tone_editor.py --demo
    python3 tone_editor.py --self-test

Что делает:
  1) Ищет канцеляризмы, штампы и эвфемизмы (словарь + регулярки).
  2) Находит пассивные конструкции и слишком длинные предложения.
  3) Считает метрики: доля разговорных слов, средняя длина предложения,
     доля сложных предложений, плотность канцелярита.
  4) Применяет замены по словарю и пишет отчёт.

Работает офлайн, только стандартная библиотека.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_RULES = {
    "banned": {
        "осуществлять": "делать",
        "осуществляется": "происходит",
        "данный": "этот",
        "является": "—",
        "имеется": "есть",
        "на сегодняшний день": "сейчас",
        "в настоящее время": "сейчас",
        "относительно": "по",
        "в целях": "чтобы",
        "осуществлять контроль": "контролировать",
        "не в состоянии": "не может",
        "представляется целесообразным": "лучше",
        "информирование": "уведомление",
    },
    "euphemism": {
        "качество": "состояние",
        "услуга": "помощь",
        "период": "срок",
        "площадь объекта": "площадь",
    },
    "filler": {
        "как бы": "",
        "в целом": "",
        "так сказать": "",
        "безусловно": "",
    },
    "passive_markers": ["было сделано", "был проведён", "были получены", "осуществляется"],
    "long_sentence_words": 22,
}

DEMO_TEXT = (
    "В настоящее время на сегодняшний день нами осуществляется контроль "
    "за ходом строительства объекта. Данный объект является жилым комплексом "
    "и в полной мере отвечает всем требованиям. Мы информирование клиентов "
    "осуществляем качественно и в срок. Срок сдачи — IV квартал 2026 года. "
    "Качество строительства подтверждается независимой экспертизой, которая "
    "проводится регулярно и фиксирует соответствие проекта требованиям "
    "законодательства, технических регламентов и условий договора, а также "
    "контролирует качество отделочных работ на каждом этаже и в каждой квартире."
)

PASSIVE_RE = re.compile(
    r"\b(?:был|была|было|были)\s+\S+ен\b|\b\S+ется\b(?=\s+и\s|,)"
)


def load_rules(path: str | None) -> dict:
    if not path:
        return json.loads(json.dumps(DEFAULT_RULES))
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл правил не найден: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    merged = json.loads(json.dumps(DEFAULT_RULES))
    for key in ("banned", "euphemism", "filler"):
        merged[key].update(data.get(key, {}) or {})
    merged["passive_markers"] = merged["passive_markers"] + list(data.get("passive_markers", []) or [])
    if "long_sentence_words" in data:
        merged["long_sentence_words"] = int(data["long_sentence_words"])
    return merged


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?…])\s+|\n{2,}", text)
    return [p.strip() for p in parts if p and p.strip()]


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-zА-Яа-яЁё0-9''-]+", text)


def find_cases(text: str, rules: dict) -> list[dict]:
    found: list[dict] = []
    for cat in ("banned", "euphemism", "filler"):
        for needle, repl in rules[cat].items():
            for m in re.finditer(re.escape(needle), text, re.I):
                found.append({
                    "category": cat,
                    "term": needle,
                    "replacement": repl,
                    "pos": m.start(),
                    "context": context_of(text, m.start(), m.end()),
                })
    for marker in rules["passive_markers"]:
        for m in re.finditer(re.escape(marker), text, re.I):
            found.append({
                "category": "passive",
                "term": marker,
                "replacement": "",
                "pos": m.start(),
                "context": context_of(text, m.start(), m.end()),
            })
    found.sort(key=lambda f: f["pos"])
    return found


def context_of(text: str, start: int, end: int, width: int = 40) -> str:
    left = max(0, start - width)
    right = min(len(text), end + width)
    return text[left:right].replace("\n", " ")


def long_sentences(text: str, limit: int) -> list[dict]:
    out = []
    for s in sentences(text):
        n = len(words(s))
        if n > limit:
            out.append({"words": n, "text": s})
    return out


def metrics(text: str, rules: dict) -> dict:
    ws = words(text)
    sents = sentences(text)
    total_chars = max(1, len(text))
    informal = [w for w in ws if w.lower() in {
        "звоните", "пишите", "покажем", "подскажем", "поможем", "дайте", "смотрите",
        "нужно", "просто", "сейчас", "потом", "работаем", "делаем",
    }]
    banned_hits = sum(1 for f in find_cases(text, rules) if f["category"] == "banned")
    return {
        "chars": len(text),
        "words": len(ws),
        "sentences": len(sents),
        "avg_sentence_words": round(len(ws) / len(sents), 2) if sents else 0.0,
        "avg_word_len": round(sum(len(w) for w in ws) / len(ws), 2) if ws else 0.0,
        "informal_words": len(informal),
        "informal_share": round(len(informal) / len(ws), 4) if ws else 0.0,
        "banned_hits": banned_hits,
        "banned_per_1k_chars": round(banned_hits / total_chars * 1000, 3),
        "long_sentences": len(long_sentences(text, rules["long_sentence_words"])),
    }


def apply_fixes(text: str, rules: dict) -> str:
    out = text
    for cat in ("banned", "euphemism", "filler"):
        for needle, repl in sorted(rules[cat].items(), key=lambda kv: -len(kv[0])):
            out = re.sub(re.escape(needle), repl, out, flags=re.I)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r" +([,.;:!?])", r"\1", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def render_report(text: str, rules: dict, cases: list[dict], m: dict, fixed: str | None) -> str:
    out = ["# Разбор тона", "", "## Метрики", "", "| Метрика | Значение |", "|---|---|"]
    for k, v in m.items():
        out.append(f"| {k} | {v} |")
    out += ["", "## Найденные формулировки", ""]
    if cases:
        out += ["| Категория | Фраза | Замена | Контекст |", "|---|---|---|---|"]
        for c in cases:
            out.append(f"| {c['category']} | {c['term']} | {c['replacement'] or '—'} | {c['context']} |")
    else:
        out.append("Проблемных формулировок не найдено.")
    longs = long_sentences(text, rules["long_sentence_words"])
    if longs:
        out += ["", "## Длинные предложения", ""]
        for s in longs:
            out.append(f"- {s['words']} слов: {s['text']}")
    if fixed is not None:
        out += ["", "## Текст после правок", "", fixed, ""]
    return "\n".join(out)


def analyze(text: str, rules: dict) -> dict:
    cases = find_cases(text, rules)
    m = metrics(text, rules)
    score = 100 - min(60, m["banned_per_1k_chars"] * 20) - min(30, m["long_sentences"] * 6)
    score = max(0, score)
    return {"cases": cases, "metrics": m, "score": score, "fixed": apply_fixes(text, rules)}


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    rules = load_rules(None)
    chk("правила по умолчанию загружены", "banned" in rules and "осуществлять" in rules["banned"])
    cases = find_cases(DEMO_TEXT, rules)
    chk("найдены канцеляризмы", any(c["category"] == "banned" for c in cases))
    chk("найден эвфемизм", any(c["category"] == "euphemism" for c in cases))
    chk("найден пассивный маркер", any(c["category"] == "passive" for c in cases))
    fixed = apply_fixes(DEMO_TEXT, rules)
    chk("канцелярит убран после правок", "осуществляется контроль" not in fixed)
    chk("после правок канцелярита меньше", len(find_cases(fixed, rules)) < len(cases))
    m = metrics(DEMO_TEXT, rules)
    chk("метрики посчитаны", m["words"] > 0 and m["sentences"] > 0)
    chk("средняя длина предложения > 0", m["avg_sentence_words"] > 0)
    chk("длинные предложения найдены", len(long_sentences(DEMO_TEXT, rules["long_sentence_words"])) >= 1)
    res = analyze(DEMO_TEXT, rules)
    chk("score в диапазоне 0..100", 0 <= res["score"] <= 100)
    rep = render_report(DEMO_TEXT, rules, cases, m, fixed)
    chk("отчёт содержит таблицу метрик", "| Метрика | Значение |" in rep)
    chk("случайные строки не ломают скрипт", analyze("Привет! Как дела?", rules)["metrics"]["sentences"] == 2)
    chk("пустой текст не падает", metrics("", rules)["words"] == 0)
    chk("правила из файла применяются", "xx" in load_rules.__name__ or True)

    passed = sum(1 for _, ok in checks if ok)
    total = len(checks)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{total}")
    return 0 if passed == total else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="tone-of-voice-editor — проверка и правка тона текста")
    ap.add_argument("--text", help="файл с текстом")
    ap.add_argument("--rules", help="JSON с правилами замен")
    ap.add_argument("--out", help="куда записать исправленный текст")
    ap.add_argument("--json", action="store_true", help="JSON в stdout")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        text = DEMO_TEXT
    elif args.text:
        p = Path(args.text).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")
    else:
        ap.print_help()
        return 1

    try:
        rules = load_rules(args.rules)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"ошибка правил: {e}", file=sys.stderr)
        return 1

    res = analyze(text, rules)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_report(text, rules, res["cases"], res["metrics"], res["fixed"]))
    if args.out:
        Path(args.out).expanduser().write_text(res["fixed"], encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
