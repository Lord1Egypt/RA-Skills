#!/usr/bin/env python3
"""Анализ таблиц (CSV / XLSX) — сводки, аномалии, дубли. Только стандартная библиотека.

Использование:
    python3 spreadsheet-insight-analyzer.py FILE [--out DIR] [--demo]
    python3 spreadsheet-insight-analyzer.py data.csv --out ./report

Что делает:
  * читает CSV (разделитель определяется автоматически) и XLSX (zip + xml, без openpyxl);
  * нормализует числа, даты (ISO) и строки;
  * считает сводку по каждой колонке: тип, заполненность, min/max/median/mean, топ значений;
  * находит дубли строк, выбросы (IQR) и подозрительные значения (нули, огромные разбросы);
  * пишет report.md, report.json и normalized.csv.

Сеть, API-ключи и внешние пакеты (pandas/numpy) не нужны.
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import csv
import io
import json
import re
import statistics
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path

NS_MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

DEMO_CSV = """объект;цена;площадь;этаж;статус
Объект А;8900000;58;12;в продаже
Объект А;8900000;58;12;в продаже
Объект Б;5400000;34;5;сдан
Объект В;3150000;999;44;в продаже
Объект Г;5200000;62;3;в продаже
Объект Д;6100000;45;0;сдан
"""

NUMBER_RE = re.compile(r"^-?\d+(?:[.,]\d+)?$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SPACE_RE = re.compile(r"\s+")


# ------------------------------------------------------------------- чтение

def sniff_delimiter(text: str) -> str:
    sample = "\n".join(text.splitlines()[:10])
    counts = {d: sample.count(d) for d in [",", ";", "\t", "|"]}
    best = max(counts, key=lambda k: counts[k])
    return best if counts[best] else ","


def read_csv(path: Path) -> list:
    text = path.read_text(encoding="utf-8-sig")
    delim = sniff_delimiter(text)
    return [row for row in csv.reader(io.StringIO(text), delimiter=delim)]


def _col_index(ref: str) -> int:
    letters = re.match(r"([A-Z]+)", ref.upper())
    if not letters:
        return 0
    n = 0
    for ch in letters.group(1):
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def read_xlsx(path: Path) -> list:
    """XLSX -> строки (list of str). Только zipfile + xml.etree."""
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("%ssi" % NS_MAIN):
                shared.append("".join(t.text or "" for t in si.iter("%st" % NS_MAIN)))
        sheet_name = "xl/worksheets/sheet1.xml"
        if sheet_name not in names:
            cands = [n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")]
            if not cands:
                raise ValueError("В книге нет листов")
            sheet_name = sorted(cands)[0]
        root = ET.fromstring(zf.read(sheet_name))
        rows = []
        for row in root.iter("%srow" % NS_MAIN):
            cells = {}
            for c in row.findall("%sc" % NS_MAIN):
                idx = _col_index(c.get("r", "A1"))
                t = c.get("t")
                if t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter("%st" % NS_MAIN))
                else:
                    v = c.find("%sv" % NS_MAIN)
                    val = v.text if v is not None else ""
                    if t == "s" and val is not None:
                        try:
                            val = shared[int(val)]
                        except (ValueError, IndexError):
                            val = ""
                cells[idx] = val or ""
            if not cells:
                rows.append([])
                continue
            width = max(cells) + 1
            rows.append([cells.get(i, "") for i in range(width)])
        return rows


def read_table(path: Path) -> list:
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        return read_xlsx(path)
    if path.suffix.lower() == ".csv":
        return read_csv(path)
    raise ValueError("Поддерживаются только .csv и .xlsx (получено %s)" % path.suffix)


# ------------------------------------------------------------- нормализация

def to_number(text: str):
    t = str(text).strip().replace(" ", "").replace(" ", "").replace("\xa0", "")
    if not t or t in ("-", "—", "n/a", "NA", "нет"):
        return None
    if not NUMBER_RE.match(t):
        return None
    try:
        return float(t.replace(",", "."))
    except ValueError:
        return None


def to_date(text: str):
    t = str(text).strip()
    if DATE_RE.match(t):
        try:
            return datetime.strptime(t, "%Y-%m-%d").date()
        except ValueError:
            return None
    return None


def clean(text: str) -> str:
    return SPACE_RE.sub(" ", str(text or "").strip())


# ------------------------------------------------------------------ анализ

def column_profile(name: str, values: list) -> dict:
    nums = [v for v in values if isinstance(v, float)]
    dates = [v for v in values if isinstance(v, date)]
    strs = [v for v in values if isinstance(v, str) and v]
    filled = sum(1 for v in values if v not in (None, ""))
    prof = {
        "колонка": name,
        "заполнено": filled,
        "пусто": len(values) - filled,
        "заполненность_процентов": round(100.0 * filled / len(values), 1) if values else 0.0,
        "тип": "число" if len(nums) >= max(2, len(values) * 0.6) else ("дата" if len(dates) >= max(2, len(values) * 0.6) else "текст"),
    }
    if nums:
        s = sorted(nums)
        prof.update({
            "min": min(s),
            "max": max(s),
            "mean": round(statistics.fmean(s), 2),
            "median": statistics.median(s),
            "сумма": round(sum(s), 2),
        })
        q1, q3 = _quartiles(s)
        iqr = q3 - q1
        prof["iqr"] = round(iqr, 2)
        prof["выбросы"] = sorted({v for v in nums if v < q1 - 1.5 * iqr or v > q3 + 1.5 * iqr})
    if dates:
        prof["min_дата"] = min(dates).isoformat()
        prof["max_дата"] = max(dates).isoformat()
    if strs and not nums:
        counter = {}
        for s in strs:
            counter[s] = counter.get(s, 0) + 1
        top = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
        prof["уникальных_значений"] = len(counter)
        prof["топ_значений"] = [{"значение": k, "частота": v} for k, v in top]
    return prof


def _quartiles(sorted_vals: list):
    n = len(sorted_vals)
    if n < 4:
        return sorted_vals[0], sorted_vals[-1]
    q1 = statistics.median(sorted_vals[: n // 2])
    q3 = statistics.median(sorted_vals[(n + 1) // 2:])
    return q1, q3


def find_duplicates(rows: list) -> list:
    seen = {}
    dups = []
    for i, row in enumerate(rows, 2):
        key = tuple(row)
        if key in seen:
            dups.append({"строка": i, "повтор_строки": seen[key]})
        else:
            seen[key] = i
    return dups


def anomalies(profiles: list, dup_rows: list, rows: list) -> list:
    out = []
    for p in profiles:
        if p["заполненность_процентов"] < 80:
            out.append({"уровень": "средний", "колонка": p["колонка"],
                        "проблема": "заполнено только %s %% строк" % p["заполненность_процентов"]})
        if p.get("выбросы"):
            out.append({"уровень": "высокий", "колонка": p["колонка"],
                        "проблема": "выбросы по IQR: %s" % p["выбросы"],
                        "значения": p["выбросы"]})
        if p.get("min") is not None and p.get("max") is not None and p["max"] > 0:
            if p["min"] == 0:
                out.append({"уровень": "средний", "колонка": p["колонка"],
                            "проблема": "есть нулевые значения — проверить источник"})
    if dup_rows:
        out.append({"уровень": "высокий", "колонка": "—",
                    "проблема": "дубликаты строк: %d" % len(dup_rows),
                    "строки": [d["строка"] for d in dup_rows]})
    return out


def analyze(table: list) -> dict:
    table = [r for r in table if any(str(c).strip() for c in r)]
    if not table:
        return {"строк": 0, "колонок": 0, "пусто": True}
    header = [clean(c) or ("колонка_%d" % (i + 1)) for i, c in enumerate(table[0])]
    body = table[1:]
    width = len(header)
    norm_rows = []
    for row in body:
        row = list(row) + [""] * (width - len(row))
        parsed = []
        for cell in row[:width]:
            cell = clean(cell)
            num = to_number(cell)
            dt = to_date(cell)
            parsed.append(num if num is not None else (dt if dt is not None else cell))
        norm_rows.append(parsed)
    profiles = [column_profile(header[i], [r[i] for r in norm_rows]) for i in range(width)]
    dup_rows = find_duplicates(norm_rows)
    return {
        "строк": len(norm_rows),
        "колонок": width,
        "заголовки": header,
        "колонки": profiles,
        "дубликаты": dup_rows,
        "аномалии": anomalies(profiles, dup_rows, norm_rows),
        "_norm": norm_rows,
    }


def to_markdown(rep: dict, source: str) -> str:
    if rep.get("пусто"):
        return "# Анализ таблицы\n\nИсточник `%s`: таблица пустая.\n" % source
    lines = ["# Анализ таблицы", "", "Источник: `%s` — строк: %d, колонок: %d" % (source, rep["строк"], rep["колонок"]), ""]
    lines += ["## Сводка по колонкам", "", "| Колонка | Тип | Заполнено | Min | Max | Медиана | Среднее |",
              "|---|---|---|---|---|---|---|"]
    for p in rep["колонки"]:
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            p["колонка"], p["тип"], p["заполнено"],
            _fmt(p.get("min")), _fmt(p.get("max")), _fmt(p.get("median")), _fmt(p.get("mean"))))
    lines += ["", "## Топ значений (текстовые колонки)", ""]
    any_top = False
    for p in rep["колонки"]:
        if p.get("топ_значений"):
            any_top = True
            lines.append("* **%s** (%s уникальных): %s" % (
                p["колонка"], p["уникальных_значений"],
                ", ".join("%s ×%d" % (t["значение"], t["частота"]) for t in p["топ_значений"])))
    if not any_top:
        lines.append("Текстовых колонок с повторами нет.")
    lines += ["", "## Дубли и аномалии", ""]
    if rep["аномалии"]:
        for a in rep["аномалии"]:
            lines.append("* **[%s]** %s — %s" % (a["уровень"], a["колонка"], a["проблема"]))
    else:
        lines.append("Аномалий не найдено.")
    return "\n".join(lines) + "\n"


def _fmt(v):
    if v is None:
        return "—"
    if isinstance(v, float):
        return ("%.2f" % v).rstrip("0").rstrip(".")
    return str(v)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Анализ CSV/XLSX: сводки, дубли, аномалии")
    ap.add_argument("file", nargs="?", help="путь к .csv или .xlsx")
    ap.add_argument("--out", default="", help="каталог для отчётов")
    ap.add_argument("--demo", action="store_true", help="оффлайн-пример")
    args = ap.parse_args(argv)

    if args.demo or not args.file:
        table = [r.split(";") for r in DEMO_CSV.strip().splitlines()]
        source = "--demo"
    else:
        p = Path(args.file).expanduser()
        if not p.exists():
            print("Файл не найден: %s" % p)
            return 2
        table = read_table(p)
        source = str(p)

    rep = analyze(table)
    md = to_markdown(rep, source)

    outdir = Path(args.out).expanduser() if args.out else Path.cwd()
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "report.md").write_text(md, encoding="utf-8")
    payload = {k: v for k, v in rep.items() if k != "_norm"}
    (outdir / "report.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if not rep.get("путо"):
        with open(outdir / "normalized.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(rep["заголовки"])
            for row in rep["_norm"]:
                w.writerow([r.isoformat() if isinstance(r, date) else r for r in row])

    print(md)
    print("Отчёты: %s (report.md, report.json, normalized.csv)" % outdir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
