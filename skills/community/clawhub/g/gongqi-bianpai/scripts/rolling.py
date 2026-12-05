#!/usr/bin/env python3
"""滚动计划——用任务编号把日报、周计划、月计划、专项计划串成一条线。

这条线解决的就是"各写各的、改一处不联动"：
    日报填实际（按任务编号）
        ↓ 回写
    台账 ledger.json（唯一真值）
        ↓ 切片
    周计划（上周实绩 / 本周计划 / 下周预排）
        ↓ 汇总
    月计划（上月完成 / 本月计划）
        ↓ 收敛
    总计划（前锋线、偏差）

命令：
    # 建台账（一切从这里开始）
    python3 ledger.py 项目配置.json -o 台账 --format json,xlsx

    # 出三周滚动周计划（上周实绩 + 本周计划 + 下周预排）
    python3 rolling.py 台账.json --week 2027-12-01 -o 周计划滚动.xlsx

    # 出月计划（上月完成 + 本月计划 + 偏差）
    python3 rolling.py 台账.json --month 2027-12 -o 月计划.xlsx

    # 出日报（当日作业面 + 实际填报栏），填完直接回写
    python3 rolling.py 台账.json --day 2027-12-01 -o 日报.xlsx

    # 把填好的表回写台账（只认任务编号，不按名称模糊匹配）
    python3 rolling.py 台账.json --fill 日报-已填.xlsx
"""

import argparse
import json
import os
from datetime import date, timedelta

import plan_engine as pe
import ledger as L

DONE_MARK = {"已完成", "完成", "√", "是", "y", "Y"}


def refresh(rows, asof):
    """回写后按报表日期刷新状态，口径与 ledger.py 完全一致（不各写一套）。"""
    return L.refresh_status(rows, asof)


def d(s):
    if isinstance(s, date):
        return s
    if not isinstance(s, str):
        return None
    try:
        return pe.parse_date(s)
    except (ValueError, TypeError):
        return None


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(rows, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)


def seg_of(r):
    s = (r.get("building") or "").strip()
    if r.get("floor"):
        s = f"{s} {r['floor']}层".strip()
    return s or "全场"


def sel_window(rows, lo, hi, depth=99):
    out = []
    for r in rows:
        ps, pe_ = d(r["ps"]), d(r["pe"])
        if not ps or not pe_:
            continue
        if r["level"] > depth:
            continue
        if ps <= hi and pe_ >= lo:
            out.append(r)
    out.sort(key=lambda r: (d(r["ps"]), r["tid"]))
    return out


def stat_of(r, lo, hi):
    """在某个窗口内的状态：已完成 / 进行中 / 未开工 / 已滞后。

    只看台账里的实际值和计划值，不猜。没回填就是"未填报"。
    """
    ae, as_ = d(r.get("ae")), d(r.get("as_"))
    pe_ = d(r["pe"])
    if ae:
        return "已完成" if ae <= hi else "跨期完成"
    if as_:
        return "进行中"
    if pe_ and pe_ < lo:
        return "待核实"
    if pe_ and pe_ <= hi:
        return "应完成未报"
    return "未开工"


# ---------------------------------------------------------------- 三周滚动
def weekly(rows, anchor):
    a = d(anchor)
    mon = a - timedelta(days=a.weekday())
    weeks = {
        "prev": (mon - timedelta(days=7), mon - timedelta(days=1)),
        "cur": (mon, mon + timedelta(days=6)),
        "next": (mon + timedelta(days=7), mon + timedelta(days=13)),
    }
    return {k: sel_window(rows, lo, hi) for k, (lo, hi) in weeks.items()}, weeks


