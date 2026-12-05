#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Excel 原生横道图（三种做法，全是教程里那几套，但不用手点）

为什么单独写这个：原来技能出的横道图都是"在单元格里涂色"，位置是按行列算死的，
甲方拿到手想改一条任务的日期，整张图不会跟着动，只能重排。Excel 圈子里真正通用的
三种做法是：

  ① chart —— 堆积条形图法（Microsoft 官方推荐的路子）
     前置空白段（无填充无边框）+ 工期段 堆叠；类别轴逆序；数值轴换成日期刻度。
     好处：是真正的图表对象，改数据源日期，条子自己跟着走；能另存为图表模板。
  ② cf —— 条件格式法（抖音上最常见的那种"动态甘特图"）
     一行一天铺日期，公式 =AND(G$2>=$C3,G$2<=$D3) 判是否落在工期内；
     再加"今日线"、周末底色、"已完成"深色段。没有图表对象，改完日期立刻变色。
  ③ bar —— REPT 字符条
     =REPT("█",ROUND(工期占比*40,0))，贴到微信/邮件里不跑版，打印不用调缩放。

三个 sheet 可以只出一种（--style），也可以一次全出（--style all）。

输入：plan.json（import_plan / fill_gantt / plan_engine 输出，含 tasks[].name/start/end/dur）
     或 --demo 生成示例。

用法：
  python3 gantt_excel.py plan.json -o 横道图.xlsx --style all
  python3 gantt_excel.py plan.json -o 横道图.xlsx --style cf --title "某项目总进度"
  python3 gantt_excel.py --demo -o 示例.xlsx
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys

EPOCH = dt.date(1899, 12, 30)  # Excel 1900 历法基准


def serial(d: dt.date) -> int:
    return (d - EPOCH).days


