#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""楼层 × 工序"柱状图"读回：完成日期矩阵 → 台账 + 汇总 + 体检

样本二的柱状图不是色块横道，而是**每格填完成日期**，每道工序占两列：

    行1  某住宅项目主体结构施工进度柱状图（内控）
    行2  工序 | 抹灰(合并2列) | 配管(2列) | 第一遍地面(2列) | …
    行3  26F  | 2018-06-30 | 2018-07-19 | 2018-07-05 | 2018-08-18 | …
    行4  25F  | …
    …    楼层自上而下递减（26F→1F）

左列＝计划完成日，右列＝实际完成日。第二张表是"资源计划"：层段 × 工种 × 人数 + 材料 + 机械。

本脚本做三件事：
1. 长表：楼层/工序/计划完成/实际完成/偏差天数/状态（提前/按期/滞后/未完成）
2. 汇总：每道工序的计划与实际首末日期、滞后分布、按层段统计
3. 体检：日期笔误（2081、2108、多写一段"2018/8/8/2"）、文本日期、缺实际值、楼层跳号

用法
----
  python3 column_chart.py 柱状图.xlsx -o 台账.xlsx --preview
  python3 column_chart.py 柱状图.xlsx --sheet "2#楼进度计划" --year 2018 -o 台账.xlsx
  python3 column_chart.py 柱状图.xlsx --dump       # 打印识别到的工序与楼层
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

FLOOR_RE = re.compile(r"^\s*(-?\d+)\s*(F|层|楼)\s*$", re.I)
DATE_RE = re.compile(r"(\d{4})\s*[.\-/年]\s*(\d{1,2})\s*[.\-/月]\s*(\d{1,2})")
YEAR_MIN, YEAR_MAX = 2010, 2035


def parse_date(v, year_default=None):
    """返回 (date|None, 问题描述|None)。日期写法在真实表里非常乱，这里全部容错并记原因。"""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None, None
    if isinstance(v, dt.datetime):
        d = v.date()
        if YEAR_MIN <= d.year <= YEAR_MAX:
            return d, None
        return None, "年份笔误：%s（合理范围 %d-%d）" % (d.isoformat(), YEAR_MIN, YEAR_MAX)
    if isinstance(v, dt.date):
        if YEAR_MIN <= v.year <= YEAR_MAX:
            return v, None
        return None, "年份笔误：%s（合理范围 %d-%d）" % (v.isoformat(), YEAR_MIN, YEAR_MAX)
    if isinstance(v, (int, float)):
        # Excel 序列值（1900 历法）；43300 ≈ 2018-07-11
        n = int(v)
        if 20000 <= n <= 80000:
            base = dt.date(1899, 12, 30)
            d = base + dt.timedelta(days=n)
            if YEAR_MIN <= d.year <= YEAR_MAX:
                return d, "序列值 %d 已换算" % n
            return None, "序列值 %d 换算为 %s，超出合理年份" % (n, d)
        return None, "数字 %s 不是有效日期" % v
    s = str(v).strip()
    m = DATE_RE.search(s)
    if not m:
        return None, "认不出日期写法：%s" % s[:20]
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    extra = s[m.end():].strip(" \t/-.日")
    if not (YEAR_MIN <= y <= YEAR_MAX):
        return None, "年份笔误：%s（合理范围 %d-%d）" % (s[:20], YEAR_MIN, YEAR_MAX)
    try:
        out = dt.date(y, mo, d)
    except ValueError:
        return None, "非法日期：%s" % s[:20]
    if extra and re.search(r"\d", extra):
        return out, "日期后有多余字符「%s」，按前三位取" % extra[:6]
    return out, None


def norm_floor(v):
    if v is None:
        return None
    if isinstance(v, (int, float)) and 1 <= float(v) <= 99:
        return int(v)
    s = str(v).strip()
    m = FLOOR_RE.match(s)
    if m:
        return int(m.group(1))
    # 纯数字字符串
    if s.isdigit() and 1 <= int(s) <= 99:
        return int(s)
    return None


