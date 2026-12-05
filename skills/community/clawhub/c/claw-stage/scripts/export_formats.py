# -*- coding: utf-8 -*-
"""工期计划多格式导出：Word（横道图 / 数据表）、MS Project（MSPDI .xml）、CSV、Excel。

用法：
    python3 export_formats.py 配置.json -o 输出目录 --format all
    python3 export_formats.py 配置.json -o 横道图.docx --format docx --level master
    python3 export_formats.py 配置.json -o 计划.xml  --format mspdi [--detail]

设计要点：
  * 所有格式共用同一份 CPM 计算结果（plan_engine），不各自算日期，避免格式之间打架。
  * Word 表格用自研 OOXML 写出（docx_writer.py），不依赖 python-docx。
  * MS Project 用 MSPDI（.xml）交换格式，Project 打开后可另存为 .mpp；本机无法直接写二进制 .mpp。
"""
import argparse
import csv
import json
import os
import subprocess
import sys
from datetime import date, timedelta
from xml.sax.saxutils import escape as xesc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import plan_engine as pe  # noqa: E402
from docx_writer import Docx  # noqa: E402

LV = {"master": "总进度计划", "year": "年度进度计划", "month": "月度进度计划", "week": "周进度计划"}

CRIT = "C00000"
NORM = "4472C4"
HEAD = "D9E2F3"
BAND = "F2F2F2"

CN_NUM = "一二三四五六七八九十"


# ---------------------------------------------------------------- 上下文

def load_context(cfg_path, tpl_path=None, asof=None):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    tpl_path = tpl_path or os.path.join(ROOT, "assets", "wbs-template-residential.json")
    tpl = pe.load_template(tpl_path)
    start = pe.parse_date(cfg["start_date"])
    cal = pe.Cal(start, cfg.get("holidays"), cfg.get("rest_weekdays"))
    tasks, cal, tc, tp, issues, nrows = pe.prepare(cfg, tpl_path)
    req = float(cfg["contract_days"]) if cfg.get("contract_days") else None
    cpath = pe.critical_path(tasks)
    folded = pe.fold_tasks(tasks)
    for t in tasks:
        t["s"] = cal.date(t["es"])
        t["e"] = cal.date(t["ef"] - 1e-9)
    for t in folded:
        t["s"] = cal.date(t["es"])
        t["e"] = cal.date(t["ef"] - 1e-9)
    return {
        "cfg": cfg, "tpl": tpl, "cal": cal, "tasks": tasks, "folded": folded, "nrows": nrows,
        "tc": tc, "tp": tp, "issues": issues, "cpath": cpath, "asof": asof or start,
        "start": start, "tpl_path": tpl_path,
    }


def chapter_map(tpl):
    return tpl.get("chapters") or {}


def chap_of(t):
    code = str(t.get("wbs") or "0")
    return code.split(".")[0]


def _wbs_key(t):
    """WBS 数字序（3.2 排在 3.10 之前）；同 WBS 时按楼栋/任务编号。"""
    code = str(t.get("wbs") or "0")
    parts = tuple(int(x) if x.isdigit() else 0 for x in code.split("."))
    return (parts, str(t.get("id", "")))


def grouped(tasks, tpl):
    """按章节分组，章内按 WBS 排序，返回 [(章节号, 章节名, [任务...])]。"""
    chs = chapter_map(tpl)
    out, order = {}, []
    for t in sorted(tasks, key=_wbs_key):
        c = chap_of(t)
        if c not in out:
            out[c] = []
            order.append(c)
        out[c].append(t)
    order.sort(key=lambda c: (0, int(c)) if c.isdigit() else (1, 0))
    return [(c, chs.get(c) or out[c][0].get("cat") or "其他", out[c]) for c in order]


def period_axis(ctx, level, year=None, month=None):
    """返回 (periods, label_fn, index_fn, axis_title)。"""
    cal, tc = ctx["cal"], ctx["tc"]
    if level == "master":
        # 时间轴到实际完工日，不是 cal.date(tc)（那是排外终点，会多一个月）
        ps = pe.month_range(cal.date(0), pe.finish_date(ctx["tasks"], cal))
        return ps, lambda p: p[2:], _month_idx(ps), "时间轴（月）"
    if level == "year":
        y = year or ctx["asof"].year
        ps = [f"{y}-{m:02d}" for m in range(1, 13)]
        return ps, lambda p: f"{int(p[5:])}月", _month_idx(ps), f"{y} 年（月）"
    if level == "month":
        y = year or ctx["asof"].year
        m = month or ctx["asof"].month
        d0 = date(y, m, 1)
        d1 = (date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1))
        ps = [d0 + timedelta(days=i) for i in range((d1 - d0).days + 1)]
        return ps, lambda p: str(p.day), _day_idx(d0), f"{y} 年 {m} 月（日）"
    # week
    a0 = ctx["asof"] - timedelta(days=ctx["asof"].weekday())
    ps = [a0 + timedelta(days=i) for i in range(7)]
    return ps, lambda p: f"{p.month}/{p.day}", _day_idx(a0), "本周（日）"