def parse_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = str(v or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y年%m月%d日"):
        try:
            return dt.datetime.strptime(s[:len(fmt) + 8], fmt).date()
        except Exception:
            continue
    import re
    m = re.search(r"(20\d\d)\D{1,2}(\d{1,2})\D{1,2}(\d{1,2})", s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


# --------------------------------------------------------------------------- 数据

def load_rows(path=None, demo=False):
    """统一成 [{name,start,end,dur,pct,owner,level,note}]，日期为 date。"""
    tasks = []
    if demo or not path:
        base = dt.date(2026, 3, 1)
        raw = [
            ("施工准备", 0, 9, 0, "—"),
            ("土方开挖", 8, 12, 100, "张"),
            ("垫层及防水", 20, 9, 80, "张"),
            ("筏板基础", 29, 16, 45, "张"),
            ("地下室结构（-2F~-1F）", 45, 34, 10, "李"),
            ("主体结构 1-10F", 79, 62, 0, "李"),
            ("主体结构 11-20F", 141, 60, 0, "李"),
            ("二次结构（ALC）", 180, 70, 0, "王"),
            ("机电安装", 200, 90, 0, "赵"),
            ("外立面幕墙", 240, 80, 0, "赵"),
            ("精装修", 300, 95, 0, "王"),
            ("竣工验收", 396, 14, 0, "—"),
        ]
        for name, off, dur, pct, owner in raw:
            tasks.append(dict(name=name, start=base + dt.timedelta(days=off),
                              end=base + dt.timedelta(days=off + dur - 1),
                              dur=dur, pct=pct, owner=owner, level=0, note="",
                              summary=False))
        return tasks, dict(title="示例项目总进度计划", project="示例项目")

    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    meta = doc.get("meta") or {}
    for t in doc.get("tasks") or []:
        s, e = parse_date(t.get("start")), parse_date(t.get("end"))
        if not s:
            continue
        if not e:
            e = s + dt.timedelta(days=max(int(t.get("dur") or 1), 1) - 1)
        dur = (e - s).days + 1
        pct = t.get("pct")
        if pct in (None, ""):
            pct = t.get("progress")
        try:
            pct = float(str(pct).replace("%", "")) if pct not in (None, "") else 0.0
            if pct <= 1.0 and pct > 0:
                pct *= 100.0
        except Exception:
            pct = 0.0
        tasks.append(dict(name=str(t.get("name") or "").strip(), start=s, end=e,
                          dur=dur, pct=max(0.0, min(100.0, pct)),
                          owner=t.get("owner") or "", level=int(t.get("level") or 0),
                          note=t.get("note") or "", wbs=t.get("wbs") or ""))
    tasks = [t for t in tasks if t["name"]]
    if not tasks:
        raise SystemExit("plan.json 里没有可用的任务（name + start 至少要有）")
    # 汇总行识别：跨度 ≥ 全项目 95% 且不止一条 → 画出来是横贯全图的总条（同 Project 的摘要任务）
    lo, hi, span = summarize(tasks)
    for t in tasks:
        t["summary"] = len(tasks) > 2 and (t["end"] - t["start"]).days + 1 >= span * 0.95
    return tasks, dict(title=meta.get("title") or meta.get("name") or "进度计划",
                       project=meta.get("project") or meta.get("name") or "")


def summarize(tasks):
    lo = min(t["start"] for t in tasks)
    hi = max(t["end"] for t in tasks)
    return lo, hi, (hi - lo).days + 1


def tick_unit(span):
    if span <= 21:
        return 1
    if span <= 70:
        return 7
    if span <= 200:
        return 14
    if span <= 500:
        return 30
    return 60


# --------------------------------------------------------------------------- 样式

C_HDR = "FF1F3864"
C_HDR_TXT = "FFFFFFFF"
C_BAR = "FF2E75B6"       # 计划条
C_DONE = "FF1F5C99"      # 已完成（深）
C_PLAN_LIGHT = "FFBDD7EE"  # 剩余（浅）
C_TODAY = "FFC00000"
C_WEEKEND = "FFF2F2F2"
C_SUM = "FFEFEFEF"
C_GRID = "FFD9D9D9"


def _thin(color=C_GRID):
    from openpyxl.styles import Side
    return Side(style="thin", color=color)


def _borders(ws, r1, c1, r2, c2, color=C_GRID):
    from openpyxl.styles import Border
    s = _thin(color)
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            ws.cell(r, c).border = Border(left=s, right=s, top=s, bottom=s)


def _header(ws, row, cols, widths=None, height=30):
    from openpyxl.styles import Alignment, Font, PatternFill
    for i, (title, width) in enumerate(cols, 1):
        c = ws.cell(row, i, title)
        c.font = Font(name="微软雅黑", size=10, bold=True, color=C_HDR_TXT)
        c.fill = PatternFill("solid", fgColor=C_HDR)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if width:
            from openpyxl.utils import get_column_letter
            ws.column_dimensions[get_column_letter(i)].width = width
    ws.row_dimensions[row].height = height


def _title(ws, row, text, ncol, sub=""):
    from openpyxl.styles import Alignment, Font
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=max(ncol, 4))
    c = ws.cell(row, 1, text)
    c.font = Font(name="微软雅黑", size=14, bold=True)
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[row].height = 26
    if sub:
        ws.merge_cells(start_row=row + 1, start_column=1, end_row=row + 1, end_column=max(ncol, 4))
        c2 = ws.cell(row + 1, 1, sub)
        c2.font = Font(name="微软雅黑", size=9, color="FF595959")
        c2.alignment = Alignment(horizontal="left", vertical="center")


def _task_sheet(wb, tasks, title, project):
    """任务表 = 编辑区。改这里的日期/完成率，三个图都跟着变（chart 靠数据源，cf 靠公式）。"""
    from openpyxl.styles import Alignment, Font, PatternFill
    ws = wb.create_sheet("任务表")
    lo, hi, span = summarize(tasks)
    _title(ws, 1, title, 9, "来源：%s ｜ 计划区间 %s ~ %s，共 %d 天 ｜ 改开始/完成日期，甘特图自动跟随"
           % (project or "—", lo.isoformat(), hi.isoformat(), span))
    cols = [("序号", 6), ("任务名称", 40), ("开始", 12), ("完成", 12),
            ("工期(天)", 9), ("完成率", 9), ("负责人", 9), ("备注", 24), ("WBS", 10)]
    _header(ws, 3, cols)
    for i, t in enumerate(tasks, 1):
        r = 3 + i
        ws.cell(r, 1, i).alignment = Alignment(horizontal="center")
        c = ws.cell(r, 2, t["name"])
        c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=False)
        c.font = Font(name="微软雅黑", size=10, bold=(t["level"] == 0 and t["dur"] > 60))
        for col, val in ((3, t["start"]), (4, t["end"])):
            cc = ws.cell(r, col, val)
            cc.number_format = "yyyy-mm-dd"
            cc.alignment = Alignment(horizontal="center")
        ws.cell(r, 5, t["dur"]).alignment = Alignment(horizontal="center")
        pc = ws.cell(r, 6, round(t["pct"] / 100.0, 4))
        pc.number_format = "0%"
        pc.alignment = Alignment(horizontal="center")
        ws.cell(r, 7, t["owner"])
        n = ws.cell(r, 8, t["note"])
        n.font = Font(name="微软雅黑", size=9, color="FF595959")
        ws.cell(r, 9, t.get("wbs") or "")
    _borders(ws, 3, 1, 3 + len(tasks), 9)
    ws.freeze_panes = "B4"
    ws.auto_filter.ref = "A3:I%d" % (3 + len(tasks))
    return ws


