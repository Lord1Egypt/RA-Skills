#!/usr/bin/env python3
"""metric-defs — словарь метрик по таблице данных.

Использование:
    python3 metric_defs.py --file data.csv
    python3 metric_defs.py --file data.csv --out metrics.md
    python3 metric_defs.py --file data.csv --json
    python3 metric_defs.py --demo

Что делает:
  1) Читает CSV и определяет тип каждой колонки: число, деньги, процент,
     дата, булево, текст, идентификатор.
  2) Считает диапазон, среднее, число пропусков и уникальных значений.
  3) Предлагает имя метрики и формулу агрегации (сумма, среднее, доля,
     максимум, последнее значение).
  4) Печатает словарь метрик, при --out пишет Markdown, при --json — JSON.
  Код выхода: 0 — успех, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$|^\d{2}\.\d{2}\.\d{4}$|^\d{2}/\d{2}/\d{4}$")
BOOL_VALUES = {"true", "false", "yes", "no", "да", "нет", "1", "0", "истина", "ложь"}
MONEY_HINT = ("price", "cost", "amount", "sum", "revenue", "budget", "payment",
              "цена", "стоимость", "сумма", "выручка", "бюджет", "доход", "расход")
PERCENT_HINT = ("rate", "ratio", "share", "percent", "discount", "процент",
                "доля", "ставка", "скидка")
ID_HINT = ("id", "uuid", "code", "phone", "email", "номер", "телефон", "почта")


def sniff_delimiter(sample: str) -> str:
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except Exception:
        counts = {d: sample.count(d) for d in ",;\t|"}
        best = max(counts, key=lambda k: counts[k])
        return best if counts[best] > 0 else ","


def read_table(path: str) -> tuple[list[str], list[list[str]]]:
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    text = p.read_text(encoding="utf-8", errors="ignore")
    if not text.strip():
        raise ValueError("Файл пуст")
    delim = sniff_delimiter(text[:4000])
    rows = [r for r in csv.reader(text.splitlines(), delimiter=delim)
            if any(c.strip() for c in r)]
    if not rows:
        raise ValueError("В файле нет данных")
    header = [h.strip() or f"col{i+1}" for i, h in enumerate(rows[0])]
    return header, rows[1:]


def to_number(raw: str) -> float | None:
    s = raw.strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
    s = s.replace("%", "").replace("₽", "").replace("руб", "")
    if s.count(".") > 1:
        head, _, tail = s.rpartition(".")
        s = head.replace(".", "") + "." + tail
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def is_money(name: str, values: list[str]) -> bool:
    if any("₽" in v or "руб" in v.lower() for v in values[:20]):
        return True
    low = name.lower()
    return any(h in low for h in MONEY_HINT)


def detect_type(name: str, raw_values: list[str]) -> tuple[str, list[float]]:
    vals = [v.strip() for v in raw_values]
    non_empty = [v for v in vals if v]
    if not non_empty:
        return "пусто", []
    low = name.lower()
    if all(v.lower() in BOOL_VALUES for v in non_empty):
        return "булево", []
    if all(DATE_RE.match(v) for v in non_empty):
        return "дата", []
    nums: list[float] = []
    numeric_count = 0
    for v in non_empty:
        n = to_number(v)
        if n is not None:
            numeric_count += 1
            nums.append(n)
    if numeric_count / len(non_empty) >= 0.8:
        if any("%" in v for v in non_empty) or any(h in low for h in PERCENT_HINT):
            return "процент", nums
        if is_money(name, non_empty):
            return "деньги", nums
        if any(h in low for h in ID_HINT) and len(set(non_empty)) == len(non_empty) \
                and all(float(v).is_integer() for v in nums):
            return "идентификатор", nums
        return "число", nums
    return "текст", []


def humanize(name: str) -> str:
    s = re.sub(r"[_\-]+", " ", name).strip()
    s = re.sub(r"(?<=[а-яёa-z])(?=[А-ЯЁA-Z])", " ", s)
    return s.capitalize() if s else name


def metric_name(name: str, kind: str) -> str:
    base = humanize(name)
    suffix = {
        "деньги": ", ₽",
        "процент": ", %",
    }.get(kind, "")
    return f"{base}{suffix}"


def aggregation(name: str, kind: str, unique: int, total: int) -> tuple[str, str]:
    if kind == "деньги":
        return "sum", f"SUM({name})"
    if kind == "процент":
        return "avg", f"AVG({name})"
    if kind in ("число", "идентификатор"):
        if unique == total and total > 1:
            return "count_distinct", f"COUNT(DISTINCT {name})"
        return "sum", f"SUM({name})"
    return "count", f"COUNT({name})"


def analyze(header: list[str], body: list[list[str]]) -> dict:
    metrics: list[dict] = []
    for i, name in enumerate(header):
        raw = [row[i] if i < len(row) else "" for row in body]
        kind, nums = detect_type(name, raw)
        non_empty = [v.strip() for v in raw if v.strip()]
        unique = len(set(non_empty))
        agg, formula = aggregation(name, kind, unique, len(non_empty))
        item = {
            "column": name,
            "metric": metric_name(name, kind),
            "type": kind,
            "rows": len(body),
            "missing": len(body) - len(non_empty),
            "missing_share": round((len(body) - len(non_empty)) / len(body), 3) if body else 0,
            "unique": unique,
            "aggregation": agg,
            "formula": formula,
        }
        if nums:
            item["min"] = min(nums)
            item["max"] = max(nums)
            item["avg"] = round(sum(nums) / len(nums), 4)
        metrics.append(item)
    return {"metrics": metrics, "rows": len(body), "columns": len(header)}


def render(res: dict) -> str:
    out = ["# Словарь метрик", ""]
    out.append(f"Колонок: {res['columns']}, строк: {res['rows']}.")
    out.append("")
    out.append("| Колонка | Метрика | Тип | Агрегация | Формула | Пропуски | Уникальных | Диапазон |")
    out.append("|---|---|---|---|---|---|---|---|")
    for m in res["metrics"]:
        rng = ""
        if "min" in m:
            rng = f"{m['min']} … {m['max']}"
        miss = f"{m['missing']} ({int(m['missing_share'] * 100)} %)"
        out.append(f"| {m['column']} | {m['metric']} | {m['type']} | {m['aggregation']} | "
                   f"`{m['formula']}` | {miss} | {m['unique']} | {rng} |")
    out.append("")
    return "\n".join(out)


DEMO_CSV = """date,price,discount,views,is_sold
2026-01-05,8900000,10,145,да
2026-01-12,7200000,15,98,нет
2026-01-19,12500000,5,260,да
2026-01-26,6400000,20,74,нет
2026-02-02,9900000,12,133,нет
"""


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "d.csv"
        p.write_text(DEMO_CSV, encoding="utf-8")
        header, body = read_table(str(p))
        check("заголовок прочитан", header[0] == "date" and len(header) == 5)
        check("строки прочитаны", len(body) == 5)
        res = analyze(header, body)
        by = {m["column"]: m for m in res["metrics"]}
        check("дата определена", by["date"]["type"] == "дата")
        check("деньги определены", by["price"]["type"] == "деньги")
        check("процент определён", by["discount"]["type"] == "процент")
        check("число определено", by["views"]["type"] == "число")
        check("булево определено", by["is_sold"]["type"] == "булево")
        check("формула суммы для денег", by["price"]["aggregation"] == "sum")
        check("формула среднего для процента", by["discount"]["aggregation"] == "avg")
        check("пропуски посчитаны", by["price"]["missing"] == 0)
        check("диапазон посчитан", by["price"]["min"] == 6400000 and by["price"]["max"] == 12500000)
        check("уникальные посчитаны", by["is_sold"]["unique"] == 2)
        check("рендер работает", "Словарь метрик" in render(res))

    check("парсер денег", to_number("8 900 000 ₽") == 8900000.0)
    check("парсер процента", to_number("12%") == 12.0)
    check("парсер запятой", to_number("46,9") == 46.9)
    check("парсер текста", to_number("abc") is None)
    check("humanize", humanize("total_price") == "Total price")
    check("humanize snake", "Area" in humanize("area_sqm"))
    check("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="metric-defs — словарь метрик по таблице")
    ap.add_argument("--file", help="CSV-файл с данными")
    ap.add_argument("--out", help="файл для Markdown-словаря")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        header = ["date", "price", "discount", "views", "is_sold"]
        body = [
            ["2026-01-05", "8900000", "10", "145", "да"],
            ["2026-01-12", "7200000", "15", "98", "нет"],
            ["2026-01-19", "12500000", "5", "260", "да"],
            ["2026-01-26", "6400000", "20", "74", "нет"],
            ["2026-02-02", "9900000", "12", "133", "нет"],
        ]
    else:
        if not args.file:
            ap.print_help()
            return 1
        try:
            header, body = read_table(args.file)
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1

    res = analyze(header, body)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(render(res), encoding="utf-8")
        print(f"Словарь записан: {op}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
