#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""填色式横道图 → 标准任务表

解决什么问题
-----------
工地上很多横道图不是"格子里写日期"，而是：

    第1行  某场地修复工程 施工进度横道图      ← 标题
    第2行  分区 | 项目 | 8.21-8.25 | 8.26-8.30 | …   ← 表头是"日期区间"，每列几天
    第3行  甲区 | 修整方沟 | ███ | ███ | …     ← 横道画在单元格底色里

时间信息全在填充色里，`import_plan.py` 按文字找日期列，读不到 → 报"找不到任务名称列"。
本脚本专门读这一种：**列＝日期区间，行＝任务，单元格底色/合并＝横道**。

与 ocr_gantt.py 的分工
---------------------
- 有 xlsx 原件 → 本脚本（读填充色，精确到格）
- 只有照片/扫描件 → ocr_gantt.py（扫格线 + OCR）

用法
----
  python3 fill_gantt.py 横道图.xlsx --year 2022 -o plan.json --preview
  python3 fill_gantt.py 横道图.xlsx --year 2022 --sheet Sheet1 --to-xlsx 任务表.xlsx
  python3 fill_gantt.py 横道图.xlsx --year 2022 --dump-fills     # 看每格判定依据
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys

try:
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter
except ImportError:  # pragma: no cover
    print("需要 openpyxl：python3 -m pip install openpyxl")
    sys.exit(3)

# 空/白色系，不算横道
BLANK_COLORS = {"00000000", "FFFFFFFF", "00FFFFFF", "000000", "FFFFFF"}
FILL_SYMBOLS = set("█■▉▊▋▌▍▎▏●○◆◇▲△★☆▪▫■□▬ー一")


def _num(s: str):
    m = re.match(r"^\s*(\d{1,2})\s*[.\-/月]\s*(\d{1,2})", s)
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2))
    if 1 <= a <= 12 and 1 <= b <= 31:
        return a, b
    return None


DATE_RE = re.compile(
    r"(?:(\d{4})\s*[.\-/年]\s*)?(\d{1,2})\s*[.\-/月]\s*(\d{1,2})\s*日?"
)


def parse_span(text, year):
    """把表头文字解析成 (start, end)。

    支持：'8.21-8.25'、'8.21~8.25'、'2026-08-21'、'8月21日-8月25日'、
          '8.21'（单日）、'第3周'（不认，返回 None）。
    区间的年份以起点为准；跨年（12.28-1.3）时终点年份 +1。
    """
    if text is None:
        return None
    s = str(text).strip()
    if not s:
        return None
    parts = DATE_RE.findall(s)
    if not parts:
        return None

    def mk(y, m, d):
        y = int(y) if y else year
        try:
            return dt.date(y, int(m), int(d))
        except ValueError:
            return None

    if len(parts) >= 2:
        y1, m1, d1 = parts[0]
        y2, m2, d2 = parts[1]
        a, b = mk(y1, m1, d1), mk(y2, m2, d2)
        if not a or not b:
            return None
        if b < a and not y2:
            try:
                b = b.replace(year=b.year + 1)
            except ValueError:
                return None
        if b < a:
            a, b = b, a
        return a, b
    y, m, d = parts[0]
    a = mk(y, m, d)
    return (a, a) if a else None


def is_blank_fill(cell):
    f = cell.fill
    if not f or not f.patternType:
        return True
    if str(f.patternType).lower() in ("none",):
        return True
    rgb = getattr(f.fgColor, "rgb", None)
    if rgb and str(rgb).upper() in BLANK_COLORS:
        return True
    if getattr(f.fgColor, "theme", None) in (0, 1) and not rgb:
        # theme 0/1 通常是白/黑背景，不作为横道
        return True
    return False


def cell_mark(cell):
    """返回该格的判定依据：'fill' / 'text' / None。"""
    if not is_blank_fill(cell):
        return "fill"
    v = cell.value
    if isinstance(v, str) and v.strip():
        t = v.strip()
        if t in FILL_SYMBOLS:
            return "text"
        if all(ch in FILL_SYMBOLS for ch in t):
            return "text"
    return None