# --------------------------------------------------------------------------- ① 图表法

def _calc_sheet(wb, tasks, lo):
    """图表的数据源（另开一页，也算"看得见的算法"：前置空白 = 开始 - 项目起点）。

    A~H 按任务顺序放一份给人看；J~Q 再放一份**逆序**的给图表用。
    原因：Excel 条形图第一个类别画在最下面，不逆序就得靠"类别逆序"轴选项，
    而那个选项在 openpyxl 里改错轴会把日期轴反过来。直接逆序喂数据，谁打开都对。
    """
    from openpyxl.styles import Alignment, Font
    ws = wb.create_sheet("计算区")
    hdr = ["任务名称", "开始", "完成", "工期", "前置空白(天)", "已完成(天)", "剩余(天)", "完成率"]
    for base in (1, 10):
        for i, h in enumerate(hdr):
            c = ws.cell(1, base + i, h)
            c.font = Font(name="微软雅黑", size=10, bold=True)
            c.alignment = Alignment(horizontal="center", wrap_text=True)
    ws.cell(1, 10).comment = None
    ws.cell(2, 10, "↓ 图表数据（逆序：Excel 条形图从下往上画）").font = Font(
        name="微软雅黑", size=9, italic=True, color="FFC00000")
    ws.column_dimensions["J"].width = 40
    for col in "KLMNOPQ":
        ws.column_dimensions[col].width = 11

    for i, t in enumerate(tasks, 2):
        for base, row_task in ((1, t), (10, tasks[len(tasks) - (i - 1)])):
            ws.cell(i, base, row_task["name"])
            ws.cell(i, base + 1, str(row_task["start"]))
            ws.cell(i, base + 2, str(row_task["end"]))
            ws.cell(i, base + 3, row_task["dur"])
            ws.cell(i, base + 4, (row_task["start"] - lo).days)
            ws.cell(i, base + 5, round(row_task["dur"] * row_task["pct"] / 100.0))
            ws.cell(i, base + 6, row_task["dur"] - round(row_task["dur"] * row_task["pct"] / 100.0))
            ws.cell(i, base + 7, row_task["pct"] / 100.0).number_format = "0%"
    ws.column_dimensions["A"].width = 40
    for col in "BCDEFGH":
        ws.column_dimensions[col].width = 11
    return ws


