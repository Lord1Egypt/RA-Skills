#!/usr/bin/env python3
"""budget-check — сверка бюджета «план против факта» по CSV.

Формат CSV (колонки): category,plan,fact[,note]
    category,plan,fact
    Реклама,50000,61000

Использование:
    python3 budget_check.py --input budget.csv --tolerance 5
    python3 budget_check.py --input budget.csv --tolerance 5 --json --out report.json
    python3 budget_check.py --demo
    python3 budget_check.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

MONEY_HINTS = ("₽", "руб", "р.")


def to_number(value: str) -> float | None:
    s = (value or "").strip().replace(" ", "").replace("\u00a0", "").replace(",", ".")
    for hint in MONEY_HINTS:
        s = s.replace(hint, "")
    if s in ("", "-", "—"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def read_budget(path: Path) -> tuple[list[dict], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = [(h or "").strip() for h in (reader.fieldnames or [])]
        rows = []
        for raw in reader:
            rec = {(k or "").strip(): (v.strip() if isinstance(v, str) else v)
                   for k, v in raw.items()}
            rows.append(rec)
    return rows, header


def check_budget(rows: list[dict], tolerance: float) -> dict:
    items = []
    skipped = []
    plan_total = 0.0
    fact_total = 0.0
    for rec in rows:
        category = (rec.get("category") or rec.get("статья") or "").strip() or "(без категории)"
        plan = to_number(rec.get("plan", ""))
        fact = to_number(rec.get("fact", ""))
        if plan is None or fact is None:
            skipped.append(category)
            continue
        delta = fact - plan
        delta_pct = 100 * delta / plan if plan else (0.0 if delta == 0 else 100.0)
        status = "ok"
        if abs(delta_pct) > tolerance:
            status = "over" if delta > 0 else "under"
        plan_total += plan
        fact_total += fact
        items.append({"category": category, "plan": plan, "fact": fact, "delta": delta,
                      "delta_pct": round(delta_pct, 1), "status": status,
                      "note": rec.get("note", "")})
    over = [i for i in items if i["status"] == "over"]
    under = [i for i in items if i["status"] == "under"]
    total_delta = fact_total - plan_total
    return {
        "tolerance_pct": tolerance,
        "items": items,
        "plan_total": plan_total,
        "fact_total": fact_total,
        "total_delta": total_delta,
        "total_delta_pct": round(100 * total_delta / plan_total, 1) if plan_total else 0.0,
        "over": over,
        "under": under,
        "skipped": skipped,
        "over_total": sum(i["delta"] for i in over),
        "under_total": -sum(i["delta"] for i in under),
    }


def fmt(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return f"{int(round(value)):,}".replace(",", " ")
    return f"{value:,.2f}".replace(",", " ")


def render(report: dict) -> str:
    lines = [f"Сверка бюджета (допуск ±{report['tolerance_pct']}%)", ""]
    header = f"{'Статья':<26} | {'План':>12} | {'Факт':>12} | {'Δ':>12} | {'Δ%':>7} | Статус"
    lines.append(header)
    lines.append("-" * len(header))
    for item in report["items"]:
        status = {"ok": "ок", "over": "перерасход", "under": "недобор"}[item["status"]]
        lines.append(f"{item['category'][:26]:<26} | {fmt(item['plan']):>12} | "
                     f"{fmt(item['fact']):>12} | {fmt(item['delta']):>12} | "
                     f"{item['delta_pct']:>6}% | {status}")
    lines.append("-" * len(header))
    lines.append(f"{'Итого':<26} | {fmt(report['plan_total']):>12} | "
                 f"{fmt(report['fact_total']):>12} | {fmt(report['total_delta']):>12} | "
                 f"{report['total_delta_pct']:>6}% |")
    lines.append("")
    if report["over"]:
        lines.append(f"Перерасход по {len(report['over'])} статьям: "
                     f"{fmt(report['over_total'])} ₽")
    if report["under"]:
        lines.append(f"Недобор по {len(report['under'])} статьям: {fmt(report['under_total'])} ₽")
    if not report["over"] and not report["under"]:
        lines.append("Отклонений за допуском нет.")
    if report["skipped"]:
        lines.append("Пропущены строки без чисел: " + ", ".join(report["skipped"][:10]))
    return "\n".join(lines)


DEMO_CSV = """category,plan,fact
Реклама,50000,61000
Подрядчики,120000,110000
Фотосъёмка,15000,15000
Сервис,8000,12000
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/budget_check_self_test.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    rows, header = read_budget(tmp)
    check("строки прочитаны", len(rows) == 4)
    check("колонки есть", "category" in header and "plan" in header and "fact" in header)

    rep = check_budget(rows, 5)
    check("план посчитан", abs(rep["plan_total"] - 193000) < 1e-6)
    check("факт посчитан", abs(rep["fact_total"] - 198000) < 1e-6)
    check("перерасход найден", len(rep["over"]) == 2)
    check("недобор найден", len(rep["under"]) == 1)
    check("в пределах допуска", any(i["category"] == "Фотосъёмка" and i["status"] == "ok"
                                   for i in rep["items"]))
    check("сумма перерасхода", abs(rep["over_total"] - 15000) < 1e-6)
    check("сумма недобора", abs(rep["under_total"] - 10000) < 1e-6)
    check("итоговая дельта", abs(rep["total_delta"] - 5000) < 1e-6)
    check("процент итога", abs(rep["total_delta_pct"] - 2.59) < 0.15)

    rep0 = check_budget(rows, 0)
    check("нулевой допуск всё подмечает", len(rep0["over"]) + len(rep0["under"]) == 3)

    rep100 = check_budget(rows, 100)
    check("большой допуск не ругается", len(rep100["over"]) == 0 and len(rep100["under"]) == 0)

    skipped = check_budget([{"category": "X", "plan": "", "fact": "10"}], 5)
    check("пустые пропущены", len(skipped["skipped"]) == 1)

    check("число с ₽", to_number("50 000 ₽") == 50000)
    check("число с запятой", to_number("12,5") == 12.5)
    check("форматирование", fmt(1234567) == "1 234 567")
    check("рендер", "Сверка бюджета" in render(rep))
    check("json сериализуется", json.dumps(rep, ensure_ascii=False) is not None)
    tmp.unlink()

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="budget-check — сверка бюджета план/факт")
    ap.add_argument("--input", "-i", help="CSV с колонками category,plan,fact")
    ap.add_argument("--tolerance", "-t", type=float, default=5.0, help="допуск в процентах")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", help="файл для отчёта")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/budget_check_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        rows, _ = read_budget(tmp)
        print(render(check_budget(rows, args.tolerance)))
        tmp.unlink()
        return 0

    if not args.input:
        ap.error("нужен --input (см. --help)")
    path = Path(args.input)
    if not path.exists():
        print(f"Файл не найден: {path}", file=sys.stderr)
        return 1
    rows, header = read_budget(path)
    if "category" not in header and "статья" not in header:
        print("Нет колонки category. Колонки: " + ", ".join(header), file=sys.stderr)
        return 1
    report = check_budget(rows, args.tolerance)
    text = json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"Записано: {out}")
    else:
        print(text)
    return 2 if report["over"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
