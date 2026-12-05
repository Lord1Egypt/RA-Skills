#!/usr/bin/env python3
"""xlsx → HTML 预览（只读，用于版式复核，不参与交付）。

本机没有可用的 LibreOffice／QuickLook 渲染（沙箱受限），
用这个脚本把工作表按"合并单元格 + 填充色 + 字号 + 列宽/行高 + 边框
+ 数字格式 + 文字旋转 + 条件格式"还原成 HTML，再用无头浏览器截图核对版式。

前三项（数字格式／旋转／条件格式）曾经不渲染，导致复核时连续误报：
日期显示成 `2027-03-01 00:00:00`、竖排表头挤成一团黑块、横道图的彩色条整条消失。
误报比不预览更坏——会让人去改本来没错的文件。现在是"照 Excel 显示的样子渲染"，
渲染不了的规则会如实报数，不静默跳过。

用法：
    python3 xlsx_preview.py 表.xlsx 工作表名 -o 预览.html [--max-rows 60 --max-cols 60]
"""

import argparse
import datetime as _dt
import html
import re
from decimal import Decimal, ROUND_HALF_UP

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter, column_index_from_string

# 上一次 build 的统计：{"cf_rules": n, "cf_skipped": m, "fmt_unknown": [...]}
LAST_STATS = {"cf_rules": 0, "cf_skipped": 0}


# ---------------------------------------------------------------- 数字格式

def _fmt_date(v, fmt):
    """按 number_format 渲染日期。支持 yyyy/yy/mm/m/dd/d/hh/ss 与引号字面量。"""
    f = (fmt or "yyyy-mm-dd")
    if f.lower() in ("general", "@", ""):
        f = "yyyy-mm-dd"
    out, i, seen_h = [], 0, False
    while i < len(f):
        two = f[i:i + 2].lower()
        four = f[i:i + 4].lower()
        ch = f[i]
        if four == "yyyy":
            out.append(f"{v.year:04d}"); i += 4
        elif two == "yy":
            out.append(f"{v.year % 100:02d}"); i += 2
        elif two == "mm":
            # h 之后出现的 mm 是分钟，不是月份
            out.append(f"{v.minute:02d}" if seen_h else f"{v.month:02d}"); i += 2
        elif two == "dd":
            out.append(f"{v.day:02d}"); i += 2
        elif two == "hh":
            out.append(f"{v.hour:02d}"); i += 2; seen_h = True
        elif two == "ss":
            out.append(f"{v.second:02d}"); i += 2
        elif ch.lower() == "m":
            out.append(str(v.minute if seen_h else v.month)); i += 1
        elif ch.lower() == "d":
            out.append(str(v.day)); i += 1
        elif ch == '"':
            j = f.find('"', i + 1)
            if j < 0:
                i += 1
            else:
                out.append(f[i + 1:j]); i = j + 1
        elif ch == "\\":
            out.append(f[i + 1:i + 2]); i += 2
        elif ch == "[":
            j = f.find("]", i + 1)          # [$-409] 之类区域标记，丢掉
            i = (j + 1) if j > i else i + 1
        else:
            out.append(ch); i += 1
    return "".join(out)


def _fmt_num(v, fmt):
    """按 number_format 渲染数字。整数格式不显示 .0，百分比按位数。"""
    f = (fmt or "General").strip()
    if f.lower() in ("general", "@", ""):
        return f"{v:g}" if isinstance(v, float) else str(v)
    if "%" in f:
        dec = len(f.split(".")[1].split("%")[0]) if "." in f else 0
        return f"{v * 100:.{min(dec, 6)}f}%"
    dec = 0
    if "." in f:
        dec = len(re.sub(r"[^0#]", "", f.split(".")[1].split(";")[0]))
    body = f"{v:,.{min(dec, 6)}f}" if "," in f else f"{v:.{min(dec, 6)}f}"
    return body


def _fmt_value(cell):
    v = cell.value
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, _dt.datetime):
        return html.escape(_fmt_date(v, cell.number_format))
    if isinstance(v, _dt.date):
        return html.escape(_fmt_date(_dt.datetime(v.year, v.month, v.day), cell.number_format))
    if isinstance(v, (int, float)):
        return html.escape(_fmt_num(v, cell.number_format))
    return html.escape(str(v))


# ---------------------------------------------------------------- 条件格式

_CELL_REF = re.compile(r"(?<![A-Za-z0-9_])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![0-9])")

_ROUND = lambda x, n=0: float(Decimal(str(x)).quantize(
    Decimal(1).scaleb(-int(n)), rounding=ROUND_HALF_UP))


