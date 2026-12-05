#!/usr/bin/env python3
"""剩余工作销项跟踪表（Excel）——对标本机实际在用的分析样式。

样张来源：用户提供的《某会展类项目剩余工作计划.xlsx》Sheet1。
其结构为三区并列：
    左区 任务属性：施工区｜楼层｜施工位置｜施工内容｜工程量｜劳动力｜工期｜开始｜结束｜制约因素
    中区 日历矩阵：每天一列，逐日填写"已完成／正常／未开始／未开始，受上道工序影响"等状态
    右区 滚动计划：施工位置｜完成情况｜工程量｜劳动力｜工期｜开始｜结束｜制约因素
表头上方有一行颜色图例：已完成／正在实施／正在实施但逾期未完成／逾期未开始。

本模块只做"计划侧"可自动生成的部分：属性区由计划引擎填，日历矩阵按计划区间
打底色（浅蓝＝计划实施，浅橙＝已逾期），状态文字留空供现场逐日填报；
右侧滚动计划区留空。这样既像现场在用的表，又不会伪造实际进度。
"""

import datetime as _dt

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

THIN = Side(style="thin", color="A6A6A6")
BD = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FILL = PatternFill("solid", fgColor="DCE6F1")
BAND_FILL = PatternFill("solid", fgColor="F2F2F2")
PLAN_FILL = PatternFill("solid", fgColor="DDEBF7")     # 计划实施
LATE_FILL = PatternFill("solid", fgColor="FCE4D6")     # 已逾期
DONE_FILL = PatternFill("solid", fgColor="D9D9D9")     # 已完成（图例）
RUN_FILL = PatternFill("solid", fgColor="9DC3E6")      # 正在实施
OVER_FILL = PatternFill("solid", fgColor="F4B183")     # 逾期未完成
NOT_FILL = PatternFill("solid", fgColor="FF9999")      # 逾期未开始

CEN = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)

ATTR = ["施工区", "楼层", "施工位置", "施工内容", "工程量", "劳动力", "工期", "开始时间", "结束时间", "制约因素"]
TAIL = ["施工位置", "完成情况", "工程量", "劳动力", "工期", "开始时间", "结束时间", "制约因素"]


def _d(x):
    return x if isinstance(x, _dt.date) else None