def _month_idx(ps):
    idx = {p: i for i, p in enumerate(ps)}

    def f(d):
        k = pe.month_key(d)
        if k in idx:
            return idx[k]
        return 0 if k < ps[0] else len(ps) - 1
    return f


def _day_idx(d0):
    def f(d):
        return max(0, min((d - d0).days, 10 ** 6))
    return f


def pick_tasks(ctx, level, year=None, month=None):
    """按层级选任务集合：总/年计划用分部级，月/周计划用楼层级。"""
    if level in ("master", "year"):
        base = ctx["folded"]
    else:
        base = ctx["tasks"]
    if level == "master":
        return base
    if level == "year":
        y = year or ctx["asof"].year
        return [t for t in base if t["s"].year <= y and t["e"].year >= y]
    if level == "month":
        y, m = year or ctx["asof"].year, month or ctx["asof"].month
        d0 = date(y, m, 1)
        d1 = date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1)
        return [t for t in base if t["s"] <= d1 and t["e"] >= d0]
    a0 = ctx["asof"] - timedelta(days=ctx["asof"].weekday())
    a1 = a0 + timedelta(days=6)
    return [t for t in base if t["s"] <= a1 and t["e"] >= a0]


# ---------------------------------------------------------------- 通用信息

def project_title(ctx):
    return ctx["cfg"].get("project", "项目")


def subline(ctx):
    return (f"开工 {pe.fmt(ctx['start'])}　计算工期 {ctx['tc']:.0f} 天　"
            f"合同工期 {ctx['cfg'].get('contract_days', '-')} 天　"
            f"计划竣工 {pe.fmt(ctx['cal'].date(ctx['tc']))}")


def notes(ctx, level):
    cal = ctx["cal"]
    hol = ctx["cfg"].get("holidays") or []
    rest = ctx["cfg"].get("rest_weekdays") or []
    wk = "每周单休（周日）" if rest else "按连续施工（无固定休息日）排定"
    lines = [
        f"1. 工期单位为工作日；{wk}，已扣除停工期"
        + (f"（{'；'.join(f'{a} 至 {b}' for a, b in hol)}）" if hol else "。"),
        "2. 红色为关键工作，蓝色为非关键工作；关键工作总时差为 0，任一延误直接影响竣工日期。",
        "3. 起止日期为该工作的最早开始、最早完成日期，未考虑资源均衡与现场工作面移交顺延。",
    ]
    if level in ("master", "year"):
        lines.append("4. 总（年）进度计划编制到分部工程；月、周计划另行细化到楼层与分项。")
    else:
        lines.append("4. 本表为楼层级细化计划，与总进度计划的分部口径对应。")
    return lines


# ---------------------------------------------------------------- Word 横道图

