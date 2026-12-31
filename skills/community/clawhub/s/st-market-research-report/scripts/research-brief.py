#!/usr/bin/env python3
"""Сбор досье по теме/компании/объекту: источники, структура, проверка утверждений.

Использование:
    python3 brief.py --topic "Тема" [--sources sources.json] [--claims claims.json] [--out DIR] [--demo]

Принцип проверки — «одна независимая проверка сверяет другую» (model-council):
каждое утверждение проверяется минимум двумя независимыми способами
(источник + пересчёт), и только совпавшие значения помечаются «подтверждено».
Ключи и интернет не нужны. Режим --demo работает офлайн.
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import json
from pathlib import Path

REPORT_STRUCTURE = [
    ("1. Резюме", "3–5 предложений: кто/что это, зачем это досье, главный вывод."),
    ("2. Источники", "Таблица: источник, тип, дата, что из него взято, уровень доверия."),
    ("3. Ключевые факты", "Таблица: факт, значение, источник, статус проверки."),
    ("4. Цифры и расчёты", "Формула, входные данные, результат, сверка со вторым способом."),
    ("5. Риски и ограничения", "Что не удалось проверить, где источники расходятся."),
    ("6. Выводы и следующие шаги", "3–5 пунктов с приоритетом."),
]

VERDICT_RULES = {
    "подтверждено": "Два независимых способа дали одно значение (совпадение в пределах округления).",
    "не подтверждено": "Способы разошлись или подтверждения нет — в публикацию не идёт.",
    "требует проверки": "Есть только один источник или он вторичный.",
}

DEMO_SOURCES = [
    {"источник": "Официальный сайт компании", "тип": "первичный", "дата": "2026-11-20",
     "что взято": "Описание продукта, условия", "доверие": "высокое"},
    {"источник": "Годовой отчёт (PDF)", "тип": "первичный", "дата": "2026-03-01",
     "что взято": "Выручка, число клиентов", "доверие": "высокое"},
    {"источник": "Отраслевой обзор", "тип": "вторичный", "дата": "2026-09-05",
     "что взято": "Оценка рынка", "доверие": "среднее"},
]

DEMO_CLAIMS = [
    {"утверждение": "Выручка за 2025 год — 42,3 млн ₽", "значение": "42,3 млн ₽",
     "проверка_источник": "42,3 млн ₽", "проверка_пересчёт": "42,3 млн ₽",
     "источники": ["Годовой отчёт (PDF)"], "риск": "высокий"},
    {"утверждение": "Число клиентов выросло на 18%", "значение": "18%",
     "проверка_источник": "18%", "проверка_пересчёт": "17,6%",
     "источники": ["Годовой отчёт (PDF)"], "риск": "средний"},
    {"утверждение": "Срок сдачи объекта — 4 квартал 2027", "значение": "Q4 2027",
     "проверка_источник": "Q4 2027", "проверка_пересчёт": "",
     "источники": ["Официальный сайт компании"], "риск": "высокий"},
]


def verdict(claim: dict) -> tuple:
    a = str(claim.get("проверка_источник") or "").strip()
    b = str(claim.get("проверка_пересчёт") or "").strip()
    if not a or not b:
        return "требует проверки", "Есть только один способ проверки или нет ни одного."
    if a == b:
        return "подтверждено", "Оба независимых способа дали одно значение."
    return "не подтверждено", "Значения способов расходятся: «%s» и «%s»." % (a, b)


def build_report(topic: str, sources: list, claims: list) -> str:
    lines = ["# Досье: %s" % topic, "", "## 1. Резюме", "",
             "Досье собрано по теме «%s». Источников: %d, проверяемых утверждений: %d."
             % (topic, len(sources), len(claims)), ""]
    lines += ["## 2. Источники", "", "| Источник | Тип | Дата | Что взято | Доверие |",
              "|---|---|---|---|---|"]
    for s in sources:
        lines.append("| %s | %s | %s | %s | %s |" % (
            s.get("источник", ""), s.get("тип", ""), s.get("дата", ""),
            s.get("что взято", ""), s.get("доверие", "")))
    lines += ["", "## 3–4. Ключевые факты и проверка утверждений", "",
              "| Утверждение | Значение | Способ 1 (источник) | Способ 2 (пересчёт) | Вердикт | Что делаем |",
              "|---|---|---|---|---|---|"]
    for c in claims:
        v, why = verdict(c)
        action = ("оставляем" if v == "подтверждено"
                  else ("уточняем" if v == "требует проверки" else "снимаем или перепроверяем"))
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            c.get("утверждение", ""), c.get("значение", ""),
            c.get("проверка_источник", "—") or "—",
            c.get("проверка_пересчёт", "—") or "—", v, action))
        lines.append("")
        lines.append("  - %s — %s" % (why, VERDICT_RULES[v]))
    lines += ["", "## 5. Риски и ограничения", ""]
    risky = [c for c in claims if verdict(c)[0] != "подтверждено"]
    if risky:
        for c in risky:
            lines.append("- Не подтверждено: %s (%s)" % (c.get("утверждение", ""), verdict(c)[0]))
    else:
        lines.append("- Все утверждения подтверждены двумя независимыми способами.")
    lines += ["", "## 6. Выводы и следующие шаги", ""]
    for i, (title, hint) in enumerate(REPORT_STRUCTURE[-1:], 1):
        lines.append("%d. %s" % (i, hint))
    lines += ["", "## Структура отчёта (шаблон)", ""]
    for t, h in REPORT_STRUCTURE:
        lines.append("- **%s** — %s" % (t, h))
    return "\n".join(lines)


def load_json(path: str, default):
    if not path:
        return default
    p = Path(path).expanduser()
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Сбор досье с проверкой утверждений")
    ap.add_argument("--topic", default="Тема", help="тема, компания или объект")
    ap.add_argument("--sources", default="", help="JSON со списком источников")
    ap.add_argument("--claims", default="", help="JSON со списком утверждений")
    ap.add_argument("--out", default="", help="каталог для выгрузки")
    ap.add_argument("--demo", action="store_true", help="оффлайн-пример")
    args = ap.parse_args(argv)

    sources = load_json(args.sources, DEMO_SOURCES if (args.demo or not args.sources) else [])
    claims = load_json(args.claims, DEMO_CLAIMS if (args.demo or not args.claims) else [])
    report = build_report(args.topic, sources, claims)

    if args.out:
        outdir = Path(args.out).expanduser()
    elif args.demo:
        import tempfile
        outdir = Path(tempfile.mkdtemp(prefix="market-research-report-demo-"))
    else:
        outdir = Path.cwd()
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / "brief.md"
    path.write_text(report, encoding="utf-8")
    print(report)
    print("\nСохранено: %s" % path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