def build_chart(wb, tasks, title, lo, hi, span):
    """堆积条形图 → 横道图。返回 BarChart 对象。"""
    from openpyxl.chart import BarChart, Reference
    from openpyxl.chart.shapes import GraphicalProperties
    from openpyxl.drawing.fill import PatternFillProperties  # noqa: F401
    from openpyxl.styles import Alignment

    calc = wb["计算区"]
    n = len(tasks)
    chart = BarChart()
    chart.type = "bar"
    chart.grouping = "stacked"
    chart.overlap = 100
    chart.gapWidth = 45
    chart.title = title
    chart.style = 2
    chart.height = max(7.5, min(28.0, 1.6 + 0.34 * n))
    chart.width = 26
    chart.legend = None

    # 三个系列：空白（隐藏）→ 已完成 → 剩余；取自 J~Q 逆序块（N=前置空白 O=已完成 P=剩余）
    off = Reference(calc, min_col=14, min_row=2, max_row=1 + n)
    done = Reference(calc, min_col=15, min_row=2, max_row=1 + n)
    left = Reference(calc, min_col=16, min_row=2, max_row=1 + n)
    chart.add_data(off, titles_from_data=False)
    has_progress = any(t["pct"] > 0 for t in tasks)
    if has_progress:
        chart.add_data(done, titles_from_data=False)
    chart.add_data(left, titles_from_data=False)

    s_off = chart.series[0]
    s_off.graphicalProperties = GraphicalProperties()
    s_off.graphicalProperties.noFill = True          # ① 前置空白设"无填充"
    s_off.graphicalProperties.ln.noFill = True        #    边框也去掉（教程第 11 步）
    for s in chart.series[1:]:
        s.graphicalProperties = GraphicalProperties()
    if has_progress:
        chart.series[1].graphicalProperties.solidFill = C_DONE
        chart.series[1].graphicalProperties.ln.noFill = True
        chart.series[2].graphicalProperties.solidFill = C_PLAN_LIGHT
        chart.series[2].graphicalProperties.ln.noFill = True
    else:
        chart.series[1].graphicalProperties.solidFill = C_BAR
        chart.series[1].graphicalProperties.ln.noFill = True

    # 类别轴 = 任务名（数据已逆序喂，第一条任务落在最上面，不用动"类别逆序"开关）
    chart.set_categories(Reference(calc, min_col=10, min_row=2, max_row=1 + n))
    chart.x_axis.delete = False
    chart.x_axis.majorTickMark = "none"
    chart.x_axis.axPos = "l"      # 横条图里类别轴画在左边（任务名竖排）
    chart.x_axis.tickLblPos = "nextTo"

    # 数值轴 = 日期刻度：序列值 + 数字格式伪造成日期，最小/最大值锁到计划区间
    chart.y_axis.number_format = 'm"月"d"日"'
    chart.y_axis.majorUnit = tick_unit(span)
    chart.y_axis.scaling.min = serial(lo)
    chart.y_axis.scaling.max = serial(hi) + 1
    chart.y_axis.scaling.orientation = "minMax"
    chart.y_axis.majorGridlines = None
    chart.y_axis.delete = False
    chart.y_axis.axPos = "b"      # 日期轴压到底部
    chart.y_axis.crosses = "autoZero"
    return chart


def style_chart_sheet(ws, chart, n, span):
    from openpyxl.styles import Alignment
    ws.sheet_view.showGridLines = False
    ws.add_chart(chart, "A1")
    # 图表按天数拉宽，避免 400 天的条子挤成一团
    ws.column_dimensions["A"].width = min(60, max(20, 14 + span / 20))


# --------------------------------------------------------------------------- ② 条件格式法

