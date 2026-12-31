#!/usr/bin/env python3
"""top-n-report — отчёт «топ-N» по CSV: лидеры, доли, накопительный вклад.

Использование:
    python3 top_n_report.py --input data.csv --metric revenue --top 10
    python3 top_n_report.py --input data.csv --metric revenue --group-by region --top 5 --json
    python3 top_n_report.py --demo
    python3 top_n_report.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path


def read_csv(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = [h.strip() for h in (reader.fieldnames or [])]
        rows = [{k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in r.items()}
                for r in reader]
    return header, rows


def to_float(value: str) -> float | None:
    s = (value or "").replace(" ", "").replace("\u00a0", "").replace(",", ".")
    if s in ("", "-", "—"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def aggregate(items: list[tuple[str, float]], n: int) -> list[dict]:
    buckets: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    for label, value in items:
        buckets[label] += value
        counts[label] += 1
    ordered = sorted(buckets.items(), key=lambda kv: kv[1], reverse=True)
    total = sum(buckets.values())
    out = []
    cumulative = 0.0
    for idx, (label, value) in enumerate(ordered, start=1):
        share = 100 * value / total if total else 0.0
        cumulative += share
        out.append({"rank": idx, "label": label, "value": value, "rows": counts[label],
                    "share_pct": round(share, 2), "cumulative_pct": round(cumulative, 2)})
    return out[:n]


def build_report(rows: list[dict], metric: str, group_by: str | None, n: int,
                 skipped: list[dict]) -> dict:
    items: list[tuple[str, float]] = []
    for rec in rows:
        value = to_float(rec.get(metric, ""))
        if value is None:
            skipped.append({"row": rec})
            continue
        label = (rec.get(group_by, "") or "").strip() if group_by else "(все строки)"
        items.append((label, value))
    top = aggregate(items, n)
    total = sum(v for _, v in items)
    rest = total - sum(t["value"] for t in top)
    return {
        "metric": metric,
        "group_by": group_by,
        "top": top,
        "total": total,
        "rest_value": rest,
        "rest_pct": round(100 * rest / total, 1) if total else 0.0,
        "skipped_rows": len(skipped),
    }


def fmt(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return f"{int(round(value)):,}".replace(",", " ")
    return f"{value:,.2f}".replace(",", " ")


def render(report: dict) -> str:
    lines = [f"Топ по «{report['metric']}»"
             + (f", группировка по «{report['group_by']}»" if report["group_by"] else ", без группировки"),
             ""]
    header = f"{'#':>3} | {'Значение':<24} | {'Сумма':>14} | {'Доля':>7} | {'Накопительно':>11}"
    lines.append(header)
    lines.append("-" * len(header))
    for item in report["top"]:
        lines.append(f"{item['rank']:>3} | {item['label'][:24]:<24} | {fmt(item['value']):>14} | "
                     f"{item['share_pct']:>6}% | {item['cumulative_pct']:>10}%")
    lines.append("-" * len(header))
    lines.append(f"Всего: {fmt(report['total'])}")
    lines.append(f"Вне топа: {fmt(report['rest_value'])} ({report['rest_pct']}%)")
    if report["skipped_rows"]:
        lines.append(f"Пропущено строк без числового значения: {report['skipped_rows']}")
    return "\n".join(lines)


DEMO_CSV = """region,manager,revenue
Москва,Иванов,3200000
Москва,Петров,2800000
Санкт-Петербург,Сидоров,1900000
Казань,Никитин,900000
Казань,Орлов,800000
Тула,Медведев,400000
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/top_n_report_self_test.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    header, rows = read_csv(tmp)
    check("строки прочитаны", len(rows) == 6)
    check("заголовок есть", header[0] == "region")

    rep = build_report(rows, "revenue", "region", 10, [])
    check("четыре группы", len(rep["top"]) == 4)
    check("первый лидер Москва", rep["top"][0]["label"] == "Москва")
    check("лидер сумма верна", abs(rep["top"][0]["value"] - 6000000) < 1e-6)
    check("доля лидера", abs(rep["top"][0]["share_pct"] - 60.0) < 0.1)
    check("накопительно 60", abs(rep["top"][0]["cumulative_pct"] - 60.0) < 0.1)
    check("итог сумма", abs(rep["total"] - 10000000) < 1e-6)

    rep2 = build_report(rows, "revenue", "region", 2, [])
    check("top-2 ограничен", len(rep2["top"]) == 2)
    check("остаток посчитан", abs(rep2["rest_value"] - 2100000) < 1e-6)
    check("доля остатка", abs(rep2["rest_pct"] - 21.0) < 0.1)

    rep3 = build_report(rows, "revenue", None, 3, [])
    check("без группировки строки", rep3["top"][0]["value"] == 10000000 and rep3["top"][0]["label"] == "(все строки)")

    skipped: list[dict] = []
    rep4 = build_report([{"region": "X", "revenue": "abc"}], "revenue", "region", 5, skipped)
    check("пропуск учтён", rep4["skipped_rows"] == 1)

    check("число парсится", to_float("1 234") == 1234)
    check("запятая", to_float("12,5") == 12.5)
    check("формат", fmt(1234567) == "1 234 567")
    check("рендер", "Топ по" in render(rep))
    check("json", json.dumps(rep, ensure_ascii=False) is not None)
    tmp.unlink()

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="top-n-report — топ-N по CSV")
    ap.add_argument("--input", "-i", help="CSV-файл")
    ap.add_argument("--metric", "-m", help="колонка со значением")
    ap.add_argument("--group-by", "-g", help="колонка для группировки")
    ap.add_argument("--top", "-n", type=int, default=10, help="сколько позиций в топе")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", help="файл для записи отчёта")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/top_n_report_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        header, rows = read_csv(tmp)
        report = build_report(rows, "revenue", "region", 3, [])
        print(render(report))
        tmp.unlink()
        return 0

    if not args.input or not args.metric:
        ap.error("нужны --input и --metric (см. --help)")
    path = Path(args.input)
    if not path.exists():
        print(f"Файл не найден: {path}", file=sys.stderr)
        return 1
    header, rows = read_csv(path)
    if args.metric not in header:
        print(f"Колонка '{args.metric}' не найдена. Есть: {', '.join(header)}", file=sys.stderr)
        return 1
    if args.group_by and args.group_by not in header:
        print(f"Колонка '{args.group_by}' не найдена. Есть: {', '.join(header)}", file=sys.stderr)
        return 1
    skipped: list[dict] = []
    report = build_report(rows, args.metric, args.group_by, args.top, skipped)
    text = json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"Записано: {out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