def detect_layout(ws):
    """找表头行（含"工序/楼层/层"字样的行）与工序列组。"""
    header_row = None
    for r in range(1, min(ws.max_row, 8) + 1):
        for c in range(1, min(ws.max_column, 4) + 1):
            v = ws.cell(r, c).value
            if isinstance(v, str) and v.strip() in ("工序", "楼层", "层数", "层"):
                header_row = r
                break
        if header_row:
            break
    if not header_row:
        return None, [], None
    # 工序：表头行里横向合并的块，或相邻两列同名（合并被拆开的情况）
    procs = []
    merged = {}
    for m in ws.merged_cells.ranges:
        if m.min_row == header_row and m.max_row >= header_row:
            merged[m.min_col] = (m.min_col, m.max_col)
    c = 1
    while c <= ws.max_column:
        v = ws.cell(header_row, c).value
        txt = str(v).strip() if v is not None else ""
        if c in merged:
            a, b = merged[c]
            procs.append((txt, a, b))
            c = b + 1
            continue
        if txt:
            # 无合并：看右边一格是否同文本（"计划/实际"两列被拆开）
            nxt = ws.cell(header_row, c + 1).value
            if str(nxt).strip() == txt and nxt is not None:
                procs.append((txt, c, c + 1))
                c += 2
                continue
            procs.append((txt, c, c))
        c += 1
    procs = [p for p in procs if p[0] and p[0] not in ("工序", "楼层", "层数", "层")]
    # 表头被图形/文本框占用时，单元格里剩下的只是"东单元""31F"这类非工序词，
    # 这种表读出来会是假数据，宁可报错也不猜。
    junk = [p for p in procs
            if FLOOR_RE.match(p[0]) or p[0] in ("东单元", "西单元", "东", "西", "单元")]
    if procs and len(junk) >= max(2, len(procs) // 2):
        return None, [], ("表头里的工序名像是楼层或单元（%s），"
                          "这张表的工序名可能写在文本框/图形里，单元格读不到"
                          % "、".join(j[0] for j in junk[:4]))
    return header_row, procs, None


def read_sheet(ws, year_default=None):
    header_row, procs, reject = detect_layout(ws)
    out = {"sheet": ws.title, "header_row": header_row, "procs": [], "rows": [],
           "issues": [], "floors": []}
    if reject:
        out["issues"].append(reject)
        return out
    if not header_row or not procs:
        out["issues"].append("没找到「工序」表头，可能不是楼层×工序柱状图")
        return out
    out["procs"] = [{"name": p[0], "col_plan": p[1], "col_act": p[2]} for p in procs]
    last_floor = None
    for r in range(header_row + 1, ws.max_row + 1):
        fv = None
        for c in range(1, min(procs[0][1], 4)):
            fv = norm_floor(ws.cell(r, c).value)
            if fv is not None:
                break
        if fv is None:
            continue
        if last_floor is not None and fv == last_floor:
            out["issues"].append("第 %d 行楼层重复：%dF" % (r, fv))
        if last_floor is not None and abs(fv - last_floor) != 1 and not (last_floor == 1 and fv <= 0):
            out["issues"].append("第 %d 行楼层跳号：%dF → %dF" % (r, last_floor, fv))
        last_floor = fv
        out["floors"].append(fv)
        for p in out["procs"]:
            vp = ws.cell(r, p["col_plan"]).value
            va = ws.cell(r, p["col_act"]).value if p["col_act"] != p["col_plan"] else None
            dp, ep = parse_date(vp, year_default)
            da, ea = parse_date(va, year_default)
            for msg, cell in ((ep, p["col_plan"]), (ea, p["col_act"])):
                if msg:
                    out["issues"].append("%dF「%s」%s 格：%s"
                                         % (fv, p["name"][:12], get_column_letter(cell), msg))
            if not dp and not da:
                continue
            lag = (da - dp).days if (dp and da) else None
            state = "未完成" if (dp and not da) else (
                "提前" if lag is not None and lag < 0 else
                "按期" if lag == 0 else ("滞后" if lag and lag > 0 else ""))
            out["rows"].append({
                "floor": fv, "proc": p["name"], "plan": dp.isoformat() if dp else "",
                "actual": da.isoformat() if da else "", "lag": lag if lag is not None else "",
                "state": state, "row": r,
            })
    return out


def summarize(rows):
    """按工序汇总：计划区间、实际区间、滞后天数分布。"""
    from collections import defaultdict
    d = defaultdict(list)
    for x in rows:
        d[x["proc"]].append(x)
    out = []
    for proc, items in d.items():
        ps = sorted(x["plan"] for x in items if x["plan"])
        as_ = sorted(x["actual"] for x in items if x["actual"])
        lags = [x["lag"] for x in items if isinstance(x["lag"], int)]
        done = len(as_)
        out.append({
            "工序": proc, "层数": len(items), "有实际": done,
            "计划起": ps[0] if ps else "", "计划止": ps[-1] if ps else "",
            "实际起": as_[0] if as_ else "", "实际止": as_[-1] if as_ else "",
            "滞后层数": sum(1 for x in lags if x > 0),
            "平均滞后": round(sum(lags) / len(lags), 1) if lags else "",
            "最大滞后": max(lags) if lags else "",
        })
    out.sort(key=lambda x: x["计划起"] or "9999")
    return out


def write_xlsx(res, sumry, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    from openpyxl.utils import get_column_letter as gl
    wb = Workbook()
    ws = wb.active
    ws.title = "完成节点台账"
    head = ["楼层", "工序", "计划完成", "实际完成", "偏差(天)", "状态", "源行"]
    ws.append(head)
    for x in sorted(res["rows"], key=lambda y: (-y["floor"], y["plan"] or "")):
        ws.append([x["floor"], x["proc"], x["plan"], x["actual"], x["lag"], x["state"], x["row"]])
    for c in ws[1]:
        c.font = Font(bold=True)
    for col, w in zip("ABCDEFG", (8, 30, 13, 13, 10, 9, 7)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"
    # 滞后标红（中国习惯：滞后=坏=红）
    from openpyxl.styles import PatternFill
    red = PatternFill("solid", fgColor="FFF8CBAD")
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, 6).value == "滞后":
            for c in range(1, 8):
                ws.cell(r, c).fill = red

    ws2 = wb.create_sheet("工序汇总")
    h2 = ["工序", "层数", "有实际", "计划起", "计划止", "实际起", "实际止",
          "滞后层数", "平均滞后", "最大滞后"]
    ws2.append(h2)
    for s in sumry:
        ws2.append([s["工序"], s["层数"], s["有实际"], s["计划起"], s["计划止"],
                    s["实际起"], s["实际止"], s["滞后层数"], s["平均滞后"], s["最大滞后"]])
    for c in ws2[1]:
        c.font = Font(bold=True)
    ws2.column_dimensions["A"].width = 32
    for col in "DEFG":
        ws2.column_dimensions[col].width = 13
    ws2.freeze_panes = "A2"

    ws3 = wb.create_sheet("数据体检")
    ws3.append(["序号", "问题", "说明"])
    ws3.append([0, "表头行", "第 %d 行" % (res["header_row"] or 0)])
    ws3.append([0, "工序数", "%d 道" % len(res["procs"])])
    ws3.append([0, "楼层", "%s" % ("、".join("%dF" % f for f in res["floors"][:30]) or "未识别")])
    for i, msg in enumerate(res["issues"], 1):
        ws3.append([i, msg, "按原文修正后重跑；脚本不替你改数"])
    if not res["issues"]:
        ws3.append([1, "无异常", "日期写法统一、楼层连续"])
    ws3.column_dimensions["A"].width = 6
    ws3.column_dimensions["B"].width = 70
    ws3.column_dimensions["C"].width = 34

    # 打印版式统一收口：跨页重复表头、按表宽自动缩放，避免"后面几页没表头"
    try:
        import plan_engine as pe
        pe.print_setup(ws, title_row=1, paper="A4", orient="landscape", margin=0.5)
        pe.print_setup(ws2, title_row=1, paper="A4", orient="landscape", margin=0.5)
        pe.print_setup(ws3, title_row=4, paper="A4", orient="portrait", margin=0.5)
    except Exception:
        pass
    wb.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="楼层×工序柱状图读回")
    ap.add_argument("src")
    ap.add_argument("--sheet", help="工作表名，默认取第一个含「工序」表头的")
    ap.add_argument("--year", type=int, help="日期缺年份时的默认年（本批表都带年，通常不用给）")
    ap.add_argument("-o", "--output", "--out", dest="out", help="输出 xlsx")
    ap.add_argument("--json", help="输出 JSON")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--dump", action="store_true", help="打印工序与楼层识别结果")
    a = ap.parse_args(argv)

    wb = load_workbook(a.src, data_only=True)
    sheets = [wb[a.sheet]] if a.sheet else wb.worksheets
    res = None
    for ws in sheets:
        r = read_sheet(ws, a.year)
        if r["rows"]:
            res = r
            break
    if not res:
        print("✗ %s：没找到楼层×工序柱状图（表头需含「工序」列 + 楼层行）" % os.path.basename(a.src))
        return 2

    sumry = summarize(res["rows"])
    print("✓ %s / %s：表头第 %d 行，%d 道工序，%d 个楼层，%d 条完成节点"
          % (os.path.basename(a.src), res["sheet"], res["header_row"],
             len(res["procs"]), len(res["floors"]), len(res["rows"])))
    if res["issues"]:
        print("  · 体检发现 %d 处问题（详见「数据体检」页）" % len(res["issues"]))
        for m in res["issues"][:6]:
            print("    - %s" % m)
        if len(res["issues"]) > 6:
            print("    … 其余 %d 条见输出文件" % (len(res["issues"]) - 6))
    if a.dump or a.preview:
        print("  工序：%s" % "、".join(p["name"][:10] for p in res["procs"]))
        print("  楼层：%s" % "、".join("%dF" % f for f in res["floors"]))
    if a.preview:
        print("\n  工序                        层数 有实际  计划止       实际止       滞后层 平均滞后")
        for s in sumry:
            print("  %-26s %-4d %-6d %-12s %-12s %-6d %s"
                  % (s["工序"][:24], s["层数"], s["有实际"], s["计划止"], s["实际止"],
                     s["滞后层数"], s["平均滞后"]))
    if a.out:
        write_xlsx(res, sumry, a.out)
        print("  已写出：%s" % os.path.abspath(a.out))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"sheet": res["sheet"], "procs": res["procs"], "floors": res["floors"],
                       "rows": res["rows"], "issues": res["issues"], "summary": sumry}, f,
                      ensure_ascii=False, indent=2, default=str)
        print("  已写出 JSON：%s" % os.path.abspath(a.json))
    return 0


if __name__ == "__main__":
    import cli
    sys.exit(cli.run(main))