def gantt_data(ctx, level, year=None, month=None, page="A3"):
    """构建横道图的行数据：返回 (rows, widths, npd, periods, nrow)。

    与 Word 输出解耦，便于生成 HTML 预览复核版式，也可被其他导出器复用。
    """
    tasks = pick_tasks(ctx, level, year, month)
    periods, plabel, pidx, axis = period_axis(ctx, level, year, month)
    fixed = [1.1, 7.0, 1.3, 2.1, 2.1, 3.4]      # 末列为备注（本机样张必备列）
    npd = max(len(periods), 1)
    left = 39.2 if page == "A3" else 27.0
    bar_w = max(0.55, (left - sum(fixed)) / npd)
    widths = fixed + [bar_w] * npd

    rows = [["序号", "工作（分部）名称", "工期\n(天)", "计划\n开始", "计划\n结束", "备注",
             {"t": axis, "span": npd, "f": HEAD, "b": True}]]
    rows.append([{"t": "", "vmerge": "cont"}] * 6 + [plabel(p) for p in periods])

    ncol, no = 6 + npd, 0
    for c, cname, items in grouped(tasks, ctx["tpl"]):
        mark = CN_NUM[int(c) - 1] if c.isdigit() and 1 <= int(c) <= 10 else c
        rows.append([{"t": f"{mark}、{cname}", "span": ncol, "f": BAND, "b": True, "a": "left"}])
        for t in items:
            no += 1
            si, ei = pidx(t["s"]), pidx(t["e"])
            if ei < si:
                si, ei = ei, si
            lv = t.get("level") or 0
            mark = "◆" if lv == 1 else ("◇" if lv == 2 else "")
            nmcell = {"t": (mark + " " + t["name"]).strip(), "a": "left"}
            if lv == 1:
                nmcell.update({"b": True, "c": "C00000"})
            elif lv == 2:
                nmcell.update({"b": True, "c": "1F4E79"})
            cells = [str(no), nmcell, f"{t['dur']:.0f}", pe.fmt(t["s"]), pe.fmt(t["e"]),
                     t.get("note") or ""]
            cells += [{"t": "", "f": CRIT if t["critical"] else NORM} if si <= i <= ei else ""
                      for i in range(npd)]
            rows.append(cells)
    return rows, widths, npd, periods, no


def docx_gantt(ctx, level, out, year=None, month=None, page="A3"):
    rows, widths, npd, periods, nrow = gantt_data(ctx, level, year, month, page)
    d = Docx(page=page, orient="landscape")
    names = {"master": "总进度计划", "year": "年度进度计划",
             "month": "月度施工进度计划", "week": "周施工进度计划"}
    d.title(f"{project_title(ctx)} {names[level]}（横道图）", sub=subline(ctx))
    d.table(rows, widths, font_pt=7.5, header_rows=2, row_h_cm=0.52,
            aligns=["center", "left", "center", "center", "center", "left"])
    legend(d)
    d.para("关键线路：" + " → ".join(pe.compress_path(ctx["cpath"])),
           size=8, bold=True, color=CRIT, space_before=2, space_after=1)
    d.para("节点级别：◆一级（加粗红字）＝十大分部/分部招采/施工图设计/验收/合同节点；"
           "◇二级（加粗深蓝）＝子分部/子分部分包与大型设备招采/深化设计/前期手续与机械安拆；"
           "无色＝非节点工作。定级依据 施工管理手册 2024 版 手册 3.4.3.2。",
           size=7.5, color="404040", space_after=3)
    for ln in notes(ctx, level):
        d.para(ln, size=7.5, color="404040")
    sign_block(d)
    d.save(out)
    return nrow, len(periods)


def legend(d):
    rows = [[{"t": "图例", "f": HEAD, "b": True},
             {"t": "关键工作", "f": CRIT, "c": "FFFFFF", "b": True},
             {"t": "非关键工作", "f": NORM, "c": "FFFFFF", "b": True},
             {"t": "停工／节假日", "f": "FFFFFF", "b": False},
             {"t": "空白＝未安排", "f": "FFFFFF", "b": False}]]
    d.table(rows, [1.6, 3.2, 3.2, 3.2, 3.4], font_pt=7.5, header_rows=0,
            row_h_cm=0.45, stretch=False)


def sign_block(d):
    d.para("", size=6, space_after=2)
    rows = [["编制", "", "审核", "", "批准", "", "日期", ""]]
    d.table(rows, [1.6, 3.4, 1.6, 3.4, 1.6, 3.4, 1.6, 3.4],
            font_pt=8, header_rows=0, row_h_cm=0.8,
            aligns=["center", "left", "center", "left", "center", "left", "center", "left"])


# ---------------------------------------------------------------- Word 手册表单式

FORM_HEAD = "项目管理表格"
FORM_NO = "F30111"