def detect_layout(ws, year):
    """找表头行与日期列。返回 (header_row, [(col, start, end, raw)])。"""
    best = (None, [])
    for r in range(1, min(ws.max_row, 10) + 1):
        cols = []
        for c in range(1, ws.max_column + 1):
            sp = parse_span(ws.cell(r, c).value, year)
            if sp:
                cols.append((c, sp[0], sp[1], ws.cell(r, c).value))
        if len(cols) > len(best[1]):
            best = (r, cols)
    return best


def name_columns(ws, header_row, first_date_col):
    """任务名列：日期列左侧最右的非空文本列；再左一列作分部/分区（可空、向下延续）。"""
    cand = []
    for c in range(1, first_date_col):
        hit = 0
        for r in range(header_row + 1, min(ws.max_row, header_row + 30) + 1):
            v = ws.cell(r, c).value
            if v is not None and str(v).strip():
                hit += 1
        if hit:
            cand.append((c, hit))
    if not cand:
        return None, None
    cand.sort(key=lambda x: x[0])
    task_col = cand[-1][0]
    part_col = cand[-2][0] if len(cand) >= 2 else None
    return part_col, task_col


def background_colors(ws, header_row, date_cols):
    """统计日期区最常见的填充色，占比 > 60% 视为底色，判横道时排除。"""
    from collections import Counter
    cnt = Counter()
    total = 0
    for r in range(header_row + 1, ws.max_row + 1):
        for c, _, _, _ in date_cols:
            cell = ws.cell(r, c)
            total += 1
            if not is_blank_fill(cell):
                rgb = getattr(cell.fill.fgColor, "rgb", None)
                cnt[str(rgb)] += 1
            else:
                cnt[""] += 1
    if not total:
        return set()
    out = set()
    for k, v in cnt.items():
        if k and v / total > 0.6:
            out.add(k)
    return out


def parse_sheet(ws, year, sheet_name=None):
    header_row, date_cols = detect_layout(ws, year)
    res = {"sheet": sheet_name or ws.title, "header_row": header_row,
           "date_cols": len(date_cols), "tasks": [], "warnings": []}
    if header_row is None or len(date_cols) < 2:
        res["warnings"].append("没找到日期区间表头（≥2 列），不是填色式横道图")
        return res
    # 合并单元格覆盖：被合并区域覆盖的格也算横道，起点取左上角格
    covered = {}
    for m in ws.merged_cells.ranges:
        for r in range(m.min_row, m.max_row + 1):
            for c in range(m.min_col, m.max_col + 1):
                covered[(r, c)] = (m.min_row, m.min_col)
    bg = background_colors(ws, header_row, date_cols)
    part_col, task_col = name_columns(ws, header_row, date_cols[0][0])
    if task_col is None:
        res["warnings"].append("日期列左侧没有任务名列")
        return res
    col_map = {c: (s, e) for c, s, e, _ in date_cols}
    last_part = ""
    for r in range(header_row + 1, ws.max_row + 1):
        name = ws.cell(r, task_col).value
        name = str(name).strip() if name is not None else ""
        part = ""
        if part_col:
            pv = ws.cell(r, part_col).value
            part = str(pv).strip() if pv is not None else ""
            if not part:
                part = last_part
            else:
                last_part = part
        if not name:
            continue
        marks = []
        for c, _s, _e, _ in date_cols:
            anchor = covered.get((r, c), (r, c))
            cell = ws.cell(anchor[0], anchor[1])
            why = cell_mark(cell)
            if why == "fill":
                rgb = getattr(cell.fill.fgColor, "rgb", None)
                if str(rgb) in bg:
                    why = None
            if why:
                marks.append((c, why))
        if not marks:
            res["warnings"].append("第 %d 行「%s」整行没有横道，已跳过" % (r, name))
            continue
        cs = [m[0] for m in marks]
        start = col_map[min(cs)][0]
        end = col_map[max(cs)][1]
        res["tasks"].append({
            "name": name,
            "part": part,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "dur": (end - start).days + 1,
            "cols": [get_column_letter(min(cs)), get_column_letter(max(cs))],
            "row": r,
            "marks": len(marks),
            "src": "填色横道",
        })
    if res["tasks"]:
        gaps = 0
        for t in res["tasks"]:
            if t["marks"] < int(t["dur"]) / 5.0:
                gaps += 1
        if gaps:
            res["warnings"].append(
                "%d 条任务的横道不连续或只占区间一部分（列宽 5 天时按整列判定，起止可能各差几天）" % gaps)
    return res


