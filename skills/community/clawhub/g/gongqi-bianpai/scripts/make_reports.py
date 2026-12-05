#!/usr/bin/env python3
"""周报 / 月报生成（公司表单版）。

用法：
    python3 make_reports.py 项目配置.json --date 2027-06-15 -o 周月报.xlsx
    python3 make_reports.py 项目配置.json --date 2027-07-01 --kind month

依据：
    周报 F30205 项目每周情况报告表
    月报 F30207 项目经理月度报告（进度部分）
    周计划考核预警 F30216、月度施工计划预警 F30217（黄灯/红灯）
    值班报表由 plan_engine.py 的「日报」页输出（F30204）

原则：
    计划部分自动填，实际完成部分留空供现场填报；不在无数据时编造完成率。
"""

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_engine as pe  # noqa: E402

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

THIN = Side(style="thin", color="BFBFBF")
BD = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD = PatternFill("solid", fgColor="D9E2F3")
SUB = PatternFill("solid", fgColor="F2F2F2")

REASONS = [
    "劳动力不足", "机械设备不到位", "业主材料/设备供应", "自购材料/设备供应",
    "施工工艺及措施", "环境因素（天气/环保/停限工）", "图纸变更/设计",
    "双优化设计", "资金", "质量返工", "安全停工", "其它",
]


def head_row(ws, row, cols, widths=None):
    for i, h in enumerate(cols, 1):
        c = ws.cell(row, i, h)
        c.font = Font(bold=True, size=9)
        c.fill = HEAD
        c.border = BD
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[row].height = 32


def band(ws, row, text, ncol):
    ws.cell(row, 1, text).font = Font(bold=True, size=10)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncol)
    for c in range(1, ncol + 1):
        ws.cell(row, c).fill = SUB
        ws.cell(row, c).border = BD


def week_range(d):
    mon = d - timedelta(days=d.weekday())
    return mon, mon + timedelta(days=6)