def docx_form(ctx, level, out, year=None, month=None, page="A3"):
    """按公司手册表单版式输出（对标本机《施工管理手册》F30111／F30218 表单）。

    版式要点：三行表头——「中国建筑 项目管理表格」通栏、项目名称／表格编号／
    共 X 页 第 X 页、列标题；数据按 WBS 章节分组；表下注 + 编制／审核／批准签名。
    """
    cfg = ctx["cfg"]
    tasks = pick_tasks(ctx, level, year, month)
    d = Docx(page=page, orient="landscape")
    names = {"master": "施工总进度计划", "year": "年度进度计划",
             "month": "月度进度计划", "week": "周进度计划"}
    ncol = 8
    rows = [
        [{"t": FORM_HEAD, "span": ncol, "b": True, "a": "center", "c": "F2F2F2"}],
        ["项目名称", {"t": cfg.get("project", ""), "span": 2},
         "表格编号", {"t": FORM_NO, "span": 2},
         {"t": f"共　页　　第 1 页", "span": 2}],
        ["序号", "节点级别", "工作（分部）名称", "计划开始", "计划完成",
         "工期\n(天)", "责任单位/人", "备注"],
    ]
    no = 0
    for c, cname, items in grouped(tasks, ctx["tpl"]):
        mark = CN_NUM[int(c) - 1] if c.isdigit() and 1 <= int(c) <= 10 else c
        rows.append([{"t": f"{mark}、{cname}", "span": ncol, "f": BAND, "b": True, "a": "left"}])
        for t in items:
            no += 1
            lv = {1: "一级", 2: "二级", 3: "三级"}.get(t["level"], "")
            cat = t.get("cat", "")
            rows.append([
                str(no), f"{lv}（{cat}）" if cat else lv, t["name"],
                pe.fmt(t["s"]), pe.fmt(t["e"]), f"{t['dur']:.0f}",
                t.get("resp", ""), t.get("note") or "",
            ])

    d.para(f"{cfg.get('project', '')}　{names[level]}", size=15, bold=True, align="center",
           space_after=4)
    d.para(f"开工日期：{cfg.get('start_date', '')}　　合同工期：{cfg.get('contract_days', '')} 天　　"
           f"计算工期：{ctx['tc']:.0f} 天", size=9, align="center", space_after=6)
    d.table(rows, [1.0, 2.2, 9.8, 2.3, 2.3, 1.5, 3.4, 3.2],
            font_pt=8, header_rows=3, row_h_cm=0.55,
            aligns=["center", "center", "left", "center", "center", "center", "left", "left"])
    d.para("注：节点级别按《施工管理手册》3.4.3.2 三级节点划分填写；"
           "一级节点为建筑十大分部及合同约定节点，二级为子分部及深化设计、手续办理，"
           "三级为其余节点（关键工序控制点、深化设计、机房与人防门移交等）。",
           size=7.5, color="404040", space_before=3)

    # 三级节点不单占甘特行，但手册要求总计划"体现"三级节点，故附表列全
    three = [x for x in (ctx.get("nrows") or []) if x["level"] == 3]
    if three:
        d.para("附表：三级节点（与上表对应工作同步，改计划即改节点）", size=9, bold=True,
               space_before=6, space_after=2)
        trows = [["序号", "节点名称", "计划分类", "节点日期", "对应工作编号", "责任岗位"]]
        for i, x in enumerate(three, 1):
            trows.append([str(i), x["name"], x["cat"], x["date"] or "【待补充】",
                          x["tid"], x["resp"]])
        d.table(trows, [1.0, 9.0, 2.2, 2.6, 4.0, 3.6], font_pt=7.5, header_rows=1,
                row_h_cm=0.5, aligns=["center", "left", "center", "center", "center", "left"])
    for ln in notes(ctx, level):
        d.para(ln, size=7.5, color="404040")
    sign_block(d)
    d.save(out)
    return no


# ---------------------------------------------------------------- Word 数据表