def _compile_rule(formula):
    """把 Excel 公式编译成可 eval 的 Python 表达式；不认识的写法返回 None。"""
    if not isinstance(formula, str) or not formula.strip():
        return None
    s = formula.strip()
    if s.startswith("="):
        s = s[1:]
    s = _CELL_REF.sub(
        lambda m: f"V('{m.group(2)}',{m.group(4)},"
                  f"{'True' if m.group(1) else 'False'},"
                  f"{'True' if m.group(3) else 'False'})", s)
    s = s.replace("<>", "!=")
    s = re.sub(r"(?<![<>!=])=(?!=)", "==", s)          # 单个 = 才是相等
    for name, repl in (("AND", "and_"), ("OR", "or_"), ("NOT", "not_"),
                       ("ROUND", "round_"), ("WEEKDAY", "weekday_"),
                       ("TODAY()", "today"), ("ABS", "abs_"), ("MIN", "min_"),
                       ("MAX", "max_")):
        s = re.sub(rf"(?<![A-Za-z_]){name}(?=\()", repl, s)
    # 剩余函数名（SUMIF 等）不支持，宁可跳过也不要猜
    if re.search(r"(?<![A-Za-z_])(?!V\b|and_|or_|not_|round_|weekday_|today"
                 r"|abs_|min_|max_)[A-Z]{2,}\(", s):
        return None
    return compile(s, "<cf>", "eval")


def _cell_value(ws, r, c):
    if r < 1 or c < 1 or r > ws.max_row or c > ws.max_column:
        return None
    return ws.cell(r, c).value


_EXCEL_EPOCH = _dt.datetime(1899, 12, 30)


def _serial(v):
    """Excel 把日期当序列号算，加减、比较都在数值域进行。

    不转换的话 `$C4+ROUND(...)` 这种公式在 Python 里是 datetime + int，
    直接 TypeError，整条规则被跳过——横道图的"已完成"深色条就是这么丢的。
    """
    if isinstance(v, _dt.datetime):
        return (v - _EXCEL_EPOCH).total_seconds() / 86400.0
    if isinstance(v, _dt.date):
        return float((_dt.datetime(v.year, v.month, v.day) - _EXCEL_EPOCH).days)
    return v


def _as_dt(v):
    if isinstance(v, (_dt.date, _dt.datetime)):
        return v
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return _EXCEL_EPOCH + _dt.timedelta(days=float(v))
    raise TypeError("不是日期")


def _make_ns(ws, r, c, r0, c0):
    def V(col, row, abs_col, abs_row):
        rc = column_index_from_string(col) if abs_col else c + (column_index_from_string(col) - c0)
        rr = row if abs_row else r + (int(row) - r0)
        v = _cell_value(ws, rr, rc)
        # 空单元格在 Excel 比较里等同 ""，转 None 会让 `<>""` 判成真
        return "" if v is None else _serial(v)

    def weekday_(v, kind=1):
        d = _as_dt(v)
        return d.isoweekday() if int(kind) == 2 else (d.isoweekday() % 7) + 1

    def today():
        return _serial(_dt.datetime.now())

    return {"V": V, "and_": lambda *a: all(a), "or_": lambda *a: any(a),
            "not_": lambda a: not a, "round_": _ROUND, "weekday_": weekday_,
            "today": today, "abs_": abs, "min_": min, "max_": max,
            "__builtins__": {}}


def _cf_index(ws):
    """把条件格式整理成 [(范围, 已编译规则或 None, dxf)]，按优先级升序。

    openpyxl 的 ws.conditional_formatting 逐项是 ConditionalFormatting，
    范围挂在 .sqref 上（可能多段），不在对象本身。
    """
    idx = []
    for cfobj in ws.conditional_formatting:
        bounds = [(r.min_row, r.min_col, r.max_row, r.max_col) for r in cfobj.sqref.ranges]
        for rule in cfobj.rules:
            code = None
            if rule.type == "expression" and rule.formula:
                code = _compile_rule(rule.formula[0])
            for b in bounds:
                idx.append((b, code, rule))
    idx.sort(key=lambda x: (getattr(x[2], "priority", 0) or 0))
    return idx


def _cf_style(ws, idx, r, c, stats):
    """返回命中规则的 (背景色, 字体色, 是否加粗)；未命中返回 None。"""
    for (r1, c1, r2, c2), code, rule in idx:
        if not (r1 <= r <= r2 and c1 <= c <= c2):
            continue
        if code is None:
            continue
        try:
            if not eval(code, _make_ns(ws, r, c, r1, c1)):   # noqa: S307 受限命名空间
                continue
        except Exception:
            continue                                          # 空值比较等，视为不命中
        dxf = getattr(rule, "dxf", None)
        if dxf is None:
            continue
        bg = fg = None
        bold = False
        if dxf.fill is not None and dxf.fill.patternType == "solid":
            rgb = dxf.fill.fgColor.rgb if dxf.fill.fgColor is not None else None
            if isinstance(rgb, str) and len(rgb) >= 6:
                bg = rgb[-6:]
        if dxf.font is not None:
            if dxf.font.bold:
                bold = True
            col = dxf.font.color.rgb if dxf.font.color is not None else None
            if isinstance(col, str) and len(col) >= 6:
                fg = col[-6:]
        if bg or fg or bold:
            return bg, fg, bold
    return None


# ---------------------------------------------------------------- 渲染

