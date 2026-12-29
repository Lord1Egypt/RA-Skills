#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read a local class schedule (.xlsx/.xls/.xlsm/.csv) into structured JSON.

Self-contained schedule reader bundled with the ICS Calendar Builder skill.
No external skills, subagents, or host-specific table engines are required.

Usage:
    python read_schedule.py <schedule_file> [output.json]

If output.json is omitted, prints JSON to stdout. Output structure:
{
  "file": "...",
  "sheets": [
    {
      "name": "sheet name",
      "max_row": 12,
      "max_col": 9,
      "merged_ranges": ["B3:H3"],
      "rows": [["", "星期一", ...], ...]   # 1-based row/col preserved as list of lists
    }
  ]
}
"""
import csv
import json
import os
import sys


def _norm(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def read_excel(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True, read_only=False)
    sheets = []
    for ws in wb.worksheets:
        rows = []
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row,
                                min_col=1, max_col=ws.max_column):
            rows.append([_norm(c.value) for c in row])
        sheets.append({
            'name': ws.title,
            'max_row': ws.max_row,
            'max_col': ws.max_column,
            'merged_ranges': [str(r) for r in ws.merged_cells.ranges],
            'rows': rows,
        })
    return sheets


def read_xls(path):
    import xlrd
    wb = xlrd.open_workbook(path, formatting_info=False)
    sheets = []
    for ws in wb.sheets():
        rows = []
        for r in range(ws.nrows):
            rows.append([_norm(ws.cell_value(r, c)) for c in range(ws.ncols)])
        sheets.append({
            'name': ws.name,
            'max_row': ws.nrows,
            'max_col': ws.ncols,
            'merged_ranges': [f'{xlrd.colname(c1)}{r1+1}:{xlrd.colname(c2)}{r2+1}'
                              for (r1, r2, c1, c2) in ws.merged_cells],
            'rows': rows,
        })
    return sheets


def read_csv(path):
    text = None
    for enc in ('utf-8-sig', 'gb18030', 'utf-8'):
        try:
            with open(path, encoding=enc, newline='') as f:
                text = f.read()
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise UnicodeDecodeError('csv', b'', 0, 1, 'cannot decode csv file')
    rows = [row for row in csv.reader(text.splitlines())]
    width = max((len(r) for r in rows), default=0)
    return [{
        'name': os.path.splitext(os.path.basename(path))[0],
        'max_row': len(rows),
        'max_col': width,
        'merged_ranges': [],
        'rows': [r + [''] * (width - len(r)) for r in rows],
    }]


def main():
    if len(sys.argv) not in (2, 3):
        print('Usage: python read_schedule.py <schedule_file> [output.json]')
        sys.exit(1)
    path = sys.argv[1]
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.xlsx', '.xlsm', '.xltx', '.xltm'):
        sheets = read_excel(path)
    elif ext in ('.xls', '.xlt'):
        sheets = read_xls(path)
    elif ext in ('.csv', '.tsv'):
        sheets = read_csv(path)
    else:
        raise ValueError(f'Unsupported extension: {ext}')
    result = {'file': path, 'sheets': sheets}
    out = json.dumps(result, ensure_ascii=False, indent=2)
    if len(sys.argv) == 3:
        with open(sys.argv[2], 'w', encoding='utf-8') as f:
            f.write(out)
        print('WROTE', sys.argv[2], 'sheets:', len(sheets))
    else:
        print(out)


if __name__ == '__main__':
    main()