def month_range_days(d):
    first = d.replace(day=1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    return first, nxt - timedelta(days=1)


def sel(tasks, cal, a, b):
    out = [t for t in tasks if cal.date(t["es"]) <= b and cal.date(t["ef"]) >= a]
    out.sort(key=lambda t: (t["es"], t["level"] or 9))
    return out


def seg_name(t):
    s = t.get("building") or ""
    if t.get("floor"):
        s = f"{s} {t['floor']}层".strip()
    return s or "全场"


def write_week(wb, cfg, tasks, cal, asof, actual):
    ws = wb.create_sheet("周报")
    mon, sun = week_range(asof)
    ncol = 11
    ws.cell(1, 1, f"{cfg.get('project', '')} 项目每周情况报告").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    ws.cell(2, 1, "表格编号 F30205").font = Font(size=9)
    ws.cell(2, 4, f"报告周期：{mon} ~ {sun}（第{mon.isocalendar()[1]}周）").font = Font(size=9)
    ws.merge_cells(start_row=2, start_column=4, end_row=2, end_column=ncol)

    r = 4
    band(ws, r, "一、本周工作完成情况", ncol)
    r += 1
    ws.cell(r, 1, "1. 上周监理例会提出问题落实情况").font = Font(bold=True, size=9)
    r += 1
    head_row(ws, r, ["序号", "业主/监理提出问题", "", "落实情况", "", "", "备注", "", "", "", ""],
             [6, 26, 10, 26, 10, 10, 16, 8, 8, 8, 8])
    for i in range(4):
        r += 1
        ws.cell(r, 1, i + 1)
        for c in range(1, ncol + 1):
            ws.cell(r, c).border = BD

    r += 2
    ws.cell(r, 1, "2. 各单位施工人员统计总人数：______ 人").font = Font(bold=True, size=9)
    r += 1
    head_row(ws, r, ["分包单位", "管理人员", "作业工人", "合计", "主要作业面", "", "", "", "", "", ""])
    for i in range(4):
        r += 1
        for c in range(1, ncol + 1):
            ws.cell(r, c).border = BD
        ws.cell(r, 1, "【待填】")

    r += 2
    ws.cell(r, 1, "3. 本周完成主要工作量统计").font = Font(bold=True, size=9)
    r += 1
    head_row(ws, r, ["序号", "施工段/楼层", "工作名称", "本周计划", "本周实际", "完成比例",
                     "本月累计", "本月计划", "完成比例", "与计划对比", "存在问题及需协调事项"])
    items = sel(tasks, cal, mon, sun)
    for i, t in enumerate(items, 1):
        r += 1
        vals = [i, seg_name(t), t["name"],
                f"{t['qty']:g}" if t["qty"] else f"{t['dur']:.0f}天",
                "", "", "", "", "", "", ""]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            cell.font = Font(size=9)
            cell.alignment = Alignment(wrap_text=(c in (2, 3)), vertical="center")
    if not items:
        r += 1
        ws.cell(r, 1, "本周无计划任务")
    r += 1
    ws.cell(r, 1, "注：完成比例＝本周实际÷本周计划；与计划对比填「超/平/滞后 X 天」。实际值须现场填报，不得预先填 100%。").font = Font(size=8, color="808080")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)

    r += 2
    ws.cell(r, 1, "4. 材料（设备）进场情况").font = Font(bold=True, size=9)
    r += 1
    head_row(ws, r, ["序号", "单位名称", "材料/设备名称", "型号", "进场数量",
                     "上周计划", "上周实际使用", "本周计划进场", "情况说明", "", ""])
    for i in range(4):
        r += 1
        ws.cell(r, 1, i + 1)
        for c in range(1, ncol + 1):
            ws.cell(r, c).border = BD

    r += 2
    ws.cell(r, 1, "5. 本周管理存在问题分析及改进措施").font = Font(bold=True, size=9)
    r += 1
    head_row(ws, r, ["类别", "施工内容", "", "原因分析", "", "", "改进措施", "", "实施效果", "", ""])
    for cat in ["进度计划管理", "技术质量管理", "安全文明施工", "资金与招采", "外部协调"]:
        r += 1
        ws.cell(r, 1, cat).font = Font(size=9)
        for c in range(1, ncol + 1):
            ws.cell(r, c).border = BD

    r += 2
    band(ws, r, "二、下周进度计划", ncol)
    r += 1
    head_row(ws, r, ["序号", "单位/施工段", "计划施工部位", "计划进度", "工程量",
                     "劳动力", "责任人", "可能存在的问题及需协调解决事项", "", "", ""])
    nmon, nsun = mon + timedelta(days=7), sun + timedelta(days=7)
    nxt = sel(tasks, cal, nmon, nsun)
    for i, t in enumerate(nxt, 1):
        r += 1
        vals = [i, seg_name(t), t["name"], f"{t['dur']:.0f}天",
                f"{t['qty']:g}" if t["qty"] else "", t["crew"] or "", t["resp"], "", "", "", ""]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            cell.font = Font(size=9)
    if not nxt:
        r += 1
        ws.cell(r, 1, "下周无计划任务（或计划已结束）")
    ws.freeze_panes = "A4"
    return ws


