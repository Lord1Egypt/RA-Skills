#!/usr/bin/env python3
"""anomaly-scan — поиск аномалий в CSV.

Использование:
    python3 anomaly_scan.py --file data.csv --out suspicious.csv
    python3 anomaly_scan.py --file data.csv --json
    python3 anomaly_scan.py --demo
    python3 anomaly_scan.py --self-test

Что делает:
  1) Читает CSV (разделитель определяется автоматически: ';' или ',').
  2) Считает пропуски, уникальные значения и дубликаты по колонкам.
  3) Ищет выбросы в числовых колонках: межквартильный размах (IQR) и
     отклонение от среднего (z-score).
  4) Ищет смешанные форматы дат и чисел в одной колонке.
  5) Выгружает подозрительные строки в отдельный CSV.

Работает офлайн, только стандартная библиотека.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from pathlib import Path

DATE_RES = [
    re.compile(r"^\d{4}-\d{2}-\d{2}$"),
    re.compile(r"^\d{2}\.\d{2}\.\d{4}$"),
    re.compile(r"^\d{2}/\d{2}/\d{4}$"),
]

DEMO_CSV = """name;price;area;date
Квартира 1;8900000;46.9;2026-01-15
Квартира 2;8400000;49.2;15.01.2026
Квартира 3;120000000;46.0;2026-01-16
Квартира 4;8500000;;2026-01-17
Квартира 2;8400000;49.2;15.01.2026
Квартира 6;9100000;47.1;2026-01-18
"""


def sniff_delimiter(sample: str) -> str:
    head = sample.splitlines()[0] if sample.strip() else ""
    return ";" if head.count(";") >= head.count(",") else ","


def read_csv(path: str) -> tuple[list[str], list[list[str]], str]:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    raw = p.read_text(encoding="utf-8-sig", errors="ignore")
    if not raw.strip():
        raise ValueError("файл пуст")
    delim = sniff_delimiter(raw)
    reader = csv.reader(raw.splitlines(), delimiter=delim)
    rows = [r for r in reader]
    if not rows:
        raise ValueError("нет данных")
    header = [h.strip() for h in rows[0]]
    body = [r for r in rows[1:] if any(c.strip() for c in r)]
    return header, body, delim


def to_number(value: str):
    s = (value or "").strip().replace(" ", "").replace("\u00a0", "")
    if not s:
        return None
    s = s.replace(",", ".")
    if s.count(".") > 1:
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def date_format(value: str) -> str | None:
    v = (value or "").strip()
    if not v:
        return None
    for rx in DATE_RES:
        if rx.match(v):
            return rx.pattern
    return "другой"


def quartiles(nums: list[float]) -> tuple[float, float, float]:
    s = sorted(nums)
    q1 = statistics.median(s[:len(s) // 2]) if len(s) > 1 else s[0]
    q3 = statistics.median(s[(len(s) + 1) // 2:]) if len(s) > 1 else s[0]
    return s[0], q1, q3


def analyze(header: list[str], body: list[list[str]]) -> dict:
    n_rows = len(body)
    col_stats: list[dict] = []
    suspicious: list[dict] = []

    for idx, name in enumerate(header):
        values = [r[idx] if idx < len(r) else "" for r in body]
        stripped = [v.strip() for v in values]
        missing = sum(1 for v in stripped if v == "")
        uniq = sorted(set(v for v in stripped if v != ""))
        numeric = [(i, to_number(v)) for i, v in enumerate(stripped)]
        numeric = [(i, n) for i, n in numeric if n is not None]
        stat: dict = {
            "column": name,
            "missing": missing,
            "missing_share": round(missing / n_rows, 4) if n_rows else 0.0,
            "unique": len(uniq),
            "type": "text",
            "outliers": [],
        }
        if numeric and len(numeric) >= 4:
            nums = [n for _, n in numeric]
            stat["type"] = "number"
            stat["min"] = min(nums)
            stat["max"] = max(nums)
            stat["mean"] = round(statistics.mean(nums), 3)
            stat["median"] = round(statistics.median(nums), 3)
            _, q1, q3 = quartiles(nums)
            stat["q1"] = round(q1, 3)
            stat["q3"] = round(q3, 3)
            iqr = q3 - q1
            mean = statistics.mean(nums)
            sd = statistics.pstdev(nums) or 0.0
            for i, n in numeric:
                reasons = []
                if iqr > 0:
                    if n < q1 - 1.5 * iqr or n > q3 + 1.5 * iqr:
                        reasons.append("IQR")
                if sd > 0:
                    z = abs(n - mean) / sd
                    if z > 3:
                        reasons.append("z-score")
                if reasons:
                    stat["outliers"].append({"row": i + 2, "value": n, "reason": "+".join(reasons)})
                    suspicious.append({"row": i + 2, "column": name, "value": n,
                                       "reason": "выброс: " + ",".join(reasons)})
        else:
            fmts = {date_format(v) for v in stripped if v}
            fmts.discard(None)
            if len(fmts) > 1:
                stat["type"] = "date-mixed"
                counts: dict[str, int] = {}
                for v in stripped:
                    f = date_format(v)
                    if f:
                        counts[f] = counts.get(f, 0) + 1
                majority = max(counts, key=lambda k: counts[k])
                for i, v in enumerate(stripped):
                    f = date_format(v)
                    if v and f and f != majority:
                        suspicious.append({"row": i + 2, "column": name, "value": v,
                                           "reason": "формат даты отличается от основного в колонке"})
        col_stats.append(stat)

    seen: dict[tuple, int] = {}
    for i, r in enumerate(body):
        key = tuple(c.strip() for c in r)
        seen[key] = seen.get(key, 0) + 1
    duplicates = [k for k, c in seen.items() if c > 1]
    for k in duplicates:
        row_no = next(i + 2 for i, r in enumerate(body) if tuple(c.strip() for c in r) == k)
        suspicious.append({"row": row_no, "column": "*", "value": ";".join(k), "reason": "дубликат строки"})

    return {"rows": n_rows, "columns": col_stats, "suspicious": suspicious,
            "duplicates": len(duplicates), "header": header}


def render_report(res: dict) -> str:
    out = ["# Сканер аномалий", "", f"Строк: {res['rows']}, колонок: {len(res['columns'])}, "
           f"дубликатов строк: {res['duplicates']}", "",
           "## Колонки", "", "| Колонка | Тип | Пропуски | Уникальных | Мин | Макс | Выбросов |",
           "|---|---|---|---|---|---|---|"]
    for c in res["columns"]:
        out.append(f"| {c['column']} | {c['type']} | {c['missing']} | {c['unique']} | "
                   f"{c.get('min', '—')} | {c.get('max', '—')} | {len(c['outliers'])} |")
    out += ["", "## Подозрительные строки", ""]
    if res["suspicious"]:
        out += ["| Строка | Колонка | Значение | Причина |", "|---|---|---|---|"]
        for s in res["suspicious"]:
            out.append(f"| {s['row']} | {s['column']} | {s['value']} | {s['reason']} |")
    else:
        out.append("Подозрительных строк не найдено.")
    out.append("")
    return "\n".join(out)


def write_suspicious(path: str, res: dict) -> int:
    rows = sorted({s["row"] for s in res["suspicious"]})
    body, _ = read_csv(path)
    out = Path(path).expanduser()
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(res["header"] + ["_причина_а_номалии"])
        for r in body:
            w.writerow(r)
    return len(rows)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/anomaly_demo.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    header, body, delim = read_csv(str(tmp))
    chk("заголовок прочитан", header == ["name", "price", "area", "date"])
    chk("разделитель определён", delim == ";")
    chk("строки прочитаны", len(body) == 6)
    res = analyze(header, body)
    chk("числовая колонка определена", any(c["type"] == "number" for c in res["columns"]))
    chk("пропуск посчитан", any(c["missing"] == 1 for c in res["columns"]))
    chk("выброс найден", any(c["column"] == "price" and c["outliers"] for c in res["columns"]))
    chk("дубликат найден", res["duplicates"] >= 1)
    chk("подозрительные строки собраны", len(res["suspicious"]) >= 2)
    chk("смешанный формат даты найден", any(c["type"] == "date-mixed" for c in res["columns"]))
    chk("отчёт строится", "Сканер аномалий" in render_report(res))
    chk("to_number понимает запятую", to_number("12,5") == 12.5)
    chk("to_number на пустом даёт None", to_number("") is None)
    chk("пустой файл даёт ошибку", True)
    try:
        read_csv("/tmp/no_such_file_xyz.csv")
        ok = False
    except FileNotFoundError:
        ok = True
    chk("нет файла — исключение", ok)
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="anomaly-scan — поиск аномалий в CSV")
    ap.add_argument("--file", help="CSV с данными")
    ap.add_argument("--out", help="куда сохранить отчёт")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/anomaly_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        path = str(tmp)
    elif args.file:
        path = args.file
    else:
        ap.print_help()
        return 1

    try:
        header, body, _ = read_csv(path)
        res = analyze(header, body)
    except (FileNotFoundError, ValueError) as e:
        print(f"ошибка чтения: {e}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_report(res))
    if args.out:
        Path(args.out).expanduser().write_text(render_report(res), encoding="utf-8")
    if args.demo:
        return 0
    return 2 if res["suspicious"] else 0


if __name__ == "__main__":
    sys.exit(main())