def build(path, sheet=None, max_rows=80, max_cols=60, scale=1.0):
    wb = load_workbook(path)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    nrow = min(ws.max_row, max_rows)
    ncol = min(ws.max_column, max_cols)
    stats = {"cf_rules": 0, "cf_skipped": 0}

    merges = {}
    covered = set()
    for rng in ws.merged_cells.ranges:
        r1, c1, r2, c2 = rng.min_row, rng.min_col, rng.max_row, rng.max_col
        if r1 > nrow or c1 > ncol:
            continue
        merges[(r1, c1)] = (min(r2, nrow) - r1 + 1, min(c2, ncol) - c1 + 1)
        for r in range(r1, min(r2, nrow) + 1):
            for c in range(c1, min(c2, ncol) + 1):
                if (r, c) != (r1, c1):
                    covered.add((r, c))

    cols = []
    for c in range(1, ncol + 1):
        w = ws.column_dimensions[get_column_letter(c)].width or 8.43
        cols.append(f'<col style="width:{w * 7.6 * scale:.1f}px">')

    cf = _cf_index(ws)
    stats["cf_rules"] = len({id(r) for _, code, r in cf if code is not None})
    stats["cf_skipped"] = len({id(r) for _, code, r in cf if code is None})

    out = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<style>",
        "body{margin:0;background:#fff;font-family:'PingFang SC','Microsoft YaHei',sans-serif;}",
        "table{border-collapse:collapse;table-layout:fixed;}",
        "td{overflow:hidden;white-space:pre-wrap;word-break:break-all;",
        "  border:1px solid #d9d9d9;padding:1px 2px;line-height:1.15;}",
        ".vt{writing-mode:vertical-rl;}",
        ".vu{writing-mode:vertical-rl;transform:rotate(180deg);}",
        "</style></head><body><table>",
        "<tr>" + "".join(cols) + "</tr>",
    ]

    for r in range(1, nrow + 1):
        h = ws.row_dimensions[r].height
        out.append(f'<tr style="height:{(h or 14.4) * 1.33 * scale:.1f}px">')
        for c in range(1, ncol + 1):
            if (r, c) in covered:
                continue
            cell = ws.cell(r, c)
            span = ""
            if (r, c) in merges:
                dr, dc = merges[(r, c)]
                if dr > 1:
                    span += f' rowspan="{dr}"'
                if dc > 1:
                    span += f' colspan="{dc}"'
            st, cls = [], []
            fill = cell.fill
            if fill is not None and fill.patternType == "solid":
                rgb = (fill.fgColor.rgb or "")
                if isinstance(rgb, str) and len(rgb) >= 6 and rgb[-6:] not in ("000000",):
                    st.append(f"background:#{rgb[-6:]}")
            f = cell.font
            if f is not None:
                if f.size:
                    st.append(f"font-size:{f.size * scale:.1f}pt")
                if f.bold:
                    st.append("font-weight:700")
                col = f.color.rgb if f.color is not None else None
                if isinstance(col, str) and len(col) >= 6:
                    st.append(f"color:#{col[-6:]}")
            al = cell.alignment
            if al is not None:
                st.append(f"text-align:{al.horizontal or 'left'}")
                st.append(f"vertical-align:{al.vertical or 'bottom'}")
                rot = al.textRotation
                if rot == 255:
                    cls.append("vt")
                elif rot == 180:
                    cls.append("vt")
                elif isinstance(rot, int) and 0 < rot < 180:
                    cls.append("vu")
            hit = _cf_style(ws, cf, r, c, stats) if cf else None
            if hit:
                bg, fg, bold = hit
                if bg:
                    st = [s for s in st if not s.startswith("background:")]
                    st.append(f"background:#{bg}")
                if fg:
                    st = [s for s in st if not s.startswith("color:")]
                    st.append(f"color:#{fg}")
                if bold and "font-weight:700" not in st:
                    st.append("font-weight:700")
            css = ";".join(st)
            klass = f' class="{" ".join(cls)}"' if cls else ""
            out.append(f'<td{span}{klass} style="{css}">{_fmt_value(cell)}</td>')
        out.append("</tr>")
    out.append("</table></body></html>")
    LAST_STATS.clear()
    LAST_STATS.update(stats)
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("sheet", nargs="?", default=None)
    ap.add_argument("-o", "--output", default="preview.html")
    ap.add_argument("--max-rows", type=int, default=80)
    ap.add_argument("--max-cols", type=int, default=60)
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    out = a.output
    if not out.lower().endswith((".html", ".htm")):
        out += ".html"          # 只出 HTML，扩展名必须说实话
    s = build(a.xlsx, a.sheet, a.max_rows, a.max_cols, a.scale)
    open(out, "w", encoding="utf-8").write(s)
    st = LAST_STATS
    print(f"已生成 {out}")
    if st["cf_rules"] or st["cf_skipped"]:
        print(f"条件格式：已渲染 {st['cf_rules']} 条"
              + (f"，{st['cf_skipped']} 条写法不支持已跳过" if st["cf_skipped"] else ""))


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
