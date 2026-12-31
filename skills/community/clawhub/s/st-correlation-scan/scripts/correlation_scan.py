#!/usr/bin/env python3
"""correlation-scan — поиск связанных пар числовых колонок в CSV.

Использование:
    python3 correlation_scan.py --file data.csv --threshold 0.7
    python3 correlation_scan.py --file data.csv --columns price area --json
    python3 correlation_scan.py --file data.csv --min-rows 20
    python3 correlation_scan.py --demo

Что делает:
  1) Читает CSV (разделитель определяется автоматически: , ; tab).
  2) Определяет числовые колонки: не менее 80 % значений — числа.
  3) Считает коэффициент корреляции Пирсона по всем парам числовых колонок.
  4) Ранжирует пары по модулю корреляции, помечает пары с малым числом строк.
  5) Печатает таблицу и при --json — JSON.
  Код выхода: 0 — успех, 2 — найдены пары выше порога (аудит), 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path


def sniff_delimiter(sample: str) -> str:
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except Exception:
        counts = {d: sample.count(d) for d in ",;\t|"}
        best = max(counts, key=lambda k: counts[k])
        return best if counts[best] > 0 else ","


def to_float(raw: str) -> float | None:
    s = raw.strip().replace("\u00a0", "").replace(" ", "")
    s = s.replace(",", ".")
    s = s.replace("%", "")
    if s.count(".") > 1:
        head, _, tail = s.rpartition(".")
        s = head.replace(".", "") + "." + tail
    if s.startswith("+"):
        s = s[1:]
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def read_table(path: str) -> tuple[list[str], list[list[str]]]:
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    text = p.read_text(encoding="utf-8", errors="ignore")
    if not text.strip():
        raise ValueError("Файл пуст")
    delim = sniff_delimiter(text[:4000])
    rows = list(csv.reader(text.splitlines(), delimiter=delim))
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        raise ValueError("В файле нет данных")
    header = [h.strip() or f"col{i+1}" for i, h in enumerate(rows[0])]
    body = rows[1:]
    return header, body


def numeric_columns(header: list[str], body: list[list[str]], ratio: float = 0.8) -> dict[str, list[float]]:
    out: dict[str, list[float]] = {}
    for i, name in enumerate(header):
        values: list[float] = []
        filled = 0
        for row in body:
            raw = row[i] if i < len(row) else ""
            if not raw.strip():
                continue
            filled += 1
            v = to_float(raw)
            if v is not None:
                values.append(v)
        if filled and len(values) / filled >= ratio and len(values) >= 2:
            out[name] = values
    return out


def pearson(xs: list[float], ys: list[float]) -> float | None:
    n = min(len(xs), len(ys))
    if n < 2:
        return None
    xs, ys = xs[:n], ys[:n]
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def analyze(header: list[str], body: list[list[str]], min_rows: int = 10,
            threshold: float = 0.7, only: list[str] | None = None) -> dict:
    cols = numeric_columns(header, body)
    if only:
        cols = {k: v for k, v in cols.items() if k in only}
    names = list(cols)
    pairs: list[dict] = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            r = pearson(cols[a], cols[b])
            if r is None:
                continue
            n = min(len(cols[a]), len(cols[b]))
            pairs.append({
                "a": a, "b": b,
                "r": round(r, 4),
                "abs_r": round(abs(r), 4),
                "n": n,
                "reliable": n >= min_rows,
                "direction": "прямая" if r > 0 else ("обратная" if r < 0 else "нулевая"),
            })
    pairs.sort(key=lambda p: -p["abs_r"])
    strong = [p for p in pairs if p["abs_r"] >= threshold and p["reliable"]]
    return {
        "numeric_columns": names,
        "skipped_columns": [h for h in header if h not in cols],
        "rows": len(body),
        "pairs": pairs,
        "strong": strong,
        "threshold": threshold,
        "ok": not strong,
    }


def render(res: dict) -> str:
    out = ["# Корреляции в таблице", ""]
    out.append(f"Строк: {res['rows']}. Числовых колонок: {len(res['numeric_columns'])} "
               f"({', '.join(res['numeric_columns']) or '—'}).")
    if res["skipped_columns"]:
        out.append(f"Не числовые: {', '.join(res['skipped_columns'])}.")
    out.append("")
    if not res["pairs"]:
        out.append("Сравнивать нечего: числовых колонок меньше двух.")
        out.append("")
        return "\n".join(out)
    out.append("| Пара | r | |r| | Направление | Строк | Надёжность |")
    out.append("|---|---|---|---|---|---|")
    for p in res["pairs"]:
        out.append(f"| {p['a']} ↔ {p['b']} | {p['r']} | {p['abs_r']} | {p['direction']} | "
                   f"{p['n']} | {'да' if p['reliable'] else 'мало данных'} |")
    out.append("")
    if res["strong"]:
        out.append(f"**Сильных связей выше порога {res['threshold']}: "
                   f"{len(res['strong'])}.**")
        for p in res["strong"]:
            out.append(f"- {p['a']} ↔ {p['b']}: r = {p['r']} ({p['direction']})")
    else:
        out.append(f"Связей выше порога {res['threshold']} не найдено.")
    out.append("")
    return "\n".join(out)


DEMO_CSV = """name,price,area,floor,rooms
A,8900000,46.9,7,2
B,7200000,38.2,4,1
C,12500000,72.4,12,3
D,6400000,34.1,2,1
E,9900000,51.0,9,2
F,5800000,31.6,3,1
G,14300000,84.2,17,3
H,8100000,44.3,6,2
"""


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    header, body = read_table(DEMO_CSV) if False else (None, None)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "demo.csv"
        p.write_text(DEMO_CSV, encoding="utf-8")
        header, body = read_table(str(p))
        check("заголовок прочитан", header[0] == "name" and len(header) == 5)
        check("строки прочитаны", len(body) == 8)
        res = analyze(header, body, min_rows=5, threshold=0.7)
        check("числовые колонки найдены", "price" in res["numeric_columns"]
              and "area" in res["numeric_columns"])
        check("текстовая колонка пропущена", "name" in res["skipped_columns"])
        check("пары посчитаны", len(res["pairs"]) > 0)
        top = res["pairs"][0]
        check("пары отсортированы", res["pairs"][0]["abs_r"] >= res["pairs"][-1]["abs_r"])
        check("цена и площадь связаны",
              any(p["a"] == "price" and p["b"] == "area" for p in res["pairs"]))
        price_area = next(p for p in res["pairs"]
                          if {p["a"], p["b"]} == {"price", "area"})
        check("коэффициент близок к 1", price_area["r"] > 0.9)
        check("рендер работает", "Корреляции" in render(res))

    check("корреляция 1 для одинаковых рядов",
          abs(pearson([1.0, 2, 3], [1.0, 2, 3]) - 1.0) < 1e-9)
    check("корреляция -1 для обратных рядов",
          abs(pearson([1.0, 2, 3], [3.0, 2, 1]) + 1.0) < 1e-9)
    check("нулевая дисперсия даёт None", pearson([1.0, 1, 1], [1.0, 2, 3]) is None)
    check("парсер числа с запятой", to_float("46,9") == 46.9)
    check("парсер числа с процентом", to_float("15%") == 15.0)
    check("парсер мусора", to_float("abc") is None)
    check("разделитель таб", sniff_delimiter("a\tb\tc\n1\t2\t3") == "\t")
    check("разделитель точка с запятой", sniff_delimiter("a;b\n1;2") == ";")
    check("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="correlation-scan — корреляции числовых колонок CSV")
    ap.add_argument("--file", help="CSV-файл с данными")
    ap.add_argument("--columns", nargs="*", help="ограничить список колонок")
    ap.add_argument("--threshold", type=float, default=0.7, help="порог сильной связи")
    ap.add_argument("--min-rows", type=int, default=10, help="минимальное число строк для надёжности")
    ap.add_argument("--out", help="файл для отчёта")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        with_dir = None
        header, body = ["name", "price", "area", "floor", "rooms"], [
            ["A", "8900000", "46.9", "7", "2"],
            ["B", "7200000", "38.2", "4", "1"],
            ["C", "12500000", "72.4", "12", "3"],
            ["D", "6400000", "34.1", "2", "1"],
            ["E", "9900000", "51.0", "9", "2"],
            ["F", "5800000", "31.6", "3", "1"],
            ["G", "14300000", "84.2", "17", "3"],
            ["H", "8100000", "44.3", "6", "2"],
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

    res = analyze(header, body, args.min_rows, args.threshold, args.columns)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(render(res), encoding="utf-8")
        print(f"Отчёт записан: {op}")

    if args.demo:
        return 0
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
