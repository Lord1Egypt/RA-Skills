#!/usr/bin/env python3
"""test-case-generator — генерация тест-кейсов из спецификации или фикстуры.

Формат вывода: given / when / then, чек-лист и граничные случаи.

Использование:
    python3 test_gen.py --spec spec.md
    python3 test_gen.py --spec spec.md --json
    python3 test_gen.py --demo
    python3 test_gen.py --self-test

Работает офлайн, только стандартная библиотека Python 3.12.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RULE_PATTERNS = [
    (r"\bне должен\b|\bне должна\b|\bнельзя\b|\bзапрещ|\bmust not\b", "negative"),
    (r"\bошибк|\bотказ|\bисключен|\bfail|\berror\b", "error"),
    (r"\bне более\b|\bне меньше\b|\bмаксимум\b|\bминимум\b|\bдо \d|\bот \d|\bmax|\bmin", "boundary"),
    (r"\bсрок|\bдедлайн|\bв течение\b|\bне позднее\b|\bdeadline\b", "time"),
    (r"\bесли\b|\bкогда\b|\bпри\b|\bif\b|\bwhen\b", "branch"),
    (r"\bдолжен\b|\bдолжна\b|\bдолжно\b|\bmust\b|\bshould\b", "rule"),
]

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
WORD_RE = re.compile(r"[а-яёА-ЯЁa-zA-Z0-9_]+")


def classify(sentence: str) -> str:
    low = sentence.lower()
    for pattern, kind in RULE_PATTERNS:
        if re.search(pattern, low):
            return kind
    return "rule"


def split_sentences(text: str) -> list[str]:
    parts: list[str] = []
    for block in text.splitlines():
        block = block.strip()
        if not block or block.startswith(("#", "```", "|", "- [ ]", "<!--")):
            continue
        for s in SENT_SPLIT.split(block):
            s = s.strip(" -*")
            if s:
                parts.append(s)
    return parts


def numbers_in(sentence: str) -> list[int]:
    return [int(n) for n in re.findall(r"\b(\d{1,6})\b", sentence)]


def make_case(sentence: str, index: int) -> dict:
    kind = classify(sentence)
    nums = numbers_in(sentence)
    given = "пользователь открывает функцию"
    when = sentence.rstrip(" .")
    then = "ожидаемый результат соответствует спецификации"
    edge = ""
    if kind == "boundary" and nums:
        n = nums[0]
        edge = f"граничные значения: {n - 1}, {n}, {n + 1}"
    elif kind == "negative":
        edge = "проверить отказ и текст ошибки"
    elif kind == "error":
        edge = "проверить код ошибки и отсутствие частичной записи"
    elif kind == "time":
        edge = "проверить поведение до и после срока"
    elif kind == "branch":
        edge = "проверить обе ветки условия"
    else:
        edge = "проверить границу: минимум, максимум, пустое значение"
    return {
        "id": f"TC-{index:03d}",
        "type": kind,
        "given": given,
        "when": when,
        "then": then,
        "edge_case": edge,
    }


def checklist(cases: list[dict]) -> list[str]:
    kinds = sorted({c["type"] for c in cases})
    base = [f"покрыты типы кейсов: {', '.join(kinds)}" if kinds else "кейсы не сгенерированы"]
    base.append("для каждого кейса есть given / when / then")
    base.append("для каждого кейса указаны граничные значения")
    base.append("проверить пустой ввод и максимальный ввод")
    base.append("проверить повторный запуск без двойных записей")
    base.append("проверить поведение при недоступной внешней системе")
    return base


def generate(spec: str) -> dict:
    sentences = split_sentences(spec)
    cases = [make_case(s, i + 1) for i, s in enumerate(sentences)]
    return {
        "cases": cases,
        "count": len(cases),
        "types": sorted({c["type"] for c in cases}),
        "checklist": checklist(cases),
    }


def render_report(result: dict) -> str:
    lines = [f"Тест-кейсов: {result['count']}",
             f"Типы: {', '.join(result['types']) if result['types'] else '—'}", ""]
    for c in result["cases"]:
        lines.append(f"## {c['id']} ({c['type']})")
        lines.append(f"- Given: {c['given']}")
        lines.append(f"- When: {c['when']}")
        lines.append(f"- Then: {c['then']}")
        lines.append(f"- Граница: {c['edge_case']}")
        lines.append("")
    lines.append("## Чек-лист")
    for item in result["checklist"]:
        lines.append(f"- [ ] {item}")
    return "\n".join(lines).rstrip()


DEMO_SPEC = """# Спецификация расчёта лида

Пользователь загружает список лидов из CRM.
Если список пуст, система возвращает пустой результат без ошибки.
Срок обработки не более 30 секунд на 1000 лидов.
Система не должна записывать лид в базу дважды.
При ошибке чтения файла возвращается код 3."""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def chk(name: str, ok: bool) -> None:
        checks.append((name, bool(ok)))

    chk("предложения разбиты", len(split_sentences(DEMO_SPEC)) == 5)
    chk("заголовки не попадают в кейсы",
        not any("Спецификация" in c["when"] for c in generate(DEMO_SPEC)["cases"]))
    chk("классификация находит ветку", classify("Если список пуст, вернуть пусто") == "branch")
    chk("классификация находит запрет",
        classify("Система не должна записывать лид дважды") == "negative")
    chk("классификация находит ошибку",
        classify("При ошибке чтения вернуть код 3") == "error")
    chk("классификация находит границу",
        classify("Не более 30 секунд на 1000 лидов") == "boundary")
    chk("классификация по умолчанию — правило",
        classify("Пользователь загружает список") == "rule")

    res = generate(DEMO_SPEC)
    chk("кейсы сгенерированы", res["count"] == 5)
    chk("у кейса есть id", res["cases"][0]["id"] == "TC-001")
    chk("у кейса есть given/when/then",
        all(k in res["cases"][0] for k in ("given", "when", "then")))
    chk("у кейса есть граничный случай", bool(res["cases"][0]["edge_case"]))
    chk("чек-лист не пуст", len(res["checklist"]) >= 4)
    chk("в чек-листе есть границы",
        any("гранич" in i.lower() for i in res["checklist"]))
    chk("отчёт содержит заголовок кейса", "TC-001" in render_report(res))
    chk("пустая спецификация даёт 0 кейсов", generate("")["count"] == 0)
    chk("пустая спецификация не падает", isinstance(generate("")["checklist"], list))
    chk("числа извлекаются", numbers_in("не более 30 секунд") == [30])
    chk("типы уникальны", len(res["types"]) == len(set(res["types"])))

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="test-case-generator — генерация тест-кейсов из спецификации")
    ap.add_argument("--spec", help="файл со спецификацией")
    ap.add_argument("--json", action="store_true", help="JSON в stdout")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        spec = DEMO_SPEC
    elif args.spec:
        p = Path(args.spec).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        spec = p.read_text(encoding="utf-8", errors="ignore")
    else:
        ap.print_help()
        return 1

    result = generate(spec)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