def docx_table(ctx, level, out, year=None, month=None, page="A3"):
    tasks = pick_tasks(ctx, level, year, month)
    d = Docx(page=page, orient="landscape")
    names = {"master": "总进度计划表", "year": "年度进度计划表",
             "month": "月度施工进度计划表", "week": "周施工进度计划表"}
    d.title(f"{project_title(ctx)} {names[level]}", sub=subline(ctx))

    rows = [["序号", "WBS", "工作（分部）名称", "类别", "节点\n级别", "工期\n(天)",
             "紧前\n工序", "计划开始", "计划完成", "总时差\n(天)", "关键", "责任单位/人"]]
    groups = grouped(tasks, ctx["tpl"])
    no_map, no = {}, 0
    for _, _, items in groups:
        for t in items:
            no += 1
            no_map[t["id"]] = no
    for c, cname, items in groups:
        mark = CN_NUM[int(c) - 1] if c.isdigit() and 1 <= int(c) <= 10 else c
        rows.append([{"t": f"{mark}、{cname}", "span": 12, "f": BAND, "b": True, "a": "left"}])
        for t in items:
            links = []
            for pid, typ, lag in t["preds"]:
                s = str(no_map.get(pid, pid))
                if typ != "FS" or lag:
                    s += f"{typ}{('+' + str(lag)) if lag else ''}"
                links.append(s)
            rows.append([
                str(no_map[t["id"]]), t.get("wbs", ""), t["name"], t.get("cat", ""),
                ("一级" if t["level"] == 1 else "二级" if t["level"] == 2 else "三级" if t["level"] == 3 else ""),
                f"{t['dur']:.0f}", "、".join(links) or "—", pe.fmt(t["s"]), pe.fmt(t["e"]),
                f"{t['tf']:.0f}", "★" if t["critical"] else "",
                t.get("resp", ""),
            ])
    d.table(rows, [1.1, 1.5, 11.0, 1.9, 1.4, 1.4, 2.4, 2.4, 2.4, 1.6, 1.1, 4.2],
            font_pt=8, header_rows=1, row_h_cm=0.6,
            aligns=["center", "center", "left", "center", "center", "center", "center",
                    "center", "center", "center", "center", "left"])
    d.para("注：紧前工序栏填本表序号，FS 省略不注，SS+20 表示开始—开始搭接 20 天；"
           "总时差为 0 即关键工作。", size=7.5, color="404040", space_before=2)
    for ln in notes(ctx, level):
        d.para(ln, size=7.5, color="404040")
    sign_block(d)
    d.save(out)
    return no


# ---------------------------------------------------------------- MS Project（MSPDI）

def _iso(d, t):
    return f"{d.isoformat()}T{t}"


def _dur_txt(days):
    h = max(0.0, float(days)) * 8
    return "PT%.0fH0M0S" % h


def _time_of(frac, end=False):
    """把 0~1 的小数天换成工作时刻（8:00-12:00 / 13:00-17:00 两段制）。

    半日工期的任务（如标准层 3.5 天）必须精确到小时，否则 Project 重算时会
    每层错 4 小时，逐层累积成整天的偏差。
    """
    if end and frac <= 1e-6:
        return "17:00:00"
    h = 8.0 * frac
    if h >= 8 - 1e-6:
        return "17:00:00"
    if 4 - 1e-6 <= h <= 4 + 1e-6:
        return "12:00:00"
    if 3.5 - 1e-6 <= h <= 4.5 + 1e-6:          # 午休段统一落到 13:00 后
        return "13:00:00"
    total = 8 * 60 + int(round(h * 60))
    return f"{total // 60:02d}:{total % 60:02d}:00"


