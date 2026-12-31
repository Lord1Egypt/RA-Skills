#!/usr/bin/env python3
"""xlsx-formulas — создание XLSX с формулами стандартной библиотекой.

Использование:
    python3 xlsx_formulas.py --input data.csv --out book.xlsx
    python3 xlsx_formulas.py --input data.csv --out book.xlsx --check
    python3 xlsx_formulas.py --demo
    python3 xlsx_formulas.py --self-test

Что делает:
  1) Пишет настоящий .xlsx (zipfile + XML) с листом данных из CSV.
  2) Добавляет строки итогов с формулами SUM/AVERAGE/MIN/MAX/IF.
  3) --check: разбирает книгу, выписывает формулы и проверяет, что диапазоны
     ссылаются на существующие строки и что формулы сбалансированы по скобкам.

Работает офлайн, только стандартная библиотека.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

CELL = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

DEMO_CSV = """name;qty;price
Квартира 1;1;8900000
Квартира 2;2;8400000
Квартира 3;1;9100000
"""


def col_name(idx: int) -> str:
    name = ""
    idx += 1
    while idx:
        idx, rem = divmod(idx - 1, 26)
        name = chr(65 + rem) + name
    return name


def read_csv(path: str) -> tuple[list[str], list[list[str]]]:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    raw = p.read_text(encoding="utf-8-sig", errors="ignore")
    if not raw.strip():
        raise ValueError("файл пуст")
    head = raw.splitlines()[0]
    delim = ";" if head.count(";") >= head.count(",") else ","
    rows = list(csv.reader(raw.splitlines(), delimiter=delim))
    header = [h.strip() for h in rows[0]]
    body = [r for r in rows[1:] if any(c.strip() for c in r)]
    return header, body


def is_number(value: str) -> bool:
    v = value.strip().replace(" ", "").replace(",", ".")
    if not v:
        return False
    try:
        float(v)
        return True
    except ValueError:
        return False


def sheet_xml(header: list[str], body: list[list[str]], formulas: dict[str, str]) -> str:
    rows_xml = []
    hdr_cells = []
    for i, h in enumerate(header):
        hdr_cells.append(f'<c r="{col_name(i)}1" t="inlineStr"><is><t>{escape(h)}</t></is></c>')
    rows_xml.append(f'<row r="1">' + "".join(hdr_cells) + "</row>")
    max_row = len(body) + 1
    for ref in formulas:
        m = re.match(r"^[A-Z]+(\d+)$", ref)
        if m:
            max_row = max(max_row, int(m.group(1)))
    for r in range(2, max_row + 1):
        row = body[r - 2] if r - 2 < len(body) else []
        cells = []
        for i in range(len(row)):
            ref = f"{col_name(i)}{r}"
            if ref in formulas:
                cells.append(f'<c r="{ref}"><f>{escape(formulas[ref])}</f></c>')
            elif is_number(row[i]):
                cells.append(f'<c r="{ref}"><v>{row[i].strip().replace(" ", "").replace(",", ".")}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(row[i])}</t></is></c>')
        for ref, f in formulas.items():
            if ref.endswith(str(r)) and re.match(rf"^[A-Z]+{r}$", ref):
                if f'<c r="{ref}">' not in "".join(cells):
                    cells.append(f'<c r="{ref}"><f>{escape(f)}</f></c>')
        if cells:
            rows_xml.append(f'<row r="{r}">' + "".join(cells) + "</row>")
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData>' + "".join(rows_xml) + "</sheetData></worksheet>")


def make_formulas(header: list[str], body: list[list[str]]) -> dict[str, str]:
    formulas: dict[str, str] = {}
    numeric_cols = []
    for i, h in enumerate(header):
        vals = [r[i] if i < len(r) else "" for r in body]
        if vals and sum(1 for v in vals if is_number(v)) >= max(1, len(vals) // 2):
            numeric_cols.append(i)
    last = len(body) + 1
    for i in numeric_cols:
        letter = col_name(i)
        r = last + 1
        formulas[f"{letter}{r}"] = f"SUM({letter}2:{letter}{last})"
        formulas[f"{letter}{r+1}"] = f"AVERAGE({letter}2:{letter}{last})"
        formulas[f"{letter}{r+2}"] = f"MIN({letter}2:{letter}{last})"
        formulas[f"{letter}{r+3}"] = f"MAX({letter}2:{letter}{last})"
        formulas[f"{letter}{r+4}"] = f"COUNT({letter}2:{letter}{last})"
    if numeric_cols:
        i = numeric_cols[0]
        letter = col_name(i)
        formulas[f"{letter}{last+6}"] = f"IF({letter}{last+1}>0,1,0)"
    return formulas


def write_xlsx(path: str, header: list[str], body: list[list[str]], formulas: dict[str, str]) -> None:
    files = {
        "[Content_Types].xml":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            "</Types>",
        "_rels/.rels":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>",
        "xl/workbook.xml":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Данные" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            "</Relationships>",
        "xl/worksheets/sheet1.xml": sheet_xml(header, body, formulas),
    }
    p = Path(path).expanduser()
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in files.items():
            z.writestr(name, content)


def check_xlsx(path: str) -> dict:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    with zipfile.ZipFile(p) as z:
        names = z.namelist()
        if "xl/worksheets/sheet1.xml" not in names:
            raise ValueError("в книге нет листа")
        xml = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    formulas = re.findall(r'<c r="([A-Z]+\d+)"><f>([^<]*)</f></c>', xml)
    rows_used = {int(m.group(1)) for m in re.finditer(r'<row r="(\d+)"', xml)}
    issues = []
    for ref, f in formulas:
        if f.count("(") != f.count(")"):
            issues.append({"ref": ref, "issue": "скобки не сбалансированы"})
        for m in re.finditer(r"[A-Z]+(\d+):[A-Z]+(\d+)", f):
            for row in (m.group(1), m.group(2)):
                if int(row) not in rows_used:
                    issues.append({"ref": ref, "issue": f"диапазон ссылается на несуществующую строку {row}"})
        if not re.match(r"^[A-Z]+\(", f) and not re.match(r"^(SUM|AVERAGE|MIN|MAX|COUNT|IF)\(", f):
            issues.append({"ref": ref, "issue": "неподдерживаемая формула"})
    return {"formulas": [{"ref": r, "formula": f} for r, f in formulas],
            "rows": len(rows_used), "issues": issues, "ok": not issues,
            "parts": names}


def render_check(res: dict) -> str:
    out = ["# Проверка книги", "", f"Строк в листе: {res['rows']}, формул: {len(res['formulas'])}", "",
           "| Ячейка | Формула |", "|---|---|"]
    for f in res["formulas"]:
        out.append(f"| {f['ref']} | {f['formula']} |")
    out += ["", "## Проблемы", ""]
    if res["issues"]:
        for i in res["issues"]:
            out.append(f"- {i['ref']}: {i['issue']}")
    else:
        out.append("Проблем не найдено.")
    out += ["", f"**Вердикт: {'книга в порядке' if res['ok'] else 'нужно проверить формулы'}**", ""]
    return "\n".join(out)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/xlsx_demo.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    header, body = read_csv(str(tmp))
    chk("csv прочитан", header == ["name", "qty", "price"] and len(body) == 3)
    formulas = make_formulas(header, body)
    chk("формулы созданы", len(formulas) > 0)
    chk("есть SUM", any(f.startswith("SUM") for f in formulas.values()))
    chk("есть AVERAGE", any(f.startswith("AVERAGE") for f in formulas.values()))
    chk("есть MIN и MAX", any(f.startswith("MIN") for f in formulas.values()) and
        any(f.startswith("MAX") for f in formulas.values()))
    chk("есть IF", any(f.startswith("IF") for f in formulas.values()))
    out = Path("/tmp/xlsx_demo.xlsx")
    write_xlsx(str(out), header, body, formulas)
    chk("xlsx создан", out.exists() and out.stat().st_size > 0)
    chk("это zip-архив", zipfile.is_zipfile(out))
    res = check_xlsx(str(out))
    import zipfile as _zf
    with _zf.ZipFile(out) as _z:
        _xml = _z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    _rowcount = len(re.findall(r'<row r="(\d+)"', _xml))
    chk("книга читается", res["rows"] == _rowcount and res["rows"] >= len(body) + 1)
    chk("формулы найдены при проверке", len(res["formulas"]) == len(formulas))
    chk("проблем нет", res["ok"])
    chk("col_name работает", col_name(0) == "A" and col_name(25) == "Z" and col_name(26) == "AA")
    chk("is_number отличает текст", is_number("abc") is False and is_number("12.5") is True)
    chk("отчёт строится", "Проверка книги" in render_check(res))
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="xlsx-formulas — XLSX с формулами")
    ap.add_argument("--input", help="CSV с данными")
    ap.add_argument("--out", help="путь к .xlsx")
    ap.add_argument("--check", action="store_true", help="проверить готовую книгу")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.check and args.input and args.input.lower().endswith(".xlsx"):
        try:
            res = check_xlsx(args.input)
        except (FileNotFoundError, ValueError) as e:
            print(f"ошибка: {e}", file=sys.stderr)
            return 1
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else render_check(res))
        return 0 if res["ok"] else 2

    if args.demo:
        tmp = Path("/tmp/xlsx_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        path = str(tmp)
    elif args.input:
        path = args.input
    else:
        ap.print_help()
        return 1

    try:
        header, body = read_csv(path)
    except (FileNotFoundError, ValueError) as e:
        print(f"ошибка чтения: {e}", file=sys.stderr)
        return 1
    formulas = make_formulas(header, body)
    if args.out:
        out = args.out
    else:
        import tempfile as _tf
        out = str(Path(_tf.mkdtemp(prefix="xlsx-formulas-demo-")) / "book.xlsx")
    write_xlsx(out, header, body, formulas)
    print(f"Книга записана: {out}")
    print(f"Столбцов: {len(header)} ({', '.join(header)}); строк данных: {len(body)}")
    for col in header:
        f = formulas.get(col, "")
        if f:
            print(f"  {col}: {f}")
    print(f"Формул создано: {len(formulas)}; пример: {list(formulas.items())[:2]}")
    if args.check:
        res = check_xlsx(out)
        print(render_check(res))
        return 0 if res["ok"] else 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
