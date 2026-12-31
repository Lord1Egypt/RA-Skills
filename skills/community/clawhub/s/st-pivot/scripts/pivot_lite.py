#!/usr/bin/env python3
"""pivot-lite — сводная таблица (pivot) из CSV без внешних библиотек.

Использование:
    python3 pivot_lite.py --input data.csv --rows category --values amount --agg sum
    python3 pivot_lite.py --input data.csv --rows month --values revenue --agg avg --top 5
    python3 pivot_lite.py --input data.csv --rows region --cols quarter --values sales
    python3 pivot_lite.py --demo
    python3 pivot_lite.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

AGGS = ("sum", "count", "avg", "min", "max")


def read_rows(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            return [], []
        header = [h.strip() for h in reader.fieldnames]
        rows = []
        for raw in reader:
            rows.append({(k.strip() if k else k): (v.strip() if isinstance(v, str) else v)
                         for k, v in raw.items()})
    return header, rows


def to_float(value: str) -> float | None:
    s = (value or "").replace(" ", "").replace("\u00a0", "").replace(",", ".")
    if s in ("", "-", "—", "н/д"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def aggregate(values: list[float], agg: str) -> float:
    if agg == "count":
        return float(len(values))
    if not values:
        return 0.0
    if agg == "sum":
        return sum(values)
    if agg == "avg":
        return sum(values) / len(values)
    if agg == "min":
        return min(values)
    if agg == "max":
        return max(values)
    raise ValueError(f"неизвестная агрегация: {agg}")


def build_pivot(rows: list[dict], rows_key: str, cols_key: str | None,
                values_key: str, agg: str) -> dict:
    row_labels: list[str] = []
    col_labels: list[str] = []
    cells: dict[tuple[str, str], list[float]] = {}
    skipped = 0
    for rec in rows:
        rlabel = (rec.get(rows_key) or "").strip() or "(пусто)"
        if rlabel not in row_labels:
            row_labels.append(rlabel)
        clabel = "(все)"
        if cols_key:
            clabel = (rec.get(cols_key) or "").strip() or "(пусто)"
        if clabel not in col_labels:
            col_labels.append(clabel)
        if agg == "count":
            value = 1.0
        else:
            parsed = to_float(rec.get(values_key, ""))
            if parsed is None:
                skipped += 1
                continue
            value = parsed
        cells.setdefault((rlabel, clabel), []).append(value)
    matrix = {r: {c: aggregate(cells.get((r, c), []), agg) for c in col_labels}
              for r in row_labels}
    def total_of(values: list[float]) -> float:
        # для count считаем сумму готовых ячеек, а не число ячеек
        return float(sum(values)) if agg == "count" else aggregate(values, agg)

    col_totals = {c: total_of([matrix[r][c] for r in row_labels]) for c in col_labels}
    row_totals = {r: total_of(list(matrix[r].values())) for r in row_labels}
    grand = total_of([v for r in row_labels for v in matrix[r].values()])
    return {
        "rows_key": rows_key,
        "cols_key": cols_key,
        "values_key": values_key,
        "agg": agg,
        "row_labels": row_labels,
        "col_labels": col_labels,
        "matrix": matrix,
        "row_totals": row_totals,
        "col_totals": col_totals,
        "grand_total": grand,
        "skipped_rows": skipped,
    }


def fmt(value: float, agg: str) -> str:
    if agg == "count":
        return str(int(round(value)))
    if abs(value - round(value)) < 1e-9:
        return f"{int(round(value)):,}".replace(",", " ")
    return f"{value:,.2f}".replace(",", " ")


def render(pivot: dict) -> str:
    rows_key = pivot["rows_key"]
    cols = pivot["col_labels"]
    width = max([len(rows_key)] + [len(str(c)) for c in cols]) + 2
    head = rows_key.ljust(width) + " | ".join(str(c).rjust(12) for c in cols)
    head += " | " + "Итого".rjust(12)
    lines = [head, "-" * len(head)]
    for r in pivot["row_labels"]:
        cells = [fmt(pivot["matrix"][r][c], pivot["agg"]).rjust(12) for c in cols]
        lines.append(r.ljust(width) + " | ".join(cells) + " | " +
                     fmt(pivot["row_totals"][r], pivot["agg"]).rjust(12))
    lines.append("-" * len(head))
    totals = [fmt(pivot["col_totals"][c], pivot["agg"]).rjust(12) for c in cols]
    lines.append("Итого".ljust(width) + " | ".join(totals) + " | " +
                 fmt(pivot["grand_total"], pivot["agg"]).rjust(12))
    if pivot["skipped_rows"]:
        lines.append(f"\nПропущено строк без числа в «{pivot['values_key']}»: {pivot['skipped_rows']}")
    return "\n".join(lines)


def top_rows(pivot: dict, n: int) -> list[dict]:
    items = [{"row": r, "total": pivot["row_totals"][r]} for r in pivot["row_labels"]]
    items.sort(key=lambda d: d["total"], reverse=True)
    return items[:n]


DEMO_CSV = """month,region,quarter,revenue,deals
2026-01,Москва,Q1,1200000,12
2026-01,Санкт-Петербург,Q1,900000,9
2026-02,Москва,Q1,1500000,15
2026-02,Санкт-Петербург,Q1,700000,7
2026-04,Москва,Q2,1800000,18
2026-04,Казань,Q2,400000,4
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/pivot_lite_self_test.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    header, rows = read_rows(tmp)
    check("заголовок прочитан", header[:3] == ["month", "region", "quarter"])
    check("строки прочитаны", len(rows) == 6)

    p1 = build_pivot(rows, "region", None, "revenue", "sum")
    check("сумма по региону Москва", abs(p1["matrix"]["Москва"]["(все)"] - 4500000) < 1e-6)
    check("итог равен сумме", abs(p1["grand_total"] - 6500000) < 1e-6)
    check("колонка одна", p1["col_labels"] == ["(все)"])

    p2 = build_pivot(rows, "region", "quarter", "revenue", "sum")
    check("строки это регионы", p2["row_labels"] == ["Москва", "Санкт-Петербург", "Казань"])
    check("колонки это кварталы", p2["col_labels"] == ["Q1", "Q2"])
    check("ячейка Москва-Q1", abs(p2["matrix"]["Москва"]["Q1"] - 2700000) < 1e-6)

    p3 = build_pivot(rows, "region", None, "deals", "count")
    check("count считает строки", p3["row_totals"]["Москва"] == 3.0)

    p4 = build_pivot(rows, "region", None, "revenue", "avg")
    check("avg по Казани", abs(p4["row_totals"]["Казань"] - 400000) < 1e-6)

    p5 = build_pivot(rows, "region", None, "revenue", "max")
    check("max по Петербургу", abs(p5["row_totals"]["Санкт-Петербург"] - 900000) < 1e-6)
    p6 = build_pivot(rows, "region", None, "revenue", "min")
    check("min по Петербургу", abs(p6["row_totals"]["Санкт-Петербург"] - 700000) < 1e-6)

    bad = build_pivot([{"r": "x", "v": "abc"}], "r", None, "v", "sum")
    check("пропущено нечисловое", bad["skipped_rows"] == 1)
    check("пустая ячейка ноль", bad["matrix"]["x"]["(все)"] == 0)

    tops = top_rows(p2, 2)
    check("top-N отсортирован", tops[0]["row"] == "Москва" and len(tops) == 2)

    txt = render(p2)
    check("рендер не пустой", "Москва" in txt and "Итого" in txt)
    check("json сериализуется", json.dumps(p2, ensure_ascii=False) is not None)
    check("форматирование числа", fmt(1234567.0, "sum") == "1 234 567")
    tmp.unlink()

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="pivot-lite — сводная таблица из CSV")
    ap.add_argument("--input", "-i", help="CSV-файл с данными")
    ap.add_argument("--rows", help="колонка для строк")
    ap.add_argument("--cols", help="колонка для столбцов (необязательно)")
    ap.add_argument("--values", help="колонка со значениями")
    ap.add_argument("--agg", default="sum", choices=AGGS, help="агрегация")
    ap.add_argument("--top", type=int, default=0, help="показать top-N строк")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--demo", action="store_true", help="демо-пример")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/pivot_lite_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        header, rows = read_rows(tmp)
        pivot = build_pivot(rows, "region", "quarter", "revenue", "sum")
        print("Демо: выручка по регионам и кварталам")
        print(render(pivot))
        print("\nTop-2 региона:")
        for item in top_rows(pivot, 2):
            print(f"  {item['row']}: {fmt(item['total'], 'sum')} ₽")
        tmp.unlink()
        return 0

    if not args.input or not args.rows:
        ap.error("нужны --input и --rows (см. --help)")
    path = Path(args.input)
    if not path.exists():
        print(f"Файл не найден: {path}", file=sys.stderr)
        return 1
    header, rows = read_rows(path)
    if not header:
        print("Пустой CSV или нет заголовка", file=sys.stderr)
        return 1
    values = args.values or header[-1]
    for key in (args.rows, values):
        if key not in header:
            print(f"Колонка '{key}' не найдена. Есть: {', '.join(header)}", file=sys.stderr)
            return 1
    if args.cols and args.cols not in header:
        print(f"Колонка '{args.cols}' не найдена. Есть: {', '.join(header)}", file=sys.stderr)
        return 1
    pivot = build_pivot(rows, args.rows, args.cols, values, args.agg)
    if args.json:
        print(json.dumps(pivot, ensure_ascii=False, indent=2))
    else:
        print(render(pivot))
        if args.top > 0:
            print(f"\nTop-{args.top}:")
            for item in top_rows(pivot, args.top):
                print(f"  {item['row']}: {fmt(item['total'], args.agg)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