def write_weekly(path, rows, anchor, project=""):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="9E9E9E")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    wb = Workbook()
    ws = wb.active
    ws.title = "三周滚动"

    data, weeks = weekly(rows, anchor)
    mon = weeks["cur"][0]

    COLS = ["任务编号", "施工段/楼层", "工作内容", "计划开始", "计划完成", "状态/完成情况", "责任人"]
    W = [15, 17, 30, 12, 12, 13, 11]
    total = 1 + len(COLS) * 3

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=total)
    c = ws.cell(1, 1, f"{project} 周进度计划（三周滚动）　{mon} ~ {weeks['cur'][1]}")
    c.font = Font(name="黑体", size=13, bold=True)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=total)
    c = ws.cell(2, 1, "上周实绩按台账实际值填；本周/下周按台账计划值排。"
                      "「任务编号」全表唯一，日报、月计划、专项计划用同一编号对账。"
                      "空=未填报，不是已完成。")
    c.font = Font(name="宋体", size=9, color="C00000")

    c = ws.cell(3, 1, "")
    c.border = bd
    blocks = [("prev", "上周实绩", "D9E2F3"),
              ("cur", "本周计划", "FFFFFF"),
              ("next", "下周预排", "F2F2F2")]
    for bi, (k, title, fill) in enumerate(blocks):
        c0 = 2 + bi * len(COLS)
        ws.merge_cells(start_row=3, start_column=c0, end_row=3, end_column=c0 + len(COLS) - 1)
        c = ws.cell(3, c0, f"{title}　{weeks[k][0]} ~ {weeks[k][1]}")
        c.font = Font(name="黑体", size=10, bold=True)
        c.fill = PatternFill("solid", fgColor=fill)
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = bd
        for j, h in enumerate(COLS):
            cell = ws.cell(4, c0 + j, h)
            cell.font = Font(name="黑体", size=9, bold=True)
            cell.fill = PatternFill("solid", fgColor=fill if fill != "FFFFFF" else "DDEBF7")
            cell.border = bd
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[3].height = 22
    ws.row_dimensions[4].height = 26

    n = max(len(v) for v in data.values()) if data else 0
    for i in range(n):
        r = 5 + i
        ws.cell(r, 1, i + 1).border = bd
        ws.cell(r, 1).font = Font(size=9)
        for bi, (k, title, fill) in enumerate(blocks):
            c0 = 2 + bi * len(COLS)
            item = data[k][i] if i < len(data[k]) else None
            for j in range(len(COLS)):
                cell = ws.cell(r, c0 + j, "")
                cell.border = bd
                cell.font = Font(size=9)
                cell.alignment = Alignment(vertical="center", wrap_text=(j == 2))
            if not item:
                continue
            lo, hi = weeks[k]
            st = stat_of(item, lo, hi)
            vals = [item["tid"], seg_of(item), item["name"],
                    item["ps"], item["pe"],
                    ("已完成 " + item["ae"]) if (k == "prev" and item.get("ae")) else st,
                    item["resp"]]
            for j, v in enumerate(vals):
                ws.cell(r, c0 + j, v)
            if k == "prev" and st in ("待核实", "应完成未报"):
                for j in range(len(COLS)):
                    ws.cell(r, c0 + j).fill = PatternFill("solid", fgColor="FFC7CE")

    for j, w in enumerate(W * 3, 2):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.column_dimensions["A"].width = 5
    ws.freeze_panes = "C5"
    pe.print_setup(ws, title_row=True, paper="A3", orient="landscape", margin=0.5)

    # 偏差汇总页
    ws2 = wb.create_sheet("偏差汇总")
    ws2.cell(1, 1, "三周偏差汇总（按任务编号）").font = Font(name="黑体", size=12, bold=True)
    head = ["任务编号", "工作内容", "计划完成", "实际完成", "滞后天数", "状态", "责任人"]
    for j, h in enumerate(head, 1):
        c = ws2.cell(3, j, h)
        c.font = Font(name="黑体", size=9, bold=True)
        c.fill = PatternFill("solid", fgColor="DDEBF7")
        c.border = bd
    rr = 4
    devi = [r for r in data["prev"] if stat_of(r, *weeks["prev"]) in ("待核实", "应完成未报")]
    for r in devi:
        pe_ = d(r["pe"])
        ae = d(r.get("ae"))
        lag = (ae - pe_).days if ae else ((weeks["prev"][1] - pe_).days)
        vals = [r["tid"], r["name"], r["pe"], r.get("ae") or "", max(0, lag),
                stat_of(r, *weeks["prev"]), r["resp"]]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(rr, j, v)
            c.border = bd
            c.font = Font(size=9)
        rr += 1
    if rr == 4:
        ws2.cell(4, 1, "上周无滞后、无未报任务").font = Font(size=9, color="008000")
    for j, w in enumerate([14, 34, 11, 11, 9, 12, 11], 1):
        ws2.column_dimensions[get_column_letter(j)].width = w

    for _ws in wb.worksheets:
        if _ws.print_title_rows is None:
            pe.print_setup(_ws, title_row=True, paper="A3", orient="landscape", margin=0.5)
    wb.save(path)
    return data, weeks


