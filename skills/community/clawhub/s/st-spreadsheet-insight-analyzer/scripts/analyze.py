#!/usr/bin/env python3
"""Анализ таблиц CSV/XLSX через pandas: сводка, дубли, аномалии, топы, отчёт.

Использование:
    python3 analyze.py FILE [--top 5] [--out DIR] [--demo]

Требуется pandas (уже установлен). Ключи и интернет не нужны.
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import json
import sys
from pathlib import Path

try:
    import pandas as pd
except Exception:  # noqa: BLE001
    pd = None

DEMO_ROWS = [
    {"Объект": "ЖК Северный", "Площадь": 62.5, "Цена_за_м2": 210000, "Комнат": 2, "Статус": "сдан"},
    {"Объект": "ЖК Северный", "Площадь": 62.5, "Цена_за_м2": 210000, "Комнат": 2, "Статус": "сдан"},
    {"Объект": "ЖК Южный", "Площадь": 45.0, "Цена_за_м2": 195000, "Комнат": 1, "Статус": "сдан"},
    {"Объект": "ЖК Южный", "Площадь": 78.0, "Цена_за_м2": 205000, "Комнат": 3, "Статус": "в продаже"},
    {"Объект": "ЖК Запад", "Площадь": 51.2, "Цена_за_м2": 188000, "Комнат": 2, "Статус": "в продаже"},
    {"Объект": "ЖК Запад", "Площадь": 999.0, "Цена_за_м2": 188000, "Комнат": 2, "Статус": "в продаже"},
]


def load_demo():
    if pd is None:
        raise RuntimeError("Не установлен pandas")
    return pd.DataFrame(DEMO_ROWS)


def load_file(path: Path):
    if pd is None:
        raise RuntimeError("Не установлен pandas")
    ext = path.suffix.lower()
    if ext in (".xlsx", ".xlsm"):
        return pd.read_excel(path)
    return pd.read_csv(path)


def column_profile(df, col, top: int):
    s = df[col]
    profile = {"пустых": int(s.isna().sum()), "уникальных": int(s.nunique(dropna=True))}
    if pd.api.types.is_numeric_dtype(s):
        desc = s.describe()
        profile.update({
            "минимум": round(float(desc.get("min", 0)), 4),
            "максимум": round(float(desc.get("max", 0)), 4),
            "среднее": round(float(desc.get("mean", 0)), 4),
            "медиана": round(float(desc.get("50%", 0)), 4),
        })
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        if iqr and iqr > 0:
            lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            profile["аномалии_iqr"] = int(((s < lo) | (s > hi)).sum())
    else:
        counts = s.value_counts().head(top)
        profile["топ"] = {str(k): int(v) for k, v in counts.items()}
    return profile


def analyze(df, top: int):
    report = {
        "строк": int(len(df)),
        "столбцов": int(len(df.columns)),
        "колонки": list(map(str, df.columns)),
        "сводка": {str(c): column_profile(df, c, top) for c in df.columns},
        "дубликаты": {"строк": int(df.duplicated().sum())},
        "пустые_строки": int(df.isna().all(axis=1).sum()),
    }
    dup_mask = df.duplicated(keep=False)
    if dup_mask.any():
        cols = list(df.columns)
        report["дубликаты"]["примеры"] = [
            {str(k): (None if pd.isna(v) else v) for k, v in row.items()}
            for row in df[dup_mask].head(5).to_dict(orient="records")]
    numeric = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    if numeric:
        report["топы"] = {
            "максимум": {str(k): float(v) for k, v in df[numeric].max().items()},
            "минимум": {str(k): float(v) for k, v in df[numeric].min().items()},
        }
    return report


def to_markdown(report, df) -> str:
    lines = ["# Аналитика таблицы", "",
             "Строк: %d, столбцов: %d." % (report["строк"], report["столбцов"]),
             "", "## Сводка по колонкам", ""]
    for col, p in report["сводка"].items():
        bits = ["пустых: %d" % p["пустых"], "уникальных: %d" % p["уникальных"]]
        if "среднее" in p:
            bits.append("среднее: %s" % p["среднее"])
            bits.append("мин/макс: %s / %s" % (p["минимум"], p["максимум"]))
        if "аномалии_iqr" in p:
            bits.append("аномалий: %d" % p["аномалии_iqr"])
        lines.append("- **%s** — %s" % (col, "; ".join(bits)))
        if p.get("топ"):
            lines.append("  - топ: " + ", ".join("%s (%d)" % (k, v) for k, v in p["топ"].items()))
    lines += ["", "## Дубликаты", "",
              "Полных дублей строк: %d" % report["дубликаты"]["строк"]]
    for ex in report["дубликаты"].get("примеры", []):
        lines.append("- " + ", ".join("%s=%s" % (k, v) for k, v in ex.items()))
    if report.get("топы"):
        lines += ["", "## Экстремумы по числовым колонкам", ""]
        for k, v in report["топы"]["максимум"].items():
            lines.append("- %s: макс %s, мин %s" % (k, v, report["топы"]["минимум"][k]))
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Анализ таблиц CSV/XLSX")
    ap.add_argument("file", nargs="?", help="путь к CSV/XLSX")
    ap.add_argument("--top", type=int, default=5, help="сколько значений в топе (по умолчанию 5)")
    ap.add_argument("--out", default="", help="каталог для выгрузки отчёта")
    ap.add_argument("--demo", action="store_true", help="оффлайн-пример")
    args = ap.parse_args(argv)

    if args.demo or not args.file:
        df = load_demo()
        src = "demo"
    else:
        p = Path(args.file).expanduser()
        if not p.exists():
            print("Файл не найден: %s" % p, file=sys.stderr)
            return 2
        df = load_file(p)
        src = str(p)

    report = analyze(df, args.top)
    if args.out:
        outdir = Path(args.out).expanduser()
    else:
        import tempfile as _tf
        outdir = Path(_tf.mkdtemp(prefix="spreadsheet-insights-demo-"))
    outdir.mkdir(parents=True, exist_ok=True)
    stem = Path(src).stem if src != "demo" else "demo"
    (outdir / ("%s-report.md" % stem)).write_text(to_markdown(report, df), encoding="utf-8")
    (outdir / ("%s-report.json" % stem)).write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    df.to_csv(outdir / ("%s-normalized.csv" % stem), index=False)

    print(to_markdown(report, df))
    print("\nОтчёт: %s/%s-report.md" % (outdir, stem))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