def split_windows(lo, hi, max_days=120):
    """超过 max_days 就按自然季度切页。

    425 天铺在一张图上 = 431 列 × 2.6 字符 ≈ 2.1 米宽，打 A3 要 4 页、缩到 19%，
    等于白做。教程里那种"滚动条看四周"是表单控件做的（openpyxl 写不了），
    这里退一步：按季度分页，每页 90 天左右，一页看得清。
    """
    if (hi - lo).days + 1 <= max_days:
        return [(lo, hi)]
    out = []
    cur = lo
    while cur <= hi:
        q_end_month = (cur.month - 1) // 3 * 3 + 3
        nxt = dt.date(cur.year + 1, 1, 1) if q_end_month == 12 else dt.date(cur.year, q_end_month + 1, 1)
        out.append((cur, min(hi, nxt - dt.timedelta(days=1))))
        cur = nxt
    return out


def build_cf(wb, tasks, title, wlo, whi, sheet_name=None, full=None):
    """条件格式甘特图；wlo~whi 是这一页铺的日期窗（可以只是项目的一段）。"""
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    ws = wb.create_sheet(sheet_name or "条件格式甘特图")
    ws.sheet_view.showGridLines = False
    n = len(tasks)
    lo, hi = wlo, whi
    ndays = (hi - lo).days + 1
    first_day_col = 7                     # G 列起铺日期
    last_col = first_day_col + ndays - 1

    part = ""
    if full and (full[1] - full[0]).days + 1 > ndays:
        part = "　｜　本页只有 %s ~ %s（按季度分页，其余见相邻页）" % (lo.isoformat(), hi.isoformat())
    _title(ws, 1, title, first_day_col + min(ndays, 12),
           "公式版：=AND(日期行>=开始, 日期行<=完成) 自动染色；深色=已完成；红线=今天。"
           "改任务表日期立即变色，不需要重画" + part)

    # 日期表头（第 3 行）：一行一天，45° 倾斜防挤
    hdr = [("序号", 5), ("任务名称", 28), ("开始", 9), ("完成", 9), ("工期", 6), ("完成率", 7)]
    for i, (t, w) in enumerate(hdr, 1):
        c = ws.cell(3, i, t)
        c.font = Font(name="微软雅黑", size=9, bold=True, color=C_HDR_TXT)
        c.fill = PatternFill("solid", fgColor=C_HDR)
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = w
    for k in range(ndays):
        d = lo + dt.timedelta(days=k)
        col = first_day_col + k
        c = ws.cell(3, col, d)
        c.number_format = "d"
        c.font = Font(name="微软雅黑", size=8, color=C_HDR_TXT)
        c.fill = PatternFill("solid", fgColor=C_HDR)
        c.alignment = Alignment(horizontal="center", vertical="bottom", textRotation=90)
        ws.column_dimensions[get_column_letter(col)].width = 2.0   # 一天一列，A3 横向一季正好一页
    ws.row_dimensions[3].height = 46

    # 任务行
    for i, t in enumerate(tasks, 1):
        r = 3 + i
        ws.row_dimensions[r].height = 18
        ws.cell(r, 1, i).alignment = Alignment(horizontal="center", vertical="center")
        nm = ws.cell(r, 2, t["name"])
        nm.font = Font(name="微软雅黑", size=9, bold=(t["level"] == 0 and t["dur"] > 60))
        nm.alignment = Alignment(horizontal="left", vertical="center")
        for col, val in ((3, t["start"]), (4, t["end"])):
            cc = ws.cell(r, col, val)
            cc.number_format = "mm-dd"
            cc.font = Font(name="微软雅黑", size=9)
            cc.alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(r, 5, t["dur"]).alignment = Alignment(horizontal="center", vertical="center")
        pc = ws.cell(r, 6, round(t["pct"] / 100.0, 4))
        pc.number_format = "0%"
        pc.alignment = Alignment(horizontal="center", vertical="center")

    data_r1, data_r2 = 4, 3 + n
    rng = "%s%d:%s%d" % (get_column_letter(first_day_col), data_r1,
                         get_column_letter(last_col), data_r2)
    dl = get_column_letter(first_day_col)

    # 规则 1：已完成部分深色（先判，命中即停）
    ws.conditional_formatting.add(rng, FormulaRule(
        formula=['AND(%s$3>=$C%d,%s$3<=$C%d+ROUND(($D%d-$C%d+1)*$F%d,0)-1)'
                 % (dl, data_r1, dl, data_r1, data_r1, data_r1, data_r1)],
        fill=PatternFill("solid", start_color=C_DONE, end_color=C_DONE),
        stopIfTrue=True))
    # 规则 2：计划条浅蓝
    ws.conditional_formatting.add(rng, FormulaRule(
        formula=['AND(%s$3>=$C%d,%s$3<=$D%d)' % (dl, data_r1, dl, data_r1)],
        fill=PatternFill("solid", start_color=C_PLAN_LIGHT, end_color=C_PLAN_LIGHT),
        stopIfTrue=True))
    # 规则 3：周末底色（只刷日期列，别把序号/任务名列也算进来，否则公式对文本取 WEEKDAY 会报错）
    day_hdr_rng = "%s3:%s3" % (get_column_letter(first_day_col), get_column_letter(last_col))
    day_all_rng = "%s3:%s%d" % (get_column_letter(first_day_col),
                                get_column_letter(last_col), data_r2)
    ws.conditional_formatting.add(day_all_rng, FormulaRule(
        formula=['AND(%s$3<>"",WEEKDAY(%s$3,2)>5)' % (dl, dl)],
        fill=PatternFill("solid", start_color="FFF7F9FC", end_color="FFF7F9FC")))
    # 规则 4：今日线（左右两道细红边）
    ws.conditional_formatting.add(day_all_rng, FormulaRule(
        formula=['%s$3=TODAY()' % dl],
        border=Border(left=Side(style="medium", color=C_TODAY),
                      right=Side(style="medium", color=C_TODAY))))

    # 每两周一格的竖线，长计划不至于看花眼
    for k in range(0, ndays, 14):
        col = first_day_col + k
        for r in range(3, data_r2 + 1):
            c = ws.cell(r, col)
            b = c.border
            c.border = Border(left=Side(style="hair", color="FFBFBFBF"),
                              right=b.right, top=b.top, bottom=b.bottom)

    ws.freeze_panes = "G4"
    ws.print_area = "A1:%s%d" % (get_column_letter(last_col), data_r2)
    return ws