# ---------------------------------------------------------------- 周计划·考核表式
def _cec_table_rows(items, lo=None, hi=None):
    """把任务行转成某项目周计划表的数据行（10 列，序号起）。

    计划时间裁到本周窗口：样张里写的是"该任务在本周的作业区间"，
    不是任务全期。跨周任务在本周只显示 本周一 ~ 本周日（或实际起止）。
    """
    out = []
    for i, it in enumerate(items, 1):
        qty = it.get("qty")
        qtxt = ""
        if isinstance(qty, (int, float)):
            qtxt = f"{round(qty, 2):g}{it.get('unit') or ''}"
            aq = it.get("aq")
            if isinstance(aq, (int, float)):
                qtxt += f"（实{aq:g}）"
        crew = it.get("crew")
        rtxt = f"班组{crew:g}人" if isinstance(crew, (int, float)) else ""
        pct = it.get("pct")
        name = it["name"] + (f" {pct:g}%" if isinstance(pct, (int, float)) else "")
        ps, pe_ = it.get("ps"), it.get("pe")
        if lo and hi and ps and pe_:
            try:
                ps = max(d(ps), lo).isoformat()
                pe_ = min(d(pe_), hi).isoformat()
            except (ValueError, TypeError):
                pass
        out.append([str(i), name, qtxt, rtxt,
                    ps or "", pe_ or "",
                    it.get("as_") or "", it.get("ae") or "",
                    it.get("resp") or "",
                    ""])
    return out