def to_xlsx(rows, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    wb = Workbook()
    ws = wb.active
    ws.title = "任务表"
    head = ["序号", "分部/区域", "任务名称", "开始", "完成", "工期(天)", "横道列", "判定依据"]
    ws.append(head)
    for i, t in enumerate(rows, 1):
        ws.append([i, t["part"], t["name"], t["start"], t["end"], t["dur"],
                   "%s-%s" % tuple(t["cols"]), "第%d行 %d格" % (t["row"], t["marks"])])
    for c in ws[1]:
        c.font = Font(bold=True)
    for col, w in zip("ABCDEFGH", (6, 16, 40, 12, 12, 10, 10, 16)):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        row[2].alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    wb.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="填色式横道图 → 标准任务表")
    ap.add_argument("src")
    ap.add_argument("--year", type=int, help="表头没写年份时用它（跨年区间自动 +1）")
    ap.add_argument("--sheet", help="工作表名，默认第一个")
    ap.add_argument("-o", "--output", "--out", dest="out", help="输出 plan.json")
    ap.add_argument("--to-xlsx", help="输出任务表 xlsx")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--dump-fills", action="store_true", help="打印每行横道列与判定依据")
    a = ap.parse_args(argv)

    if not a.year:
        print("✗ 必须给 --year（表头大多只写月.日）")
        return 2
    wb = load_workbook(a.src, data_only=True)
    ws = wb[a.sheet] if a.sheet else wb.worksheets[0]
    res = parse_sheet(ws, a.year, a.sheet)
    if not res["tasks"]:
        print("✗ %s：%s" % (os.path.basename(a.src), "；".join(res["warnings"]) or "没读到任务"))
        return 2

    print("✓ %s / %s：表头第 %d 行，%d 个日期列，%d 条任务"
          % (os.path.basename(a.src), res["sheet"], res["header_row"], res["date_cols"], len(res["tasks"])))
    for w in res["warnings"]:
        print("  · %s" % w)
    if a.preview or a.dump_fills:
        print("\n  序  分部/区域        任务                                开始        完成        工期  列")
        for i, t in enumerate(res["tasks"], 1):
            print("  %-3d %-14s %-32s %s  %s  %-4d %s"
                  % (i, (t["part"] or "")[:12], t["name"][:30], t["start"], t["end"], t["dur"],
                     "-".join(t["cols"])))

    if a.out:
        payload = {
            "meta": {
                "source": os.path.basename(a.src),
                "kind": "fill-gantt",
                "sheet": res["sheet"],
                "header_row": res["header_row"],
                "date_cols": res["date_cols"],
                "task_count": len(res["tasks"]),
                "relation_count": 0,
                "warnings": res["warnings"] + ["横道无紧前关系，需要时用 import_plan --infer 补"],
            },
            "tasks": [{
                "id": str(i), "name": t["name"], "start": t["start"], "end": t["end"],
                "dur": t["dur"], "qty": "", "unit": "", "crew": "", "owner": "",
                "wbs": t["part"], "note": "填色横道 第%d行" % t["row"], "pred": [],
            } for i, t in enumerate(res["tasks"], 1)],
        }
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print("\n  已写出：%s" % os.path.abspath(a.out))
    if a.to_xlsx:
        to_xlsx(res["tasks"], a.to_xlsx)
        print("  已写出表格：%s" % os.path.abspath(a.to_xlsx))
    return 0


if __name__ == "__main__":
    import cli
    sys.exit(cli.run(main))
