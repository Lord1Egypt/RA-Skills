#!/usr/bin/env python3
"""统一任务台账（Task Ledger）——四级计划与专项计划的唯一数据源。

问题背景：
    原来的做法是「每张表各自生成」——总计划、月计划、周计划、日报都从 tasks
    按日期窗切片，日期是对的，但表里只有「序号 1、2、3」，没有任务编号。
    同一件事在总计划是第 87 行、月计划第 12 行、周计划第 5 行，人工对不上，
    机器也回写不了；专项计划更是另起一套偏移量，跟台账没有一对一关系。
    结果是四张表「看着都像」，但改一处不会联动。

本模块的定位：
    台账是唯一主键源。每行有稳定编号 tid（如 E04_1@F7），所有视图、所有专项
    计划行都必须带这个 tid。日期只从台账取，不二次计算；实际值只往台账写。

台账字段：
    tid       任务编号（主键，来自 WBS 模板，全生命周期不变）
    wbs       WBS 编码
    name      工作名称
    building  楼栋
    floor     楼层
    cat       类别（设计/招采/施工准备/实体/验收/移交）
    level     节点级别
    resp      责任岗位
    qty/unit  工程量/单位
    crew      劳动力
    dur       持续天数
    es/ef     最早开始/完成（相对开工日的天数偏移）
    ls/lf     最迟开始/完成
    tf        总时差
    ff        自由时差
    critical  是否关键工作
    ps/pe     计划开始/计划完成（日期，= es/ef 换算，唯一真值）
    as_/ae    实际开始/实际完成（日期，日报回填，空=未填）
    aq        实际完成工程量（回填）
    status    未开始/进行中/已完成/已滞后
    delay     滞后天数（actual 或 asof 对比计划）

用法：
    python3 ledger.py 项目配置.json -o 台账.xlsx
    python3 ledger.py 项目配置.json -o 台账.json --format json
    python3 ledger.py 项目配置.json --asof 2027-03-15      # 按指定日算状态
"""

import argparse
import json
import os
import sys

import plan_engine as pe

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TPL = os.path.join(os.path.dirname(HERE), "assets", "wbs-template-residential.json")

FIELDS = [
    "tid", "wbs", "name", "building", "floor", "cat", "level", "resp",
    "qty", "unit", "crew", "dur",
    "es", "ef", "ls", "lf", "tf", "ff", "critical",
    "ps", "pe", "as_", "ae", "aq", "status", "delay", "note",
]

# 视图口径：什么级别的任务进哪一级计划。这不是"筛选好看"，是手册 3.4.3 的编制深度。
#   master 全量；year 一级+二级；month 到分部/楼层；week 到分项（检验批前一级）；
#   day 只当日作业面。
VIEW_DEPTH = {
    "master": 99,
    "year": 2,
    "month": 3,
    "week": 3,
    "day": 3,
}


def build(cfg, tpl_path=None):
    """从配置构建台账。返回 (rows, cal, tc, issues)。"""
    tpl = pe.load_template(tpl_path or DEFAULT_TPL)
    tasks, cal, tc, tp, issues, nrows = pe.prepare(cfg, tpl_path)
    return rows_from_tasks(tasks, cal), cal, tc, issues


def rows_from_tasks(tasks, cal):
    """tasks（CPM 之后）→ 台账行。所有视图、所有专项计划都从这里取数。"""
    rows = []
    for t in tasks:
        es, ef = t["es"], t["ef"]
        ps = cal.date(es)
        pe_ = cal.date(max(ef - 1e-9, es))
        rows.append({
            "tid": t["id"],
            "wbs": t.get("wbs", ""),
            "name": t.get("name", ""),
            "building": t.get("building") or "",
            "floor": t.get("floor") or "",
            "cat": t.get("cat", ""),
            "level": t.get("level", 9),
            "resp": t.get("resp", ""),
            "qty": t.get("qty"),
            "unit": t.get("unit", ""),
            "prod": t.get("prod"),
            "crew": t.get("crew"),
            "need_crew": t.get("need_crew"),
            "crew_gap": t.get("crew_gap"),
            "dur": t.get("dur", 0),
            "es": es, "ef": ef, "ls": t.get("ls"), "lf": t.get("lf"),
            "tf": t.get("tf"), "ff": t.get("ff"),
            "critical": bool(t.get("critical")),
            "ps": ps.isoformat(), "pe": pe_.isoformat(),
            "as_": "", "ae": "", "aq": None,
            "preds": t.get("preds") or [],
            "status": "未开始", "delay": 0, "note": t.get("note", ""),
        })
    return rows