# --------------------------------------------------------------------------- ③ 字符条

def build_bar(wb, tasks, title, lo, hi, span):
    from openpyxl.styles import Alignment, Font, PatternFill
    ws = wb.create_sheet("字符条")
    ws.sheet_view.showGridLines = False
    n = len(tasks)
    _title(ws, 1, title + "（字符条版）", 6,
           "REPT 函数打条：贴微信/邮件/钉钉不跑版，打印不用调缩放；条长按占计划总工期比例")
    # 40 格 = 整个计划跨度；跨度单独放一格，改数据只要改这里
    ws.cell(1, 8, "总跨度(天)").font = Font(name="微软雅黑", size=9, bold=True)
    sc = ws.cell(1, 9, span)
    sc.font = Font(name="微软雅黑", size=9, bold=True)
    sc.alignment = Alignment(horizontal="center")
    ws.cell(2, 8, "起始日").font = Font(name="微软雅黑", size=9)
    ws.cell(2, 9, lo).number_format = "yyyy-mm-dd"
    ws.cell(2, 9).font = Font(name="微软雅黑", size=9)
    ws.column_dimensions["H"].width = 11
    ws.column_dimensions["I"].width = 12

    _header(ws, 3, [("任务名称", 36), ("开始", 11), ("完成", 11), ("工期", 7),
                    ("占全长", 8), ("甘特（按工期占比）", 46)])
    for i, t in enumerate(tasks, 1):
        r = 3 + i
        ws.cell(r, 1, t["name"]).font = Font(name="微软雅黑", size=10)
        for col, val, fmt in ((2, t["start"], "mm-dd"), (3, t["end"], "mm-dd")):
            c = ws.cell(r, col, val)
            c.number_format = fmt
            c.alignment = Alignment(horizontal="center")
            c.font = Font(name="微软雅黑", size=9)
        ws.cell(r, 4, t["dur"]).alignment = Alignment(horizontal="center")
        share = t["dur"] / float(span)
        ws.cell(r, 5, round(share, 4)).number_format = "0.0%"
        ws.cell(r, 5).alignment = Alignment(horizontal="center")
        # 起点缩进（空格模拟前置空白）+ █ 条；$I$1 = 总跨度，整行 40 格
        formula = ('=REPT(" ",ROUND((C{r}-$I$2)/$I$1*40,0))'
                   '&REPT("█",MAX(1,ROUND(D{r}/$I$1*40,0)))').format(r=r)
        c = ws.cell(r, 6, formula)
        c.font = Font(name="Consolas", size=9, color=C_BAR)
        c.alignment = Alignment(horizontal="left", vertical="center")
    _borders(ws, 3, 1, 3 + n, 6)
    ws.freeze_panes = "A4"
    return ws