def write_weekly_cec_docx(path, rows, anchor, project="", building=""):
    """周计划（Word 版，某项目考核表式）。

    版式样本：周计划（考核版）。
    一个 docx 里放两张表——上周考核（填实际与纠偏）+ 本周计划（留白供填），
    落款"编制人／审核人／审批人"，可直接打印签发，也可贴到周例会纪要后面。

    与 xlsx 版的分工：xlsx 用来算和改，docx 用来签和发。
    """
    from docx_writer import Docx

    data, weeks = weekly(rows, anchor)
    mon, sun = weeks["cur"]
    pmon, psun = weeks["prev"]
    wk_of_month = (mon.day - 1) // 7 + 1

    doc = Docx(page="A3", orient="landscape", margin_cm=(1.2, 1.0, 1.2, 1.0))
    head = project + (building + " " if building else "")
    doc.title(f"{project}{building}{mon.year}年{mon.month}月份第{wk_of_month}周"
              f"进度计划（实体计划）", size=15,
              sub=f"计划周期 {mon} ~ {sun}　｜　考核周期 {pmon} ~ {psun}"
                  f"　｜　工程量与资源配置按台账带出，实际时间与纠偏措施由实施人填报",
              sub_size=8)

    # 10 列宽（cm），总宽由 docx_writer 按 A3 横向版心等比铺满
    widths = [1.1, 8.4, 3.0, 4.0, 2.1, 2.1, 2.1, 2.1, 1.9, 8.4]
    hdr1 = [{"t": "序号", "vmerge": "restart"}, {"t": "计划内容", "vmerge": "restart"},
            {"t": "工程量\n（实际完成）", "vmerge": "restart"},
            {"t": "阶段资源配置\n（实际投入）", "vmerge": "restart"},
            {"t": "计划时间", "span": 2, "vmerge": "restart"},
            {"t": "实际时间", "span": 2, "vmerge": "restart"},
            {"t": "责任人", "vmerge": "restart"},
            {"t": "滞后原因及纠偏措施", "vmerge": "restart"}]
    hdr2 = [{"t": "", "vmerge": "cont"}, {"t": "", "vmerge": "cont"},
            {"t": "", "vmerge": "cont"}, {"t": "", "vmerge": "cont"},
            {"t": "开始"}, {"t": "结束"}, {"t": "开始"}, {"t": "结束"},
            {"t": "", "vmerge": "cont"}, {"t": "", "vmerge": "cont"}]
    header = [hdr1, hdr2]
    aligns = ["center", "left", "center", "left", "center", "center",
              "center", "center", "center", "left"]

    # ① 上周考核
    doc.para(f"{project}{building}{pmon.year}年{pmon.month}月份第"
             f"{(pmon.day - 1) // 7 + 1}周进度计划考核（实体计划）",
             size=11, bold=True, align="center", space_before=4, space_after=2)
    prev_rows = _cec_table_rows(data["prev"], pmon, psun)
    for r in prev_rows:
        r[9] = "已完成" if r[7] else "未填报实际完成，需核实"
    doc.table(header + prev_rows, widths, font_pt=8, header_rows=2,
              aligns=aligns, row_h_cm=0.62)

    # ② 本周计划
    doc.para(f"{project}{building}{mon.year}年{mon.month}月份第{wk_of_month}周"
             f"进度计划（实体计划）",
             size=11, bold=True, align="center", space_before=8, space_after=2)
    cur_rows = _cec_table_rows(data["cur"], mon, sun)
    doc.table(header + cur_rows, widths, font_pt=8, header_rows=2,
              aligns=aligns, row_h_cm=0.62)

    if not cur_rows:
        doc.para("本周无计划任务（台账窗口内无 / 或周计划尚未下发）",
                 size=9, color="008000", align="center")

    doc.para("编制人：　　　　　　　　　　审核人：　　　　　　　　　　审批人：　　　　　　　　",
             size=9, space_before=10)
    doc.save(path)
    return data, weeks