def _span(cal, es, dur):
    """由开始偏移量与工期推出 (开始日期, 开始时刻, 结束日期, 结束时刻)。"""
    s_day, s_frac = int(es // 1), es - int(es // 1)
    fo = es + dur
    f_day, f_frac = int(fo // 1), fo - int(fo // 1)
    if f_frac <= 1e-6:                          # 整天收尾：落在前一天 17:00
        f_day, f_frac = f_day - 1, 0.0
        f_time = "17:00:00"
    else:
        f_time = _time_of(f_frac, end=True)
    return cal.date(s_day), _time_of(s_frac), cal.date(max(0, f_day)), f_time


def mspdi(ctx, out, detail=False):
    """写 MSPDI（Microsoft Project XML）。Project 2010+ 可直接打开，另存为 .mpp。"""
    cfg, cal = ctx["cfg"], ctx["cal"]
    tasks = ctx["tasks"] if detail else ctx["folded"]

    # 两级大纲：章节汇总 + 任务。叶子先分配 UID，汇总行紧随其后不参与前置关系。
    nodes, uid = [], 1
    for c, cname, items in grouped(tasks, ctx["tpl"]):
        nodes.append({"uid": uid, "t": None, "lvl": 1, "num": c, "wbs": c,
                      "name": cname, "summary": True, "items": items})
        uid += 1
        for k, t in enumerate(items, 1):
            nodes.append({"uid": uid, "t": t, "lvl": 2, "num": f"{c}.{k}",
                          "wbs": t.get("wbs") or f"{c}.{k}", "name": t["name"],
                          "summary": False, "items": None})
            uid += 1

    u_by_task_id = {n["t"]["id"]: n["uid"] for n in nodes if n["t"] is not None}

    work_days = max(1, 7 - len(set(cfg.get("rest_weekdays") or [])))
    x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
         '<Project xmlns="http://schemas.microsoft.com/project">',
         '<SaveVersion>14</SaveVersion>',
         f'<Name>{xesc(project_title(ctx))}</Name>',
         f'<Title>{xesc(project_title(ctx))}施工进度计划</Title>',
         '<Company></Company>',
         f'<StartDate>{_iso(ctx["start"], "08:00:00")}</StartDate>',
         f'<FinishDate>{_iso(cal.date(ctx["tc"]), "17:00:00")}</FinishDate>',
         '<ScheduleFromStart>1</ScheduleFromStart>',
         '<FYStartDate>1</FYStartDate>',
         '<CriticalSlackLimit>0</CriticalSlackLimit>',
         '<CalendarUID>1</CalendarUID>',
         '<DefaultStartTime>08:00:00</DefaultStartTime>',
         '<DefaultFinishTime>17:00:00</DefaultFinishTime>',
         '<MinutesPerDay>480</MinutesPerDay>',
         f'<MinutesPerWeek>{work_days * 480}</MinutesPerWeek>',
         '<DaysPerMonth>20</DaysPerMonth>',
         '<Calendars><Calendar><UID>1</UID><Name>工程日历</Name>'
         '<IsBaseCalendar>1</IsBaseCalendar><BaseCalendarUID>-1</BaseCalendarUID>',
         '<WeekDays>']
    rest = set(cfg.get("rest_weekdays") or [])
    for dt in range(1, 8):                      # MSPDI DayType：1=周日 … 7=周六
        py = (dt + 5) % 7                       # 换算为 Python weekday：周日=6
        if py in rest:
            x.append(f'<WeekDay><DayType>{dt}</DayType><DayWorking>0</DayWorking></WeekDay>')
        else:
            x.append(
                f'<WeekDay><DayType>{dt}</DayType><DayWorking>1</DayWorking><WorkingTimes>'
                '<WorkingTime><FromTime>08:00:00</FromTime><ToTime>12:00:00</ToTime></WorkingTime>'
                '<WorkingTime><FromTime>13:00:00</FromTime><ToTime>17:00:00</ToTime></WorkingTime>'
                '</WorkingTimes></WeekDay>')
    x.append('</WeekDays>')
    hol = cfg.get("holidays") or []
    if hol:
        x.append('<Exceptions>')
        for k, (a, b) in enumerate(hol, 1):
            d0, d1 = pe.parse_date(a), pe.parse_date(b)
            x.append(
                '<Exception><EnteredByOccurrences>0</EnteredByOccurrences>'
                f'<TimePeriod><FromDate>{_iso(d0, "00:00:00")}</FromDate>'
                f'<ToDate>{_iso(d1, "23:59:00")}</ToDate></TimePeriod>'
                '<Occurrences>1</Occurrences>'
                f'<Name>停工期{k}</Name><Type>1</Type><DayWorking>0</DayWorking></Exception>')
        x.append('</Exceptions>')
    x.append('</Calendar></Calendars><Tasks>')

    for row, n in enumerate(nodes, 1):
        t = n["t"]
        if n["summary"]:
            items = n["items"]
            es = min(i["es"] for i in items)
            ef = max(i["ef"] for i in items)
            dur, crit = ef - es, any(i["critical"] for i in items)
            tf = ff = 0.0
            preds = []
        else:
            es, dur, crit = t["es"], t["dur"], t["critical"]
            ef = es + dur
            tf, ff = max(0.0, t["tf"]), max(0.0, t["ff"])
            preds = [(u_by_task_id[pid], typ, lag) for pid, typ, lag in t["preds"]
                     if pid in u_by_task_id]

        sd, st, fd, ft = _span(cal, es, dur)
        ls_off = max(0.0, t["ls"]) if t else es
        lf_off = max(0.0, (t["lf"] - t["dur"]) if t else es)
        lsd, lst = _span(cal, ls_off, dur)[:2]
        lfd, lft = _span(cal, lf_off, dur)[2:]
        x.append(
            f'<Task><UID>{n["uid"]}</UID><ID>{row}</ID>'
            f'<Name>{xesc(n["name"])}</Name><Type>1</Type><IsNull>0</IsNull>'
            f'<CreateDate>{_iso(ctx["start"], "08:00:00")}</CreateDate>'
            f'<WBS>{xesc(n["wbs"])}</WBS><OutlineNumber>{xesc(n["num"])}</OutlineNumber>'
            f'<OutlineLevel>{n["lvl"]}</OutlineLevel><Priority>500</Priority>'
            f'<Start>{_iso(sd, st)}</Start><Finish>{_iso(fd, ft)}</Finish>'
            f'<Duration>{_dur_txt(dur)}</Duration><DurationFormat>7</DurationFormat>'
            f'<Work>{_dur_txt(dur)}</Work><ResumeValid>0</ResumeValid>'
            '<EffortDriven>0</EffortDriven><Recurring>0</Recurring>'
            '<OverAllocated>0</OverAllocated><Estimated>0</Estimated><Milestone>0</Milestone>'
            f'<Summary>{1 if n["summary"] else 0}</Summary>'
            f'<Critical>{1 if crit else 0}</Critical>'
            '<IsSubproject>0</IsSubproject><IsSubprojectReadOnly>0</IsSubprojectReadOnly>'
            '<ExternalTask>0</ExternalTask>'
            f'<EarlyStart>{_iso(sd, st)}</EarlyStart>'
            f'<EarlyFinish>{_iso(fd, ft)}</EarlyFinish>'
            f'<LateStart>{_iso(lsd, lst)}</LateStart>'
            f'<LateFinish>{_iso(lfd, lft)}</LateFinish>'
            f'<FreeSlack>{_dur_txt(ff) if ff else "PT0H0M0S"}</FreeSlack>'
            f'<TotalSlack>{_dur_txt(tf) if tf else "PT0H0M0S"}</TotalSlack>'
        )
        for puid, typ, lag in preds:
            lag10 = int(round(float(lag) * 8 * 60 * 10))   # LinkLag 以 1/10 分钟计
            # MSPDI 标准 Type：0=FF 1=FS 2=SS 3=SF（原表把 SS/SF 写反了，
            # 导致 Project 打开后 SS+10 变成 SF+10，横道整体错位）
            code = {"FF": 0, "FS": 1, "SS": 2, "SF": 3}[typ]
            x.append(
                f'<PredecessorLink><PredecessorUID>{puid}</PredecessorUID>'
                f'<Type>{code}</Type><CrossProject>0</CrossProject>'
                f'<LinkLag>{lag10}</LinkLag><LagFormat>7</LagFormat></PredecessorLink>')
        x.append('</Task>')
    x.append('</Tasks></Project>')
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(v for v in x if v))
    return len(nodes)