def refresh_status(rows, asof, cal=None):
    """按 asof 刷新状态与滞后天数。实际值优先，没有实际值就按计划日推断。

    这里只做「该开了没开 / 该完没了」的判定，绝不推断"已完成"——
    没有日报回填就不写完成，避免模板阶段伪造进度。
    """
    a = pe.parse_date(asof) if isinstance(asof, str) else asof
    for r in rows:
        ps, pe_ = _d(r["ps"]), _d(r["pe"])
        as_, ae = _d(r["as_"]) if r["as_"] else None, _d(r["ae"]) if r["ae"] else None
        if ae:
            r["status"] = "已完成"
            r["delay"] = max(0, (ae - pe_).days)
        elif as_:
            r["status"] = "进行中" if a <= pe_ else "已滞后"
            r["delay"] = 0 if a <= pe_ else (a - pe_).days
        elif a > pe_:
            # 没有实际值就不判滞后——"没填报"不等于"滞后"，否则等于伪造进度
            r["status"] = "待核实"
            r["delay"] = None
        elif a >= ps:
            r["status"] = "进行中"
            r["delay"] = 0
        else:
            r["status"] = "未开始"
            r["delay"] = 0
    return rows


def _d(s):
    return pe.parse_date(s) if isinstance(s, str) else s


# ---------------------------------------------------------------- 视图切片
def window(rows, kind, key=None, asof=None, cal=None, depth=99):
    """按视图口径切出台账子集。key 为年份/月份/日期。

    返回 [(row, mark)]，mark 说明该任务在本窗口的角色：
        start   本窗口内开工（含全程在窗口内的）
        finish  窗口前开工、本窗口完成
        span    跨窗口在建
    """
    if kind == "master":
        lo, hi = lo_hi_master(rows)
    elif kind == "year":
        y = int(key)
        lo, hi = pe.parse_date(f"{y}-01-01"), pe.parse_date(f"{y}-12-31")
    elif kind == "month":
        y, m = (int(x) for x in str(key).split("-"))
        lo = pe.parse_date(f"{y}-{m:02d}-01")
        hi = pe.parse_date(f"{y + (m == 12)}-{(m % 12) + 1:02d}-01")
        hi = hi.fromordinal(hi.toordinal() - 1)
    elif kind == "week":
        a = _d(key) if key else _d(asof)
        lo = a.fromordinal(a.toordinal() - a.weekday())
        hi = lo.fromordinal(lo.toordinal() + 6)
    elif kind == "day":
        lo = hi = _d(key) if key else _d(asof)
    else:
        raise ValueError(f"未知视图：{kind}")

    out = []
    for r in rows:
        if r["level"] > depth:
            continue
        ps, pe_ = _d(r["ps"]), _d(r["pe"])
        if ps > hi or pe_ < lo:
            continue
        if ps >= lo and pe_ <= hi:
            mark = "full"           # 全在窗口内
        elif ps >= lo:
            mark = "start"          # 窗口内开工、跨出窗口
        elif pe_ <= hi:
            mark = "finish"         # 窗口前开工、窗口内完成
        else:
            mark = "span"           # 全程跨窗口
        out.append((r, mark))
    out.sort(key=lambda x: (_sortkey(x[0]), _d(x[0]["ps"])))
    return out