# ---------------------------------------------------------------- 周计划·考核表式（Excel）
def write_weekly_cec(path, rows, anchor, project=""):
    """周计划（某项目考核表式）。

    版式样本：周计划考核表。
    表头两行：序号｜计划内容｜工程量（实际完成）｜阶段资源配置（实际投入）｜
              计划时间(开始/结束)｜实际时间(开始/结束)｜责任人｜滞后原因及纠偏措施
    与"三周滚动"的分工：滚动表看趋势，本表用来**考核与签字**——一行一个可交付事项，
    实施人、监督人、纠偏栏齐全，能直接贴到周例会纪要后面。
    """
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="000000")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    wb = Workbook()
    ws = wb.active
    ws.title = "周计划考核"

    data, weeks = weekly(rows, anchor)
    mon, sun = weeks["cur"]
    iso = mon.isocalendar()

    ws.merge_cells("A1:J1")
    # 周序按"该月第几个周"算，不是 ISO 周号——ISO 周号跨月会出现"33 月"这种错
    wk_of_month = (mon.day - 1) // 7 + 1
    c = ws.cell(1, 1, f"{project}{mon.year}年{mon.month}月第{wk_of_month}周进度计划考核（实体计划）")
    c.font = Font(name="黑体", size=14, bold=True)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    ws.merge_cells("A2:J2")
    c = ws.cell(2, 1, f"计划周期 {mon} ~ {sun}　｜　实际时间与纠偏措施由实施人填报，"
                      f"空=未填报，不得默认为已完成")
    c.font = Font(name="宋体", size=9, color="C00000")

    # 两行表头：row3 主表头 + row4 次表头
    heads = [("序号", "A"), ("计划内容", "B"), ("工程量（实际完成）", "C"),
             ("阶段资源配置（实际投入）", "D"), ("计划时间", "E"), ("", "F"),
             ("实际时间", "G"), ("", "H"), ("责任人", "I"), ("滞后原因及纠偏措施", "J")]
    for text, col in heads:
        if text:
            ws.cell(3, ord(col) - 64, text)
    # 资源配置列不纵向合并：样张里第 3 行是"阶段资源配置（实际投入）"、
    # 第 4 行是"劳动力/机械/物资"，是同列两行不同文字，合并会把第二行吞掉。
    ws.merge_cells("A3:A4"); ws.merge_cells("B3:B4"); ws.merge_cells("C3:C4")
    ws.merge_cells("E3:F3"); ws.merge_cells("G3:H3")
    ws.merge_cells("I3:I4"); ws.merge_cells("J3:J4")
    ws.cell(4, 4, "劳动力/机械/物资")
    ws.cell(4, 5, "开始"); ws.cell(4, 6, "结束")
    ws.cell(4, 7, "开始"); ws.cell(4, 8, "结束")

    for r in (3, 4):
        for j in range(1, 11):
            cell = ws.cell(r, j)
            cell.font = Font(name="黑体", size=9, bold=True)
            cell.fill = PatternFill("solid", fgColor="D9E2F3")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = bd
    ws.row_dimensions[3].height = 26
    ws.row_dimensions[4].height = 22

    items = data["cur"]
    for i, it in enumerate(items, 1):
        r = 4 + i
        qty = it.get("qty")
        qtxt = ""
        if isinstance(qty, (int, float)):
            qtxt = f"{round(qty, 2):g}{it.get('unit') or ''}"
            if it.get("aq") not in (None, ""):
                qtxt += f"（实 {it['aq']:g}）"
        crew = it.get("crew")
        rtxt = f"班组{crew:g}人" if isinstance(crew, (int, float)) else "【待填】"
        vals = [i, it["name"], qtxt, rtxt, it["ps"], it["pe"],
                it.get("as_") or "", it.get("ae") or "", it.get("resp") or "",
                "" if it.get("ae") else "未填报实际完成，需核实"]
        for j, v in enumerate(vals, 1):
            cell = ws.cell(r, j, v)
            cell.font = Font(name="宋体", size=9)
            cell.border = bd
            cell.alignment = Alignment(horizontal="left" if j in (2, 4, 10) else "center",
                                       vertical="center", wrap_text=(j in (2, 4, 10)))
        ws.row_dimensions[r].height = 30

    if not items:
        ws.cell(5, 1, "本周无计划任务").font = Font(size=9, color="008000")

    width = [6, 34, 14, 20, 11, 11, 11, 11, 11, 26]
    for j, w in enumerate(width, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "C5"
    pe.print_setup(ws, title_row="3:4", paper="A3", orient="landscape", margin=0.6)
    wb.save(path)
    return data, weeks


# ---------------------------------------------------------------- 月度
def write_monthly(path, rows, ym, project=""):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="9E9E9E")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    y, m = (int(x) for x in str(ym).split("-"))
    lo = date(y, m, 1)
    nxt = date(y + (m == 12), (m % 12) + 1, 1)
    hi = nxt - timedelta(days=1)
    pmid = date(y - (m == 1), ((m - 2) % 12) + 1, 1)
    p_lo, p_hi = pmid, lo - timedelta(days=1)

    cur = sel_window(rows, lo, hi)
    prev = sel_window(rows, p_lo, p_hi)

    wb = Workbook()
    ws = wb.active
    ws.title = "月度计划"
    head = ["任务编号", "施工段/楼层", "工作内容", "计划开始", "计划完成", "状态", "责任人"]
    W = [15, 17, 32, 12, 12, 12, 11]
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(head))
    c = ws.cell(1, 1, f"{project} {y}年{m}月度进度计划")
    c.font = Font(name="黑体", size=13, bold=True)
    c.alignment = Alignment(horizontal="center")
    ws.row_dimensions[1].height = 26
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(head))
    c = ws.cell(2, 1, f"口径：本月 {lo}~{hi} 内开工、在建、完成的全部任务，按任务编号与周计划、日报对账")
    c.font = Font(name="宋体", size=9, color="595959")
    for j, h in enumerate(head, 1):
        cell = ws.cell(3, j, h)
        cell.font = Font(name="黑体", size=9, bold=True)
        cell.fill = PatternFill("solid", fgColor="DDEBF7")
        cell.border = bd
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    r = 4
    for x in cur:
        vals = [x["tid"], seg_of(x), x["name"], x["ps"], x["pe"],
                stat_of(x, lo, hi), x["resp"]]
        for j, v in enumerate(vals, 1):
            cell = ws.cell(r, j, v)
            cell.border = bd
            cell.font = Font(size=9)
            cell.alignment = Alignment(vertical="center", wrap_text=(j == 3))
        if stat_of(x, lo, hi) in ("待核实", "应完成未报"):
            for j in range(1, len(head) + 1):
                ws.cell(r, j).fill = PatternFill("solid", fgColor="FFC7CE")
        r += 1
    for j, w in enumerate(W, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "B4"
    pe.print_setup(ws, title_row=True, paper="A3", orient="landscape", margin=0.5)

    ws2 = wb.create_sheet("上月完成情况")
    ws2.cell(1, 1, f"上月（{p_lo}~{p_hi}）任务完成情况").font = Font(name="黑体", size=12, bold=True)
    head2 = ["任务编号", "工作内容", "计划完成", "实际完成", "偏差(天)", "结论"]
    for j, h in enumerate(head2, 1):
        c = ws2.cell(3, j, h)
        c.font = Font(name="黑体", size=9, bold=True)
        c.fill = PatternFill("solid", fgColor="DDEBF7")
        c.border = bd
    rr = 4
    for x in prev:
        pe_ = d(x["pe"])
        ae = d(x.get("ae"))
        if ae:
            dev = (ae - pe_).days
            concl = "按期" if dev <= 0 else f"滞后 {dev} 天"
        elif pe_ <= p_hi:
            dev, concl = "", "未填报实际完工，需核实"
        else:
            dev, concl = "", "跨月在建"
        vals = [x["tid"], x["name"], x["pe"], x.get("ae") or "", dev, concl]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(rr, j, v)
            c.border = bd
            c.font = Font(size=9)
            c.alignment = Alignment(vertical="center", wrap_text=(j == 2))
        if "滞后" in concl:
            for j in range(1, len(head2) + 1):
                ws2.cell(rr, j).fill = PatternFill("solid", fgColor="FFC7CE")
        rr += 1
    for j, w in enumerate([14, 36, 11, 11, 9, 24], 1):
        ws2.column_dimensions[get_column_letter(j)].width = w

    for _ws in wb.worksheets:
        if _ws.print_title_rows is None:
            pe.print_setup(_ws, title_row=True, paper="A3", orient="landscape", margin=0.5)
    wb.save(path)
    return cur, prev


# ---------------------------------------------------------------- 日报
def write_daily(path, rows, day, project=""):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="9E9E9E")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    a = d(day)
    lo = hi = a
    cur = sel_window(rows, lo, hi)

    wb = Workbook()
    ws = wb.active
    ws.title = "日报-进度"
    head = ["任务编号", "施工段/楼层", "施工内容", "计划完成", "计划人数",
            "实际人数", "完成情况(√/△/×)", "滞后天数", "制约因素"]
    W = [15, 17, 28, 12, 9, 9, 16, 9, 22]
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(head))
    c = ws.cell(1, 1, f"{project} 每日进度报告　{a}　星期{'一二三四五六日'[a.weekday()]}")
    c.font = Font(name="黑体", size=13, bold=True)
    c.alignment = Alignment(horizontal="center")
    ws.row_dimensions[1].height = 26
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(head))
    c = ws.cell(2, 1, "填表：只填「实际人数、完成情况、滞后天数、制约因素」四栏；"
                      "「任务编号」不要改，回写台账靠它。√=完成 △=部分完成 ×=未完成。")
    c.font = Font(name="宋体", size=9, color="C00000")
    for j, h in enumerate(head, 1):
        cell = ws.cell(3, j, h)
        cell.font = Font(name="黑体", size=9, bold=True)
        cell.fill = PatternFill("solid", fgColor="DDEBF7")
        cell.border = bd
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    ws.row_dimensions[3].height = 30
    r = 4
    for x in cur:
        vals = [x["tid"], seg_of(x), x["name"], x["pe"], x["crew"] or "", "", "", "", ""]
        for j, v in enumerate(vals, 1):
            cell = ws.cell(r, j, v)
            cell.border = bd
            cell.font = Font(size=9)
            cell.alignment = Alignment(vertical="center", wrap_text=(j == 3))
            if j >= 6:
                cell.fill = PatternFill("solid", fgColor="FFF2CC")   # 黄底=待填
        r += 1
    if not cur:
        ws.cell(4, 1, "当日无计划作业面").font = Font(size=9)
    for j, w in enumerate(W, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "B4"
    pe.print_setup(ws, title_row=True, paper="A3", orient="landscape", margin=0.5)

    for _ws in wb.worksheets:
        if _ws.print_title_rows is None:
            pe.print_setup(_ws, title_row=True, paper="A3", orient="landscape", margin=0.5)
    wb.save(path)
    return cur


# ---------------------------------------------------------------- 回写
def fill_back(rows, path, fill_date=None):
    """把填好的日报/周报回写台账。只认任务编号。

    √ 完成   → 实际完成日 = 报表日期
    △ 部分   → 实际开始日 = 报表日期（已有则不动）
    × 未完成 → 不写任何实际值，留空等下次填

    报表日期必须由调用方给定（--fill-date 或文件名里的 YYYYMMDD / YYYY-MM-DD）。
    不从表格单元格里"猜"日期——第一列像日期的单元格可能是"计划完成"，
    猜错就把实际完成日记成了计划日期，等于编数据。
    """
    from openpyxl import load_workbook

    if fill_date:
        day = d(fill_date)
    else:
        import re
        m = re.search(r"(\d{4})-?(\d{2})-?(\d{2})", os.path.basename(path))
        day = date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
    if day is None:
        raise SystemExit("没有报表日期：加 --fill-date YYYY-MM-DD，"
                         "或把日期写进文件名（如 日报-20271201.xlsx）")

    wb = load_workbook(path, data_only=True)
    by = {r["tid"]: r for r in rows}
    hit = miss = 0
    detail = []

    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            if not row or not row[0]:
                continue
            tid = str(row[0]).strip()
            if tid not in by:
                if tid != "任务编号" and len(tid) < 20 and any(ch.isdigit() for ch in tid):
                    miss += 1
                    detail.append(f"编号 {tid} 不在台账")
                continue
            r = by[tid]
            hit += 1
            vals = [str(x).strip() for x in row if x is not None]
            mark = ""
            for v in vals:
                if v in DONE_MARK or "√" in v:
                    mark = "done"
                    break
                if "△" in v or "部分" in v:
                    mark = "part"
                    break
                if "×" in v or "未完成" in v:
                    mark = "none"
                    break
            if mark == "done":
                r["ae"] = day.isoformat()
            elif mark == "part" and not r.get("as_"):
                r["as_"] = day.isoformat()
    return hit, miss, detail, day


def main():
    ap = argparse.ArgumentParser(description="滚动计划：周/月/日报 + 回写台账")
    ap.add_argument("ledger", help="ledger.py 生成的 台账.json")
    ap.add_argument("--week", default=None, help="出周计划，给该周内任一日期")
    ap.add_argument("--style", default="gantt", choices=["gantt", "cec"],
                    help="周计划表式：gantt=三周滚动（看趋势）、cec=考核表（签字用，某项目样张口径）")
    ap.add_argument("--month", default=None, help="出月计划，YYYY-MM")
    ap.add_argument("--day", default=None, help="出日报，YYYY-MM-DD")
    ap.add_argument("--fill", default=None, help="把填好的 xlsx 回写台账")
    ap.add_argument("--fill-date", default=None,
                    help="回写的报表日期 YYYY-MM-DD；不给就从文件名里的日期取")
    ap.add_argument("-o", "--output", default=None)
    ap.add_argument("--project", default=None,
                    help="项目名，写进标题；不给则取台账文件名")
    ap.add_argument("--building", default="",
                    help="楼栋名，写进周计划标题，如 5#楼；某项目样张按楼栋分表")
    ap.add_argument("--docx", action="store_true",
                    help="cec 表式同时出 Word 版（含上周考核与本周计划两张表，可打印签发）")
    args = ap.parse_args()

    rows = load(args.ledger)
    project = (args.project if args.project is not None
               else os.path.basename(args.ledger).replace(".json", ""))

    if args.fill:
        hit, miss, detail, day = fill_back(rows, args.fill, args.fill_date)
        refresh(rows, day)
        save(rows, args.ledger)
        print(f"回写完成：报表日期 {day}，命中 {hit} 行，未匹配 {miss} 行 → 已写回 {args.ledger}")
        for x in detail[:10]:
            print("  · " + x)
        n_done = sum(1 for r in rows if r["status"] == "已完成")
        n_late = sum(1 for r in rows if r["status"] == "已滞后")
        print(f"台账现状：已完成 {n_done} 条，已滞后 {n_late} 条，共 {len(rows)} 条")
        return

    if args.week:
        if args.style == "cec":
            # 考核表式：一行一个可交付事项，带实际时间与纠偏栏，用于周例会签字
            out = args.output or f"周计划考核-{args.week}.xlsx"
            data, weeks = write_weekly_cec(out, rows, args.week, project)
            lo, hi = weeks["cur"]
            print(f"已生成 {out}（考核表式，本周 {lo}~{hi}，{len(data['cur'])} 条）")
            if args.docx:
                dp = os.path.splitext(out)[0] + ".docx"
                write_weekly_cec_docx(dp, rows, args.week, project, args.building)
                print(f"已生成 {dp}（Word 版：上周考核 {len(data['prev'])} 条 + "
                      f"本周计划 {len(data['cur'])} 条，含编制/审核/审批落款）")
        else:
            out = args.output or f"周计划滚动-{args.week}.xlsx"
            data, weeks = write_weekly(out, rows, args.week, project)
            print(f"已生成 {out}（三周滚动式）")
            for k, txt in (("prev", "上周"), ("cur", "本周"), ("next", "下周")):
                lo, hi = weeks[k]
                print(f"  {txt} {lo}~{hi}：{len(data[k])} 条")
        return

    if args.month:
        out = args.output or f"月计划-{args.month}.xlsx"
        cur, prev = write_monthly(out, rows, args.month, project)
        print(f"已生成 {out}（本月 {len(cur)} 条，上月 {len(prev)} 条）")
        return

    if args.day:
        out = args.output or f"日报-{args.day}.xlsx"
        cur = write_daily(out, rows, args.day, project)
        print(f"已生成 {out}（当日作业面 {len(cur)} 条）")
        return

    ap.print_help()


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
