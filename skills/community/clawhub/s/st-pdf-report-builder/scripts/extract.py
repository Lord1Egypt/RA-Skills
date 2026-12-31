#!/usr/bin/env python3
"""Извлекает текст, таблицы и краткую выжимку из PDF/DOCX/XLSX.

Использование:
    python3 extract.py FILE [--format md|csv|json] [--out DIR] [--demo]

Только локальные библиотеки: pymupdf (PDF), python-docx (DOCX), openpyxl (XLSX).
Ключи и интернет не нужны. Режим --demo работает на встроенном примере.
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
import json
import os
import sys
from pathlib import Path

try:
    import fitz  # pymupdf
except Exception:  # noqa: BLE001
    fitz = None

try:
    import docx  # python-docx
except Exception:  # noqa: BLE001
    docx = None

try:
    import openpyxl
except Exception:  # noqa: BLE001
    openpyxl = None

DEMO_TEXT = """Отчёт по продажам за 2026 год.
Выручка выросла на 18% к прошлому году и составила 42 300 000 руб.
Всего закрыто 316 сделок, средний чек — 133 860 руб.
Доля возвратов снизилась с 4,1% до 2,7%.
"""
DEMO_TABLE = [
    ["Месяц", "Сделки", "Выручка, руб"],
    ["Январь", "21", "2 640 000"],
    ["Февраль", "24", "3 120 000"],
    ["Март", "30", "4 050 000"],
]


def _md_table(rows):
    if not rows:
        return ""
    head, body = rows[0], rows[1:]
    out = ["| " + " | ".join(str(c) for c in head) + " |",
           "| " + " | ".join("---" for _ in head) + " |"]
    for r in body:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def _summary(text: str, tables) -> str:
    words = len(text.split())
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    head = lines[0] if lines else ""
    nums = []
    for tok in text.replace("\xa0", " ").split():
        cleaned = tok.strip(".,;:()%")
        if cleaned.isdigit() and len(cleaned) >= 3:
            nums.append(cleaned)
    parts = [f"Объём: {words} слов, строк: {len(lines)}.", f"Таблиц: {len(tables)}."]
    if head:
        parts.append(f"Первый заголовок: «{head[:120]}».")
    if nums:
        parts.append("Ключевые числа: " + ", ".join(nums[:8]) + ".")
    return " ".join(parts)


def extract_pdf(path: Path):
    if fitz is None:
        raise RuntimeError("Не установлен pymupdf (pip install pymupdf)")
    doc = fitz.open(path)
    chunks, tables = [], []
    for page in doc:
        chunks.append(page.get_text())
        try:
            for tb in page.find_tables().tables:
                tables.append(tb.extract())
        except Exception:  # noqa: BLE001
            pass
    doc.close()
    return "\n".join(chunks), tables


def extract_docx(path: Path):
    if docx is None:
        raise RuntimeError("Не установлен python-docx")
    d = docx.Document(path)
    chunks = [p.text for p in d.paragraphs]
    tables = []
    for t in d.tables:
        tables.append([[c.text.strip() for c in row.cells] for row in t.rows])
    return "\n".join(chunks), tables


def extract_xlsx(path: Path):
    if openpyxl is None:
        raise RuntimeError("Не установлен openpyxl")
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    chunks, tables = [], []
    for ws in wb.worksheets:
        rows = []
        for row in ws.iter_rows(values_only=True):
            if row is None:
                continue
            cells = ["" if c is None else str(c) for c in row]
            if any(c.strip() for c in cells):
                rows.append(cells)
                chunks.append(" | ".join(cells))
        if rows:
            tables.append(rows)
    wb.close()
    return "\n".join(chunks), tables


def load_demo():
    return DEMO_TEXT, [DEMO_TABLE]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Извлечение данных из PDF/DOCX/XLSX")
    ap.add_argument("file", nargs="?", help="путь к файлу")
    ap.add_argument("--format", default="md", choices=["md", "csv", "json"])
    ap.add_argument("--out", default="", help="каталог для выгрузки (по умолчанию — текущий)")
    ap.add_argument("--demo", action="store_true", help="оффлайн-пример без файла")
    args = ap.parse_args(argv)

    if args.demo or not args.file:
        text, tables = load_demo()
        src = "demo"
    else:
        p = Path(args.file).expanduser()
        if not p.exists():
            print("Файл не найден: %s" % p, file=sys.stderr)
            return 2
        ext = p.suffix.lower()
        if ext == ".pdf":
            text, tables = extract_pdf(p)
        elif ext == ".docx":
            text, tables = extract_docx(p)
        elif ext in (".xlsx", ".xlsm"):
            text, tables = extract_xlsx(p)
        else:
            print("Поддерживаются PDF, DOCX, XLSX (получено %s)" % ext, file=sys.stderr)
            return 2
        src = str(p)

    summary = _summary(text, tables)
    if args.out:
        outdir = Path(args.out).expanduser()
    else:
        import tempfile as _tf
        outdir = Path(_tf.mkdtemp(prefix="document-extractor-demo-"))
    outdir.mkdir(parents=True, exist_ok=True)
    stem = Path(src).stem if src != "demo" else "demo"

    if args.format == "md":
        body = ["# Выжимка: %s" % src, "", summary, "", "## Текст", "", text.strip()]
        for i, t in enumerate(tables, 1):
            body += ["", "## Таблица %d" % i, "", _md_table(t)]
        (outdir / ("%s.md" % stem)).write_text("\n".join(body), encoding="utf-8")
        print("Сохранено: %s/%s.md" % (outdir, stem))
    elif args.format == "csv":
        rows = tables[0] if tables else []
        with open(outdir / ("%s.csv" % stem), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            for r in rows:
                w.writerow(r)
        print("Сохранено: %s/%s.csv" % (outdir, stem))
    else:
        (outdir / ("%s.json" % stem)).write_text(json.dumps(
            {"source": src, "summary": summary, "text": text, "tables": tables},
            ensure_ascii=False, indent=2), encoding="utf-8")
        print("Сохранено: %s/%s.json" % (outdir, stem))

    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