def _sortkey(r):
    code = str(r.get("wbs") or "0")
    try:
        return tuple(int(x) if x.isdigit() else 0 for x in code.split("."))
    except Exception:
        return (0,)


def lo_hi_master(rows):
    lo = min(_d(r["ps"]) for r in rows)
    hi = max(_d(r["pe"]) for r in rows)
    return lo, hi


MARK_TXT = {"full": "本窗口内完成", "start": "本窗口开工", "finish": "本窗口完成", "span": "跨窗口在建"}


# ---------------------------------------------------------------- 输出
def write_json(rows, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    return len(rows)


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


LEDGER_COLS = ["任务编号", "WBS", "工作名称", "楼栋", "楼层", "类别", "责任岗位",
               "工程量", "单位", "班组(人)", "紧前工作",
               "计划开始", "计划完成", "持续(天)", "总时差", "关键",
               "实际开始", "实际完成", "状态", "滞后(天)"]
LEDGER_WIDTH = [14, 8, 34, 8, 6, 9, 12, 10, 6, 8, 26, 11, 11, 8, 7, 6, 11, 11, 9, 8]


def pred_txt(r):
    """紧前工作写成"E04_1@F6 FS"这样，现场翻台账才知道为什么排这天。
    时距为 0 不写，非 0 写成 FS+5 / SS-3。"""
    out = []
    for pid, typ, lag in r.get("preds") or []:
        s = f"{pid} {typ}"
        if lag:
            s += f"{lag:+g}"
        out.append(s)
    return "；".join(out)


def ledger_values(r):
    qty = r.get("qty")
    return [r["tid"], r["wbs"], r["name"], r["building"], r["floor"], r["cat"],
            r["resp"],
            f"{qty:g}" if isinstance(qty, (int, float)) else "",
            r.get("unit") or "",
            f"{r['crew']:g}" if isinstance(r.get("crew"), (int, float)) else "",
            pred_txt(r),
            r["ps"], r["pe"], f"{r['dur']:g}",
            "" if r["tf"] is None else f"{r['tf']:g}",
            "★" if r["critical"] else "",
            r["as_"], r["ae"], r["status"], r["delay"] or ""]


def write_xlsx(rows, path, asof=None):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="9E9E9E")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    wb = Workbook()
    ws = wb.active
    ws.title = "任务台账"

    n = len(LEDGER_COLS)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
    c = ws.cell(1, 1, "任务台账（四级计划与专项计划主数据）")
    c.font = Font(name="黑体", size=13, bold=True)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 26
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n)
    c = ws.cell(2, 1, f"共 {len(rows)} 条任务｜状态基准日 {asof or '—'}｜"
                      f"本表为唯一数据源，改动只在此处改，其余表派生")
    c.font = Font(name="宋体", size=9, color="C00000")

    for j, h in enumerate(LEDGER_COLS, 1):
        cell = ws.cell(3, j, h)
        cell.font = Font(name="黑体", size=9, bold=True)
        cell.fill = PatternFill("solid", fgColor="D9E2F3")
        cell.border = bd
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[3].height = 28

    for i, r in enumerate(rows, 4):
        for j, v in enumerate(ledger_values(r), 1):
            cell = ws.cell(i, j, v)
            cell.font = Font(name="宋体", size=9)
            cell.border = bd
            cell.alignment = Alignment(horizontal="left" if j in (3, 7) else "center",
                                       vertical="center", wrap_text=(j == 3))
        if r["status"] == "已滞后":
            for j in range(1, n + 1):
                ws.cell(i, j).fill = PatternFill("solid", fgColor="FFC7CE")
        elif r["status"] == "待核实":
            for j in range(1, n + 1):
                ws.cell(i, j).fill = PatternFill("solid", fgColor="FFF2CC")

    for j, w in enumerate(LEDGER_WIDTH, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "D4"
    # 346 行的表不给筛选，等于让人用眼睛找行——台账是拿来查的，不是拿来看的
    ws.auto_filter.ref = f"A3:{get_column_letter(n)}{3 + len(rows)}"
    pe.print_setup(ws, title_row=True, paper="A3", orient="landscape", margin=0.5)

    # 联动索引页：每个视图各收录哪些任务编号，用来证明"没有漏项、没有孤儿"
    ws2 = wb.create_sheet("联动索引")
    ws2.cell(1, 1, "视图 → 任务编号 收录索引（对账用）").font = Font(bold=True, size=12)
    ws2.cell(3, 1, "视图").font = Font(bold=True, size=9)
    ws2.cell(3, 2, "收录条数").font = Font(bold=True, size=9)
    ws2.cell(3, 3, "任务编号清单").font = Font(bold=True, size=9)
    ws2.column_dimensions["A"].width = 16
    ws2.column_dimensions["B"].width = 10
    ws2.column_dimensions["C"].width = 120
    pe.print_setup(ws2, title_row=3, paper="A3", orient="landscape", margin=0.5)
    rr = 4
    for kind in ("master", "year", "month", "week", "day"):
        try:
            if kind == "master":
                sel = window(rows, "master", depth=VIEW_DEPTH[kind])
            elif kind == "year":
                sel = window(rows, "year", _d(asof).year if asof else _d(rows[0]["ps"]).year,
                             depth=VIEW_DEPTH[kind])
            elif kind == "month":
                a = _d(asof) if asof else _d(rows[0]["ps"])
                sel = window(rows, "month", f"{a.year}-{a.month:02d}", depth=VIEW_DEPTH[kind])
            elif kind == "week":
                sel = window(rows, "week", asof, depth=VIEW_DEPTH[kind])
            else:
                sel = window(rows, "day", asof, depth=VIEW_DEPTH[kind])
        except Exception as ex:
            ws2.cell(rr, 1, kind)
            ws2.cell(rr, 2, f"（{ex}）")
            rr += 1
            continue
        ws2.cell(rr, 1, {"master": "总进度计划", "year": "年度计划", "month": "月度计划",
                         "week": "周计划", "day": "日报"}[kind])
        ws2.cell(rr, 2, len(sel))
        ws2.cell(rr, 3, "、".join(x[0]["tid"] for x in sel))
        ws2.cell(rr, 3).alignment = Alignment(wrap_text=True, vertical="top")
        ws2.row_dimensions[rr].height = max(20, 16 * (len(sel) // 8 + 1))
        rr += 1

    labor_sheet(wb, rows, bd)

    wb.save(path)
    return len(rows)

def labor_sheet(wb, rows, bd):
    """劳动力校核页：把「量、人、工期」摆在一起，按工效反算该配多少人。

    这是《劳动力配置》§三 的校验式落地：
        所需人数 = 工程量 ÷ (单人日工效 × 计划工期 × 0.9)
    只校核「有工程量 + 有工效 + 有工期」的任务；无量的一律进"未校核"，
    不拿默认人数凑，否则等于自己给自己发合格证。
    """
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    ws = wb.create_sheet("劳动力校核")
    cols = ["任务编号", "工作名称", "楼栋", "工程量", "单位", "计划工期(天)",
            "现有班组", "按工效需班组", "差值(人)", "结论"]
    width = [14, 30, 8, 10, 6, 12, 10, 13, 10, 24]

    # 仅日期编制（未配置工程量）时，这一页没有意义。写清"本次不校核"，
    # 不摆一页"未校核 356 条"吓人——那是编制深度决定的，不是数据缺陷。
    if not any(r.get("need_crew") is not None for r in rows):
        ws.cell(1, 1, "劳动力校核：本次按「仅日期」编制，未配置工程量，故不做校核").font = Font(
            name="黑体", size=12, bold=True)
        ws.cell(3, 1, "要出劳动力校核，需先给工程量（图纸识图或商务清单），"
                      "再把 prod（综合工效）与 crew（班组人数）配齐。").font = Font(
            size=9, color="C00000")
        ws.column_dimensions["A"].width = 90
        pe.print_setup(ws, title_row=1, paper="A4", orient="landscape")
        return 0, 0, 0

    n = len(cols)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
    c = ws.cell(1, 1, "劳动力校核（工程量 ÷ 工效 × 工期 反算人数）")
    c.font = Font(name="黑体", size=13, bold=True)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 26
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n)
    c = ws.cell(2, 1, "口径：所需人数 = 工程量 ÷ (工效 × 计划工期 × 0.9)；工效取《劳动力配置》"
                      "参考值，须按项目实测修正；班组人数为计划假设值，非投标承诺")
    c.font = Font(name="宋体", size=9, color="C00000")

    for j, h in enumerate(cols, 1):
        cell = ws.cell(3, j, h)
        cell.font = Font(name="黑体", size=9, bold=True)
        cell.fill = PatternFill("solid", fgColor="D9E2F3")
        cell.border = bd
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    checked = [r for r in rows if r.get("need_crew") is not None and r.get("crew")]
    checked.sort(key=lambda r: (r.get("crew_gap") if r.get("crew_gap") is not None else 0))
    short = over = match = 0
    i = 3
    for r in checked:
        i += 1
        gap = r["crew_gap"]
        ratio = gap / r["need_crew"] if r["need_crew"] else 0
        if ratio < -0.2:
            verdict, color = "人数不足，需加人或顺延", "FFC7CE"
            short += 1
        elif ratio > 0.2:
            verdict, color = "配置偏多，有压缩空间", "DDEBF7"
            over += 1
        else:
            verdict, color = "匹配", None
            match += 1
        vals = [r["tid"], r["name"], r.get("building") or "",
                f"{r['qty']:g}" if isinstance(r.get("qty"), (int, float)) else "",
                r.get("unit") or "", f"{r['dur']:g}",
                f"{r['crew']:g}", f"{r['need_crew']:g}", f"{gap:+g}", verdict]
        for j, v in enumerate(vals, 1):
            cell = ws.cell(i, j, v)
            cell.font = Font(name="宋体", size=9)
            cell.border = bd
            cell.alignment = Alignment(horizontal="left" if j == 2 else "center",
                                       vertical="center", wrap_text=(j == 2))
            if color and j == 10:
                cell.fill = PatternFill("solid", fgColor=color)

    i += 2
    total = len(rows)
    checked_ids = {r["tid"] for r in checked}
    rest = [r for r in rows if r["tid"] not in checked_ids]
    # 未校核不都是缺陷：设计/招采/准备/验收/移交本就没有工程量；
    # 机械台班产能也不适用人工校核；只有"实体类且无量"才是真缺口。
    mgmt = [r for r in rest if r.get("cat") in ("设计", "招采", "施工准备", "验收", "移交")]
    mech = [r for r in rest if r.get("cat") not in ("设计", "招采", "施工准备", "验收", "移交")
            and r.get("qty") and not r.get("need_crew")]
    gap = [r for r in rest if r.get("cat") not in ("设计", "招采", "施工准备", "验收", "移交")
           and not r.get("qty") and not r.get("unit")]   # 计项工作（unit=项）不算缺量
    ws.cell(i, 1, f"共 {total} 条｜已校核 {len(checked)} 条；未校核 {len(rest)} 条中："
                  f"管理类无量的 {len(mgmt)} 条（合理豁免）、机械台班产能 {len(mech)} 条（不适用人工校核）、"
                  f"实体缺量 {len(gap)} 条（须补）").font = Font(size=10, bold=True)
    i += 1
    ws.cell(i, 1, f"人数不足 {short} 条｜配置偏多 {over} 条｜匹配 {match} 条").font = Font(size=10)
    if checked and match == 0:
        # 全表无一匹配，八成不是"人都配错了"，而是工效与班组口径不同源：
        # prod 多为单工种理论工效或机械台班，crew 是综合班组人数。
        i += 1
        ws.cell(i, 1, "⚠ 覆盖到的任务无一匹配——高度提示工效口径与班组口径不同源"
                      "（prod 可能为单工种理论值/机械台班，crew 为综合班组人数）。"
                      "本页结论仅用于定位，不可直接据此增减人。").font = Font(size=9, color="C00000")
    i += 1
    ws.cell(i, 1, "说明：管理类任务本就没有工程量，不校核不算缺口；实体缺量的必须补量，"
                  "否则无法判断其人力是否够——这是待补清单，不是通过清单。").font = Font(
        size=9, color="C00000")

    for j, w in enumerate(width, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "C4"
    ws.auto_filter.ref = f"A3:{get_column_letter(n)}{3 + len(checked)}"
    pe.print_setup(ws, title_row=True, paper="A3", orient="landscape", margin=0.5)
    return short, over, match


def main():
    ap = argparse.ArgumentParser(description="构建/导出任务台账")
    ap.add_argument("config")
    ap.add_argument("-o", "--output", default="任务台账")
    ap.add_argument("-d", "--dir", default=None)
    ap.add_argument("--asof", default=None)
    ap.add_argument("--format", default="xlsx,json")
    ap.add_argument("--actual", default=None, help="实际完成回填表（json/csv，见 writeback 说明）")
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding="utf-8"))
    rows, cal, tc, issues = build(cfg)
    asof = args.asof or cfg.get("asof") or cfg.get("start_date")

    if args.actual:
        apply_actual(rows, args.actual)

    refresh_status(rows, asof)
    outdir = args.dir or "."
    os.makedirs(outdir, exist_ok=True)
    fmts = [x.strip() for x in args.format.split(",")]
    # -o 已经写全扩展名时不再追加一层：原来 -o x.json 会生成 x.json.json
    stem = args.output
    for ext in (".json", ".xlsx", ".docx", ".csv"):
        if stem.lower().endswith(ext):
            stem = stem[:-len(ext)]
            break
    if "json" in fmts:
        p = os.path.join(outdir, f"{stem}.json")
        write_json(rows, p)
        print(f"已生成 {p}（{len(rows)} 条）")
    if "xlsx" in fmts:
        p = os.path.join(outdir, f"{stem}.xlsx")
        write_xlsx(rows, p, asof)
        print(f"已生成 {p}（{len(rows)} 条）")

    late = [r for r in rows if r["status"] == "已滞后"]
    pend = [r for r in rows if r["status"] == "待核实"]
    print(f"工期：计算 {tc:.0f} 天｜关键工作 {sum(1 for r in rows if r['critical'])} 条"
          f"｜已滞后（有实际值支撑）{len(late)} 条｜待核实（计划日已过、未填实际）{len(pend)} 条")
    for r in late[:10]:
        print(f"  滞后 {r['delay']:>3} 天  {r['tid']:<12}{r['name']}")
    for s in issues:
        print("  ! " + s)


def apply_actual(rows, path):
    """把实际值回填到台账。只认 tid 精确匹配，不按名称模糊匹配——
    名称会随楼层/栋号重复，模糊匹配必错。"""
    if path.endswith(".json"):
        data = json.load(open(path, encoding="utf-8"))
    else:
        import csv
        with open(path, encoding="utf-8-sig") as f:
            data = list(csv.DictReader(f))
    by = {r["tid"]: r for r in rows}
    hit = miss = 0
    for d in data:
        tid = d.get("tid") or d.get("任务编号")
        if tid in by:
            hit += 1
            r = by[tid]
            r["as_"] = d.get("as_") or d.get("实际开始") or r["as_"]
            r["ae"] = d.get("ae") or d.get("实际完成") or r["ae"]
            aq = d.get("aq") or d.get("实际工程量")
            if aq not in (None, ""):
                try:
                    r["aq"] = float(aq)
                except ValueError:
                    pass
        else:
            miss += 1
    print(f"回填：命中 {hit} 条，未匹配 {miss} 条（未匹配的编号不在台账，需核对）")
    return hit, miss


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
