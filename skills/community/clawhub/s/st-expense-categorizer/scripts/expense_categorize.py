#!/usr/bin/env python3
"""expense-categorizerr — разнос расходов из CSV по категориям.

Формат CSV: date,description,amount[,category]
    date,description,amount
    2026-01-05,Реклама Авито,12000

Правила задаются JSON-файлом:
    {"Реклама": ["авито", "реклама"], "Подрядчики": ["стройка"]}

Использование:
    python3 expense_categorize.py --input expenses.csv
    python3 expense_categorize.py --input expenses.csv --rules rules.json --json
    python3 expense_categorize.py --demo
    python3 expense_categorize.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

DEFAULT_RULES = {
    "Реклама": ["реклам", "авито", "продвижен", "баннер", "telegram"],
    "Подрядчики": ["подряд", "стройк", "ремонт", "материал", "фотосъём"],
    "Логистика": ["такс", "логист", "курьер", "доставк"],
    "Софт и сервисы": ["подписк", "сервис", "crm", "телефон", "интернет"],
    "Прочее": ["прочее", "прочее", "other"],
}


def to_number(value: str) -> float:
    s = str(value if value is not None else "").strip().replace(" ", "").replace("\u00a0", "").replace(",", ".")
    for h in ("₽", "руб", "р."):
        s = s.replace(h, "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def fmt(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return f"{int(round(value)):,}".replace(",", " ")
    return f"{value:,.2f}".replace(",", " ")


def read_rows(path: str) -> tuple[list[dict], list[str]]:
    with Path(path).open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = [(h or "").strip() for h in (reader.fieldnames or [])]
        rows = [{k.strip(): (v.strip() if isinstance(v, str) else v)
                 for k, v in raw.items()} for raw in reader]
    return rows, header


def load_rules(path: str | None) -> dict:
    if not path:
        return {k: list(v) for k, v in DEFAULT_RULES.items()}
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    return {str(k): [str(x).lower() for x in v] for k, v in (data or {}).items()}


def categorize(rows: list[dict], rules: dict) -> dict:
    items = []
    totals: dict[str, float] = {}
    uncategorized = []
    for rec in rows:
        desc = (rec.get("description") or rec.get("назначение") or "").strip()
        amount = to_number(rec.get("amount", rec.get("сумма", "")))
        if not desc and not amount:
            continue
        explicit = (rec.get("category") or rec.get("категория") or "").strip()
        category = explicit
        if not category:
            low = desc.lower()
            for cat, keys in rules.items():
                if any(k in low for k in keys):
                    category = cat
                    break
        if not category:
            category = "Не разнесено"
            uncategorized.append(desc or "(пусто)")
        items.append({"date": rec.get("date", ""), "description": desc,
                      "amount": amount, "category": category})
        totals[category] = totals.get(category, 0.0) + amount
    grand = sum(totals.values())
    return {
        "items": items,
        "items_total": len(items),
        "totals": {k: round(v, 2) for k, v in sorted(totals.items(), key=lambda kv: -kv[1])},
        "grand_total": round(grand, 2),
        "uncategorized": uncategorized,
        "categories_total": len(totals),
    }


def render(rep: dict) -> str:
    lines = ["# Разбор расходов", "",
             f"Строк: {rep['items_total']}, категорий: {rep['categories_total']}, "
             f"итого: {fmt(rep['grand_total'])} ₽", "",
             "| Категория | Сумма | Доля |", "|---|---:|---:|"]
    for cat, total in rep["totals"].items():
        share = total / rep["grand_total"] * 100 if rep["grand_total"] else 0.0
        lines.append(f"| {cat} | {fmt(total)} | {share:.0f}% |")
    lines += ["", "## Строки", ""]
    lines += [f"- {i['category']}: {i['description']} — {fmt(i['amount'])}" for i in rep["items"]]
    if rep["uncategorized"]:
        lines += ["", "## Не разнесено", ""]
        lines += [f"- {u}" for u in rep["uncategorized"]]
    return "\n".join(lines)


DEMO_CSV = """date,description,amount
2026-01-05,Реклама Авито,12000
2026-01-07,Разработка сайта,45000
2026-01-11,Такси до объекта,900
2026-01-14,Неясный платёж,777
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def chk(name, cond):
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/expense_self_test.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    rows, header = read_rows(str(tmp))
    chk("строки прочитаны", len(rows) == 4)
    chk("колонки найдены", "description" in header and "amount" in header)

    rep = categorize(rows, DEFAULT_RULES)
    chk("строки обработаны", rep["items_total"] == 4)
    chk("реклама разнесена", "Реклама" in rep["totals"])
    chk("логистика разнесена", "Логистика" in rep["totals"])
    chk("неизвестное не разнесено", rep["uncategorized"])
    chk("итог посчитан", rep["grand_total"] == 12000 + 45000 + 900 + 777)
    chk("категории отсортированы",
        list(rep["totals"].values()) == sorted(rep["totals"].values(), reverse=True))
    chk("рендер — текст", "Разбор расходов" in render(rep))
    chk("json сериализуется", isinstance(json.dumps(rep, ensure_ascii=False), str))
    chk("готовая категория уважается",
        categorize([{"description": "X", "amount": "10", "category": "Своё"}],
                   DEFAULT_RULES)["totals"].get("Своё") == 10)
    chk("пустые строки пропущены",
        categorize([{"description": "", "amount": ""}], DEFAULT_RULES)["items_total"] == 0)
    chk("форматирование", fmt(1234567) == "1 234 567")
    chk("число с ₽", to_number("1 200 ₽") == 1200)
    tmp.unlink()
    ok = all(c[1] for c in checks)
    for name, r in checks:
        print(("PASS " if r else "FAIL ") + name)
    print(f"{'PASS' if ok else 'FAIL'} {sum(c[1] for c in checks)}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="expense-categorizerr — разнос расходов по категориям")
    ap.add_argument("--input", "-i", help="CSV с расходами")
    ap.add_argument("--rules", help="JSON с правилами категорий")
    ap.add_argument("--out", help="файл для отчёта")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/expense_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        rows, _ = read_rows(str(tmp))
        rep = categorize(rows, DEFAULT_RULES)
        tmp.unlink()
    else:
        if not args.input:
            ap.print_help()
            return 1
        p = Path(args.input)
        if not p.is_file():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        rows, _ = read_rows(args.input)
        try:
            rules = load_rules(args.rules)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        rep = categorize(rows, rules)

    text = json.dumps(rep, ensure_ascii=False, indent=2) if args.json else render(rep)
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(text + "\n", encoding="utf-8")
        print(f"Отчёт записан: {op}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
