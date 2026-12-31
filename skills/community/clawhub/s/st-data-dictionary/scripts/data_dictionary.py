#!/usr/bin/env python3
"""data-dictionary — словарь данных по CSV: типы, диапазоны, пропуски, уникальность.

Использование:
    python3 data_dictionary.py --input data.csv
    python3 data_dictionary.py --input data.csv --json --out dict.json
    python3 data_dictionary.py --demo
    python3 data_dictionary.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

INT_RE = re.compile(r"^[+-]?\d+$")
FLOAT_RE = re.compile(r"^[+-]?\d+[.,]\d+$")
MONEY_RE = re.compile(r"^[+-]?[\d\s\u00a0]+([.,]\d+)?\s*(₽|руб\.?|р\.)$", re.I)
DATE_RE = re.compile(r"^\d{1,2}[./-]\d{1,2}[./-]\d{2,4}$|^\d{4}-\d{2}-\d{2}$")
BOOL_WORDS = {"да", "нет", "true", "false", "yes", "no", "истина", "ложь"}


def to_number(value: str) -> float | None:
    s = re.sub(r"[^\d.,\-+]", "", value.replace("\u00a0", " ")).replace(" ", "").replace(",", ".")
    if s in ("", "-", "—"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def infer_type(values: list[str]) -> str:
    filled = [v for v in values if v.strip() not in ("", "-", "—", "н/д")]
    if not filled:
        return "empty"
    if all(INT_RE.match(v.strip()) for v in filled):
        return "int"
    if all(FLOAT_RE.match(v.strip()) for v in filled):
        return "float"
    if all(MONEY_RE.match(v.strip()) for v in filled):
        return "money"
    if all(DATE_RE.match(v.strip()) for v in filled):
        return "date"
    if all(v.strip().lower() in BOOL_WORDS for v in filled):
        return "bool"
    return "text"


def column_profile(name: str, values: list[str]) -> dict:
    filled = [v for v in values if v.strip() not in ("", "-", "—", "н/д")]
    total = len(values)
    type_ = infer_type(values)
    profile: dict = {
        "name": name,
        "type": type_,
        "rows": total,
        "filled": len(filled),
        "empty": total - len(filled),
        "empty_pct": round(100 * (total - len(filled)) / total, 1) if total else 0.0,
        "unique": len(set(filled)),
    }
    if type_ in ("int", "float", "money"):
        nums = [n for n in (to_number(v) for v in filled) if n is not None]
        if nums:
            profile["min"] = min(nums)
            profile["max"] = max(nums)
            profile["avg"] = round(sum(nums) / len(nums), 2)
    else:
        counter = Counter(filled)
        top = counter.most_common(5)
        profile["top_values"] = [{"value": v, "count": c, "pct": round(100 * c / len(filled), 1)}
                                  for v, c in top] if filled else []
        lengths = [len(v) for v in filled]
        if lengths:
            profile["min_length"] = min(lengths)
            profile["max_length"] = max(lengths)
    return profile


def build_dictionary(path: Path) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh)
        rows = list(reader)
    if not rows:
        return {"source": str(path), "columns": [], "rows": 0}
    header = [h.strip() for h in rows[0]]
    data = rows[1:]
    columns = []
    for idx, name in enumerate(header):
        values = [r[idx] if idx < len(r) else "" for r in data]
        columns.append(column_profile(name, values))
    return {"source": str(path), "rows": len(data), "columns": columns}


def render(dictionary: dict) -> str:
    lines = [f"Словарь данных: {dictionary['source']}", f"Строк: {dictionary['rows']}", ""]
    for col in dictionary["columns"]:
        lines.append(f"## {col['name']}")
        lines.append(f"- тип: {col['type']}")
        lines.append(f"- заполнено: {col['filled']} из {col['rows']} "
                     f"(пустых {col['empty']}, {col['empty_pct']}%)")
        lines.append(f"- уникальных значений: {col['unique']}")
        if "min" in col:
            lines.append(f"- диапазон: {col['min']} … {col['max']}, среднее {col['avg']}")
        if "min_length" in col:
            lines.append(f"- длина строк: {col['min_length']}…{col['max_length']} символов")
        if col.get("top_values"):
            vals = ", ".join(f"{v['value']} ({v['count']})" for v in col["top_values"])
            lines.append(f"- частые значения: {vals}")
        lines.append("")
    return "\n".join(lines)


DEMO_CSV = """name,price,qty,date,active
Квартира,8900000 ₽,1,2026-01-15,да
Студия,4900000 ₽,2,2026-02-03,нет
Дом,12000000 ₽,1,2026-03-20,да
Лофт,7500000 ₽,3,2026-04-11,нет
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/data_dictionary_self_test.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    d = build_dictionary(tmp)
    check("строки посчитаны", d["rows"] == 4)
    check("колонок пять", len(d["columns"]) == 5)
    by_name = {c["name"]: c for c in d["columns"]}
    check("тип int", by_name["qty"]["type"] == "int")
    check("тип money", by_name["price"]["type"] == "money")
    check("тип date", by_name["date"]["type"] == "date")
    check("тип bool", by_name["active"]["type"] == "bool")
    check("тип text", by_name["name"]["type"] == "text")
    check("диапазон цен", by_name["price"]["min"] == 4900000)
    check("уникальность имён", by_name["name"]["unique"] == 4)
    check("частые значения есть", bool(by_name["active"].get("top_values")))

    check("int детект", infer_type(["1", "2", "30"]) == "int")
    check("float детект", infer_type(["1.5", "2,5"]) == "float")
    check("empty детект", infer_type(["", "-"]) == "empty")
    check("text детект", infer_type(["a", "b1"]) == "text")

    tmp2 = Path("/tmp/data_dictionary_gaps.csv")
    tmp2.write_text("a,b\n1,\n2,3\n3,\n", encoding="utf-8")
    d2 = build_dictionary(tmp2)
    cols2 = {c["name"]: c for c in d2["columns"]}
    check("пустые посчитаны", cols2["b"]["empty"] == 2)
    check("процент пустых", abs(cols2["b"]["empty_pct"] - 66.7) < 0.2)
    tmp2.unlink()

    check("рендер не пустой", "Словарь данных" in render(d))
    check("json сериализуется", json.dumps(d, ensure_ascii=False) is not None)
    check("число парсится", to_number("8 900 000") == 8900000)
    check("число с запятой", to_number("12,5") == 12.5)
    tmp.unlink()

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="data-dictionary — словарь данных по CSV")
    ap.add_argument("--input", "-i", help="CSV-файл")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--out", help="записать результат в файл")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/data_dictionary_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        dictionary = build_dictionary(tmp)
        print(render(dictionary))
        tmp.unlink()
        return 0

    if not args.input:
        ap.error("нужен --input (см. --help)")
    path = Path(args.input)
    if not path.exists():
        print(f"Файл не найден: {path}", file=sys.stderr)
        return 1
    dictionary = build_dictionary(path)
    text = json.dumps(dictionary, ensure_ascii=False, indent=2) if args.json else render(dictionary)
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