# --------------------------------------------------------------------------- 说明

def build_readme(wb, tasks, lo, hi, span, styles):
    from openpyxl.styles import Alignment, Font
    ws = wb.create_sheet("说明")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 96
    lines = [
        ("三种做法怎么选", ""),
        ("图表法", "堆积条形图：前置空白段无填充 + 工期段。真图表对象，能改颜色/加标签/另存图表模板；"
                 "适合报甲方、打印。缺点：Excel 里条子位置跟数据源绑死，删行要重设数据源。"),
        ("条件格式法", "一行一天，公式 AND(日期>=开始,日期<=完成) 自动染色。改日期立刻变色，"
                    "加今日线、周末底色、已完成段都靠规则；抖音上那种「动态甘特图」就是这个。"
                    "缺点：不是图表对象，不能拖拽调日期；天数多了列很窄。"),
        ("字符条", "REPT 打字符。贴微信/邮件不跑版，适合日报、周报正文；不适合正式汇报。"),
        ("", ""),
        ("怎么用", "改「任务表」里的开始/完成/完成率 → 条件格式页立刻变色；"
                 "「图表」页若是数据源引用「计算区」，改任务表后需在图表上右键→选择数据→刷新（或重跑脚本）。"),
        ("本次数据", "共 %d 条任务，%s ~ %s，跨度 %d 天" % (len(tasks), lo.isoformat(), hi.isoformat(), span)),
        ("生成方式", "python3 gantt_excel.py plan.json -o 输出.xlsx --style all"),
        ("已知边界", "1) 里程碑（工期 0）按 1 天画；2) 图表法不画逻辑关系线（Excel 原生条形图没有依赖箭头，"
                 "要箭头走 network_diagram.py 的双代号图）；3) 条件格式页超过 120 天自动按季度分页"
                 "（一页 90 天左右才看得清，想一页到底就 --cf-days 调大）；4) 条长按含首尾天数画，"
                 "条尾会多出 1 天；5) 完成率没有数据源时按 0 画，不猜。"),
    ]
    r = 1
    for k, v in lines:
        ws.cell(r, 1, k).font = Font(name="微软雅黑", size=10, bold=True)
        c = ws.cell(r, 2, v)
        c.font = Font(name="微软雅黑", size=9)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if v and len(v) > 60:
            ws.row_dimensions[r].height = 30 + 12 * (len(v) // 60)
        r += 1
    return ws


# --------------------------------------------------------------------------- 主流程

def build(rows, meta, out, style="all", title=None, cf_days=120):
    from openpyxl import Workbook
    import plan_engine as pe

    tasks = rows
    lo, hi, span = summarize(tasks)
    title = title or meta.get("title") or "进度计划"

    wb = Workbook()
    wb.remove(wb.active)
    made = []

    if style in ("all", "chart", "cf", "bar"):
        ws0 = _task_sheet(wb, tasks, title, meta.get("project") or meta.get("title") or "")
        pe.print_setup(ws0, title_row=3, paper="A4", orient="landscape", margin=0.5)
        made.append("任务表")

    if style in ("all", "chart"):
        calc = _calc_sheet(wb, tasks, lo)
        pe.print_setup(calc, paper="A4", orient="landscape", margin=0.5)
        ws = wb.create_sheet("甘特图")
        ch = build_chart(wb, tasks, title, lo, hi, span)
        style_chart_sheet(ws, ch, len(tasks), span)
        pe.print_setup(ws, paper="A3", orient="landscape", margin=0.5)
        made.append("甘特图")

    if style in ("all", "cf"):
        wins = split_windows(lo, hi, cf_days)
        for wlo, whi in wins:
            sub = [t for t in tasks if t["end"] >= wlo and t["start"] <= whi]
            if not sub:
                continue
            name = "条件格式甘特图" if len(wins) == 1 else "条件格式-%dQ%d" % (
                wlo.year, (wlo.month - 1) // 3 + 1)
            ws = build_cf(wb, sub, title, wlo, whi, sheet_name=name, full=(lo, hi))
            pe.print_setup(ws, title_row=3, paper="A3", orient="landscape", margin=0.3, fit_w=1)
            made.append(name)

    if style in ("all", "bar"):
        ws = build_bar(wb, tasks, title, lo, hi, span)
        pe.print_setup(ws, title_row=3, paper="A4", orient="landscape", margin=0.5)
        made.append("字符条")

    rd = build_readme(wb, tasks, lo, hi, span, made)
    pe.print_setup(rd, paper="A4", orient="portrait", margin=0.6)

    # 计算区放最后并隐藏，避免"打开就看到一堆辅助列"
    if "计算区" in wb.sheetnames:
        wb["计算区"].sheet_state = "hidden"

    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    wb.save(out)
    return dict(path=out, sheets=made, n=len(tasks),
                lo=lo.isoformat(), hi=hi.isoformat(), span=span)


def main():
    ap = argparse.ArgumentParser(description="Excel 原生横道图（堆积条形图 / 条件格式 / 字符条）")
    ap.add_argument("plan", nargs="?", help="plan.json 路径")
    ap.add_argument("-o", "--output", default="横道图.xlsx")
    ap.add_argument("--style", default="all", choices=["all", "chart", "cf", "bar"])
    ap.add_argument("--title", default=None)
    ap.add_argument("--demo", action="store_true", help="用内置示例数据")
    ap.add_argument("--cf-days", type=int, default=120,
                    help="条件格式页每页铺多少天，超过就按季度分页（默认 120）")
    ap.add_argument("--skip-summary", action="store_true",
                    help="去掉横贯全项目的汇总条（Project 摘要任务那种）")
    args = ap.parse_args()

    rows, meta = load_rows(args.plan, demo=args.demo or not args.plan)
    if args.skip_summary:
        rows = [t for t in rows if not t.get("summary")]
        if not rows:
            raise SystemExit("去掉汇总行后没有任务了，别加 --skip-summary")
    res = build(rows, meta, args.output, args.style, args.title, args.cf_days)
    print("已生成 %s" % res["path"])
    print("  页：%s" % "、".join(res["sheets"]))
    print("  任务 %d 条，%s ~ %s（%d 天）" % (res["n"], res["lo"], res["hi"], res["span"]))


if __name__ == "__main__":
    import cli
    sys.exit(cli.run(main))