def write_month(wb, cfg, tasks, cal, asof, actual):
    ws = wb.create_sheet("月报")
    first, last = month_range_days(asof)
    ncol = 10
    ws.cell(1, 1, f"{cfg.get('project', '')} 项目经理月度报告（进度部分）").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    ws.cell(2, 1, "表格编号 F30207").font = Font(size=9)
    ws.cell(2, 4, f"报告月份：{asof.year}年{asof.month}月").font = Font(size=9)
    ws.merge_cells(start_row=2, start_column=4, end_row=2, end_column=ncol)

    r = 4
    band(ws, r, "一、本月计划完成情况", ncol)
    r += 1
    head_row(ws, r, ["序号", "施工段/楼层", "工作名称", "计划开始", "计划结束",
                     "计划工程量", "实际完成量", "完成率", "偏差(天)", "原因分类"],
             [6, 18, 30, 11, 11, 11, 11, 9, 9, 14])
    items = sel(tasks, cal, first, last)
    for i, t in enumerate(items, 1):
        r += 1
        pct = actual.get(t["id"]) if actual else None
        vals = [i, seg_name(t), t["name"], pe.fmt(cal.date(t["es"])), pe.fmt(cal.date(t["ef"])),
                f"{t['qty']:g}" if t["qty"] else "", "", f"{pct}%" if pct is not None else "", "", ""]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            cell.font = Font(size=9)
    if not items:
        r += 1
        ws.cell(r, 1, "本月无计划任务")

    r += 2
    band(ws, r, "二、未完成原因分析（按公司 11 类口径勾选并填天数）", ncol)
    r += 1
    head_row(ws, r, ["序号", "原因分类", "涉及工作", "影响天数", "责任方", "措施", "", "", "", ""])
    for i, rs in enumerate(REASONS, 1):
        r += 1
        ws.cell(r, 1, i)
        ws.cell(r, 2, rs)
        for c in range(1, 7):
            ws.cell(r, c).border = BD
            ws.cell(r, c).font = Font(size=9)

    r += 2
    band(ws, r, "三、下月进度计划", ncol)
    r += 1
    head_row(ws, r, ["序号", "施工段/楼层", "工作名称", "计划开始", "计划结束", "工程量", "劳动力", "责任人", "验收节点", "备注"])
    nf = (last + timedelta(days=1))
    nl = (nf + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    nxt = sel(tasks, cal, nf, nl)
    for i, t in enumerate(nxt, 1):
        r += 1
        vals = [i, seg_name(t), t["name"], pe.fmt(cal.date(t["es"])), pe.fmt(cal.date(t["ef"])),
                f"{t['qty']:g}" if t["qty"] else "", t["crew"] or "", t["resp"],
                "是" if t["cat"] == "验收" else "", ""]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            cell.font = Font(size=9)
    if not nxt:
        r += 1
        ws.cell(r, 1, "下月无计划任务（或计划已结束）")

    r += 2
    band(ws, r, "四、月度计划预警判定（F30217）", ncol)
    r += 1
    head_row(ws, r, ["统计项", "数值", "判定", "说明", "", "", "", "", "", ""])
    total = len(items)
    done = sum(1 for t in items if actual and actual.get(t["id"], 0) >= 100) if actual else 0
    rows = [
        ("本月计划任务数", total, "", ""),
        ("按期完成数", done if actual else "【待填】", "", ""),
        ("完成率", f"{done / total * 100:.0f}%" if actual and total else "【待填】", "", ""),
        ("预警灯", "【待填】", "□绿 □黄（首次未完成） □红（连续两次）",
         "连续三次未完由工程管理部跟踪监管并通报"),
    ]
    for a, b, c, d in rows:
        r += 1
        for j, v in enumerate([a, b, c, d], 1):
            cell = ws.cell(r, j, v)
            cell.border = BD
            cell.font = Font(size=9)
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=ncol)

    r += 2
    band(ws, r, "五、本月产值（F30224，由商务口填报）", ncol)
    r += 1
    head_row(ws, r, ["计划产值(万元)", "实际产值(万元)", "完成率", "累计计划", "累计实际", "累计完成率", "", "", "", ""])
    r += 1
    for c in range(1, ncol + 1):
        ws.cell(r, c).border = BD
    ws.freeze_panes = "A4"
    return ws


def main():
    ap = argparse.ArgumentParser(description="生成周报/月报（公司表单版）")
    ap.add_argument("config")
    ap.add_argument("--date", default=None, help="报表基准日 YYYY-MM-DD，默认今天")
    ap.add_argument("-o", "--output", default="周月报.xlsx")
    ap.add_argument("--kind", default="both", choices=["both", "week", "month"])
    ap.add_argument("--actual", default=None, help="实际完成 JSON：{任务id: 完成百分比}")
    ap.add_argument("--template", default=None)
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding="utf-8"))
    tasks, cal, _, _, _, _ = pe.prepare(cfg, args.template)

    asof = pe.parse_date(args.date) if args.date else date.today()
    actual = json.load(open(args.actual, encoding="utf-8")) if args.actual else None

    wb = Workbook()
    wb.remove(wb.active)
    if args.kind in ("both", "week"):
        write_week(wb, cfg, tasks, cal, asof, actual)
    if args.kind in ("both", "month"):
        write_month(wb, cfg, tasks, cal, asof, actual)
    wb.save(args.output)
    print(f"已生成 {args.output}（基准日 {asof}）")
    if args.kind in ("both", "week"):
        mon, sun = week_range(asof)
        print(f"  周报：{mon} ~ {sun}，计划任务 {len(sel(tasks, cal, mon, sun))} 项")
    if args.kind in ("both", "month"):
        f, l = month_range_days(asof)
        print(f"  月报：{f} ~ {l}，计划任务 {len(sel(tasks, cal, f, l))} 项")
    if not actual:
        print("  说明：未提供 --actual，实际完成列留空待填，未编造完成率")


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