def csv_out(ctx, out, detail=False):
    tasks = ctx["tasks"] if detail else ctx["folded"]
    ordered = [t for _, _, items in grouped(tasks, ctx["tpl"]) for t in items]
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["序号", "任务编号", "WBS", "工作名称", "类别", "节点级别", "工期(工作日)",
                    "紧前工作", "计划开始", "计划完成", "总时差", "自由时差", "关键工作",
                    "责任人", "工程量", "单位"])
        for i, t in enumerate(ordered, 1):
            w.writerow([i, t["id"], t.get("wbs", ""), t["name"], t.get("cat", ""),
                        t["level"], f"{t['dur']:.0f}",
                        ";".join(f"{p}{typ}{('+' + str(lag)) if lag else ''}"
                                 for p, typ, lag in t["preds"]) or "",
                        pe.fmt(t["s"]), pe.fmt(t["e"]),
                        f"{t['tf']:.1f}", f"{t['ff']:.1f}", "是" if t["critical"] else "",
                        t.get("resp", ""), t.get("qty") or "", t.get("unit", "")])
    return len(ordered)


# ---------------------------------------------------------------- Excel / SVG 委托

def xlsx_out(ctx, out):
    from openpyxl import Workbook
    from tracking_xlsx import write_tracking
    cfg, cal = ctx["cfg"], ctx["cal"]
    asof = ctx["asof"]
    wb = Workbook()
    wb.remove(wb.active)
    pe.write_master(wb, cfg, ctx["folded"], cal, ctx["tc"], ctx["tp"], ctx["issues"], ctx["cpath"], ctx.get("nrows"))
    write_tracking(wb, cfg, ctx["tasks"], cal, asof, days=31)
    import nodes as _N
    nrows = ctx.get("nrows") or []
    pe.write_milestone(wb, cfg, nrows)
    pe.write_levels(wb, cfg, nrows)
    _N.write_sheet(wb, cfg, nrows, asof)
    pe.write_year(wb, cfg, ctx["folded"], cal, asof.year)
    pe.write_month(wb, cfg, ctx["tasks"], cal, asof.year, asof.month)
    pe.write_week(wb, cfg, ctx["tasks"], cal, asof)
    pe.write_day(wb, cfg, ctx["tasks"], cal, asof)
    pe.write_check(wb, cfg, ctx["tasks"], cal, ctx["tc"], ctx["tp"], ctx["issues"], ctx["cpath"])
    wb.save(out)
    return len(wb.worksheets)