def write_tracking(wb, cfg, tasks, cal, asof, days=31, title="剩余工作计划（销项跟踪）",
                   plan_shade=True, include_tail=True):
    """在 wb 中新增一张销项跟踪表，返回 (行数, 列数, 日期范围)。"""
    from plan_engine import fmt as _fmt

    ws = wb.create_sheet("销项跟踪")

    sel = [t for t in tasks if t.get("es") is not None and cal.date(t["ef"]) >= asof]
    sel.sort(key=lambda t: ((t.get("building") or ""), (t.get("floor") or 0), t["es"]))
    d0 = asof
    d1 = asof + _dt.timedelta(days=days - 1)
    dates = [d0 + _dt.timedelta(days=i) for i in range(days)]
    nA, nD, nT = len(ATTR), len(dates), (len(TAIL) if include_tail else 0)
    last_col = nA + nD + nT

    # ---- 标题
    ws.cell(1, 1, f"{cfg.get('project', '')}　{title}").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    ws.cell(1, 1).alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 26

    # ---- 图例行（样张第一行即颜色说明）
    ws.cell(2, 1, "说明：").font = Font(size=9, bold=True)
    legend = [("已完成", DONE_FILL), ("正在实施", RUN_FILL),
              ("正在实施但逾期未完成", OVER_FILL), ("逾期未开始", NOT_FILL),
              ("计划实施", PLAN_FILL)]
    c = 2
    for lab, fill in legend:
        cell = ws.cell(2, c, lab)
        cell.fill = fill
        cell.font = Font(size=9)
        cell.alignment = CEN
        cell.border = BD
        ws.merge_cells(start_row=2, start_column=c, end_row=2, end_column=c + 2)
        for k in range(3):
            ws.cell(2, c + k).border = BD
        c += 3
    ws.row_dimensions[2].height = 18

    # ---- 表头：第 3 行属性列 + 月份带，第 4 行日期
    hr = 3
    for i, h in enumerate(ATTR, 1):
        cell = ws.cell(hr, i, h)
        cell.font = Font(bold=True, size=9)
        cell.fill = HEAD_FILL
        cell.alignment = CEN
        cell.border = BD
        ws.merge_cells(start_row=hr, start_column=i, end_row=hr + 1, end_column=i)
        ws.cell(hr + 1, i).border = BD
    # 月份带
    month_start = hr
    c0 = nA + 1
    cur = None
    for i, d in enumerate(dates):
        key = (d.year, d.month)
        if key != cur:
            if cur is not None:
                ws.merge_cells(start_row=month_start, start_column=seg0,
                               end_row=month_start, end_column=c0 + i - 1)
                ws.cell(month_start, seg0, f"{cur[0]} 年 {cur[1]} 月")
            cur, seg0 = key, c0 + i
    ws.merge_cells(start_row=month_start, start_column=seg0, end_row=month_start,
                   end_column=c0 + nD - 1)
    ws.cell(month_start, seg0, f"{cur[0]} 年 {cur[1]} 月")
    for k in range(nD):
        cell = ws.cell(month_start, c0 + k)
        cell.font = Font(bold=True, size=9)
        cell.fill = HEAD_FILL
        cell.alignment = CEN
        cell.border = BD
    # 日期行
    for i, d in enumerate(dates):
        cell = ws.cell(hr + 1, c0 + i, str(d.day))
        cell.font = Font(size=7.5)
        cell.fill = HEAD_FILL
        cell.alignment = CEN
        cell.border = BD
    # 右侧滚动计划表头
    if include_tail:
        for i, h in enumerate(TAIL):
            cell = ws.cell(hr, c0 + nD + i, h)
            cell.font = Font(bold=True, size=9)
            cell.fill = HEAD_FILL
            cell.alignment = CEN
            cell.border = BD
            ws.merge_cells(start_row=hr, start_column=c0 + nD + i, end_row=hr + 1, end_column=c0 + nD + i)
            ws.cell(hr + 1, c0 + nD + i).border = BD
    ws.row_dimensions[hr].height = 30
    ws.row_dimensions[hr + 1].height = 16

    # ---- 数据行
    r = hr + 2
    grp_start, grp_key = r, None
    band = False
    for t in sel:
        es, ef = _d(cal.date(t["es"])), _d(cal.date(t["ef"]))
        zone = t.get("building") or "全场"
        floor = f"{t['floor']}层" if t.get("floor") else ""
        pos = t.get("zone") or t.get("cat") or ""
        if (zone, floor) != grp_key:
            if grp_key is not None and r - 1 > grp_start:
                for col in (1, 2):
                    ws.merge_cells(start_row=grp_start, start_column=col,
                                   end_row=r - 1, end_column=col)
            grp_key, grp_start, band = (zone, floor), r, not band

        qty = t.get("qty")
        qtxt = (f"{qty:g}{t.get('unit', '')}" if isinstance(qty, (int, float)) else "")
        vals = [zone, floor, pos, t.get("name", ""), qtxt, t.get("crew") or "",
                f"{t['dur']:.0f}", _fmt(es), _fmt(ef), t.get("note") or ""]
        for i, v in enumerate(vals, 1):
            cell = ws.cell(r, i, v)
            cell.font = Font(size=8.5)
            cell.border = BD
            cell.alignment = LEFT if i == 4 else CEN
            if band:
                cell.fill = BAND_FILL

        # 日历矩阵
        for i, d in enumerate(dates):
            cell = ws.cell(r, c0 + i)
            cell.border = BD
            cell.alignment = CEN
            cell.font = Font(size=8)
            # 只标"计划实施区间"。不做逾期自动判色：模板阶段拿不到实际完成状态，
            # 自动标橙会被读成"已经逾期"，属于伪造进度。逾期由现场填状态后人工标色。
            if plan_shade and es and ef and es <= d <= ef:
                cell.fill = PLAN_FILL

        # 右侧滚动计划留空
        if include_tail:
            for i in range(nT):
                cell = ws.cell(r, c0 + nD + i)
                cell.border = BD
                cell.alignment = CEN
                cell.font = Font(size=8.5)
                if band:
                    cell.fill = BAND_FILL
        ws.row_dimensions[r].height = 26
        r += 1

    if grp_key is not None and r - 1 > grp_start:
        for col in (1, 2):
            ws.merge_cells(start_row=grp_start, start_column=col, end_row=r - 1, end_column=col)

    # ---- 列宽
    widths = [8.0, 6.5, 10.0, 30.0, 10.0, 6.5, 5.5, 10.5, 10.5, 24.0]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for i in range(nD):
        ws.column_dimensions[get_column_letter(c0 + i)].width = 2.9
    for i, w in enumerate([10.0, 9.0, 9.0, 6.5, 5.5, 10.0, 10.0, 18.0], c0 + nD):
        ws.column_dimensions[get_column_letter(i)].width = w

    # ---- 冻结与打印（缩放页数交给 print_setup 按表宽算，不硬写 1）
    ws.freeze_panes = ws.cell(hr + 2, 4)
    import plan_engine as pe
    pe.print_setup(ws, title_row=f"{hr}:{hr + 1}", paper="A3", orient="landscape", margin=0.5)

    return r - hr - 2, last_col, (dates[0], dates[-1])