def svg_out(cfg_path, out_svg, tpl_path=None):
    script = os.path.join(HERE, "network_diagram.py")
    cmd = [sys.executable, script, cfg_path, "-o", out_svg,
           "--xlsx", os.path.splitext(out_svg)[0] + "-六参数表.xlsx"]
    if tpl_path:
        cmd += ["--template", tpl_path]
    subprocess.run(cmd, check=True, capture_output=True)
    return out_svg


# ---------------------------------------------------------------- 入口

def safe_name(s):
    for ch in '/\\:*?"<>|':
        s = s.replace(ch, "_")
    return s.strip() or "项目"


def main():
    ap = argparse.ArgumentParser(description="工期计划多格式导出")
    ap.add_argument("config")
    ap.add_argument("-o", "--output", required=True, help="输出文件或目录")
    ap.add_argument("--format", default="all",
                    help="all / docx / docx-table / mspdi / csv / xlsx / svg，可用逗号组合")
    ap.add_argument("--level", default="master", choices=["master", "year", "month", "week"])
    ap.add_argument("--year", type=int, default=None)
    ap.add_argument("--month", type=int, default=None)
    ap.add_argument("--asof", default=None, help="编制时点 YYYY-MM-DD")
    ap.add_argument("--template", default=None)
    ap.add_argument("--page", default="A3", choices=["A3", "A4"])
    ap.add_argument("--detail", action="store_true", help="mspdi/csv 导出楼层级明细而非分部级")
    args = ap.parse_args()

    fmts = [x.strip() for x in args.format.split(",") if x.strip()]
    if "all" in fmts:
        fmts = ["docx", "docx-table", "docx-form", "xlsx", "mspdi", "csv", "svg"]

    asof = pe.parse_date(args.asof) if args.asof else None
    ctx = load_context(args.config, args.template, asof)
    base = safe_name(project_title(ctx))

    is_dir = os.path.isdir(args.output) or len(fmts) > 1 or args.format == "all"
    if is_dir:
        os.makedirs(args.output, exist_ok=True)

    def path(suffix):
        if is_dir:
            return os.path.join(args.output, f"{base}-{suffix}")
        return args.output

    done = []
    for fmt in fmts:
        if fmt == "docx":
            p = path(f"{LV[args.level]}-横道图.docx") if is_dir else args.output
            n, nper = docx_gantt(ctx, args.level, p, args.year, args.month, args.page)
            done.append(f"{p}（{n} 行 × {nper} 个时间列）")
        elif fmt == "docx-table":
            p = path(f"{LV[args.level]}-数据表.docx") if is_dir else args.output
            n = docx_table(ctx, args.level, p, args.year, args.month, args.page)
            done.append(f"{p}（{n} 行）")
        elif fmt == "docx-form":
            p = path(f"{LV[args.level]}-手册表单.docx") if is_dir else args.output
            n = docx_form(ctx, args.level, p, args.year, args.month, args.page)
            done.append(f"{p}（{n} 行，F30111 表式）")
        elif fmt == "mspdi":
            p = path("进度计划.xml") if is_dir else args.output
            n = mspdi(ctx, p, args.detail)
            done.append(f"{p}（{n} 个任务节点）")
        elif fmt == "csv":
            p = path("进度计划.csv") if is_dir else args.output
            n = csv_out(ctx, p, args.detail)
            done.append(f"{p}（{n} 行）")
        elif fmt == "xlsx":
            p = path("四级计划.xlsx") if is_dir else args.output
            n = xlsx_out(ctx, p)
            done.append(f"{p}（{n} 个工作表）")
        elif fmt == "svg":
            p = path("网络图.svg") if is_dir else args.output
            svg_out(args.config, p, args.template)
            done.append(f"{p}（含六参数表）")
        else:
            print(f"未知格式：{fmt}", file=sys.stderr)

    print(f"开工 {pe.fmt(ctx['start'])}｜计算工期 {ctx['tc']:.0f} 天｜"
          f"竣工 {pe.fmt(ctx['cal'].date(ctx['tc']))}")
    for line in done:
        print("已生成 " + line)
    if ctx["issues"]:
        print(f"⚠ {len(ctx['issues'])} 条计划问题，详见 xlsx 校核页")


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
