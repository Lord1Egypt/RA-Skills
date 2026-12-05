#!/usr/bin/env python3
"""双代号时标网络计划图：算六参数、标关键线路，输出 SVG 图 + 参数 xlsx。

用法：
    python3 network_diagram.py 项目配置.json -o 网络图.svg
    python3 network_diagram.py 项目配置.json -o 网络图.svg --xlsx 参数表.xlsx

绘制规则（双代号时标网络计划通行画法，JGJ/T 121 工程网络计划技术规程）：
    1. 以水平时间坐标为尺度，节点中心对准时标位置；
    2. 实箭线水平绘制，水平投影长度＝持续时间，不画斜线、不画曲线；
    3. 虚箭线只能垂直绘制，时间间隔用水平波形线补足；
    4. 自由时差用波形线表示，接在工作箭头与其紧后工作最早开始节点之间；
    5. 只有一个起点节点、一个终点节点，多外向／内向箭线用母线法合并；
    6. 箭尾节点编号小于箭头节点编号，编号可不连续但严禁重复；
    7. 关键线路用粗箭线表示，关键工作置于图面中间区域。
"""

import argparse
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_engine as pe  # noqa: E402

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("需要 openpyxl：pip install openpyxl")


# ---------------------------------------------------------------- 数据准备

def fold(tasks):
    """把楼层级任务折叠为分部级（按去掉 @F 后缀分组）。"""
    groups, order = defaultdict(list), []
    for t in tasks:
        base = t["id"].split("@F")[0]
        if base not in groups:
            order.append(base)
        groups[base].append(t)

    out = []
    for base in order:
        items = groups[base]
        first = items[0]
        es = min(x["es"] for x in items)
        ef = max(x["ef"] for x in items)
        name = first["name"].rsplit(" ", 1)[0] if first.get("floor") else first["name"]
        out.append(
            {
                "id": base,
                "wbs": first.get("wbs", ""),
                "name": name,
                "cat": first["cat"],
                "level": first["level"],
                "dur": max(ef - es, 1e-9),
                "es": es,
                "ef": ef,
                "ls": min(x["ls"] for x in items),
                "lf": max(x["lf"] for x in items),
                "tf": min(x["tf"] for x in items),
                "ff": min(x["ff"] for x in items),
                "critical": any(x["critical"] for x in items),
                "building": first.get("building", ""),
                "preds": [],
            }
        )
    ids = {x["id"] for x in out}
    by_id = {x["id"]: x for x in out}
    for t in tasks:
        base = t["id"].split("@F")[0]
        for pid, typ, lag in t["preds"]:
            pb = pid.split("@F")[0]
            if pb in ids and pb != base:
                if (pb, typ, lag) not in by_id[base]["preds"]:
                    by_id[base]["preds"].append((pb, typ, lag))
    return out


def median(v):
    v = sorted(v)
    return v[len(v) // 2] if v else 0


def build_events(tasks):
    """建立 AOA 事件：每项工作独占一对节点 i-j，多紧前逻辑用虚箭线表达。

    行已按时间排序，因此按 (时间, 行) 编号即可保证箭尾号 < 箭头号。
    """
    ids = {t["id"]: t for t in tasks}
    succ = defaultdict(list)
    for t in tasks:
        for pid, _, _ in t["preds"]:
            if pid in ids:
                succ[pid].append(t["id"])

    for t in tasks:
        t["_pred"] = [ids[p] for p, _, _ in t["preds"] if p in ids]
        t["_succ"] = succ.get(t["id"], [])
        # 最早时间为 0 的工作起点即网络起点，并入起点节点，避免图面出现多个起点
        t["_src"] = (not t["_pred"]) or t["es"] <= 1e-6
        t["_snk"] = not t["_succ"]

    yS = median([t["row"] for t in tasks if t["_src"]]) if any(t["_src"] for t in tasks) else 0
    yE = median([t["row"] for t in tasks if t["_snk"]]) if any(t["_snk"] for t in tasks) else 0
    tmax = max(t["ef"] for t in tasks)

    mids = []          # (时间, 行, 任务, 'i'/'j')
    for t in tasks:
        if not t["_src"]:
            mids.append((t["es"], t["row"], t, "i"))
        if not t["_snk"]:
            mids.append((t["ef"], t["row"], t, "j"))
    mids.sort(key=lambda e: (e[0], e[1]))

    num = 1            # 起点节点编号 1
    for k, (_, _, t, side) in enumerate(mids, 2):
        t[side + "_num"] = k
        num = k
    nE = num + 1

    for t in tasks:
        t["i"] = 1 if t["_src"] else t["i_num"]
        t["j"] = nE if t["_snk"] else t["j_num"]
    return tasks, [(p, t) for t in tasks for p in t["_pred"]], 1, nE, (0.0, yS), (tmax, yE)


# ---------------------------------------------------------------- 绘图工具

def esc(s):
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def wavy(x1, y, x2, amp=3.0, wl=11.0):
    """水平波形线：表示自由时差／时间间隔。"""
    if x2 - x1 < 5:
        return None
    d = [f"M{x1:.1f},{y:.1f}"]
    x, up = x1, True
    while x < x2 - 0.5:
        nx = min(x + wl / 2, x2)
        cy = y - amp if up else y + amp
        d.append(f"Q{(x + nx) / 2:.1f},{cy:.1f} {nx:.1f},{y:.1f}")
        x, up = nx, not up
    return " ".join(d)


def month_ticks(start, end):
    out, y, m = [], start.year, start.month
    while True:
        d = date(y, m, 1)
        if d > end:
            break
        if d > start:
            out.append(((d - start).days, f"{y}-{m:02d}"))
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


# ---------------------------------------------------------------- 主绘制

W_LABEL = 300
PLOT_W = 1580
ROW_H = 34
MT = 114
FC = "#C00000"      # 关键（红）
FN = "#3B6FB6"      # 非关键（蓝）
FD = "#B9B9B9"      # 虚工作（灰）
FW = "#C2D3E5"      # 波形线
CM = "#7A7A7A"


def row_height(n):
    """按工作数自适应行高，保证整图能落在 A3 幅面内。"""
    if n <= 40:
        return 34
    if n <= 52:
        return 30
    if n <= 64:
        return 26
    if n <= 80:
        return 22
    return 20


def svg(tasks, dummies, tc, cpath_names, cfg, start=None):
    tasks = sorted(tasks, key=lambda t: t["row"])
    nrows = len(tasks)
    ML = 44 + W_LABEL
    rh = row_height(nrows)
    r_node = max(5.4, min(8.6, rh * 0.30))
    X0, Y0 = ML, MT + rh / 2

    def X(v):
        return X0 + v / max(tc, 1e-9) * PLOT_W

    def Y(r):
        return Y0 + r * rh

    plot_h = nrows * rh
    W = X0 + PLOT_W + 90
    H = MT + plot_h + 132
    o = []
    o.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'font-family="PingFang SC, Hiragino Sans GB, Microsoft YaHei, sans-serif">'
    )
    o.append(f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>')
    o.append(
        "<defs>"
        '<marker id="aC" markerWidth="7" markerHeight="5" refX="6.4" refY="2.5" orient="auto">'
        f'<path d="M0,0 L7,2.5 L0,5 z" fill="{FC}"/></marker>'
        '<marker id="aN" markerWidth="7" markerHeight="5" refX="6.4" refY="2.5" orient="auto">'
        f'<path d="M0,0 L7,2.5 L0,5 z" fill="{FN}"/></marker>'
        '<marker id="aD" markerWidth="6" markerHeight="4.4" refX="5.4" refY="2.2" orient="auto">'
        f'<path d="M0,0 L6,2.2 L0,4.4 z" fill="{FD}"/></marker>'
        "</defs>"
    )

    # 标题
    o.append(
        f'<text x="44" y="32" font-size="19" font-weight="700" fill="#1A1A1A">'
        f'{esc(cfg.get("project", ""))}　双代号时标网络计划图</text>'
    )
    o.append(
        f'<text x="44" y="52" font-size="10.5" fill="{CM}">'
        f"计算工期 {tc:.0f} 天　｜　按最早时间编制　｜　实箭线＝工作（水平长度即持续时间）　"
        f"垂直虚线＝虚工作（红色为关键）　波形线＝自由时差　粗红线＝关键线路</text>"
    )

    # 时间轴（上：月份；中：天数；下：刻度线）
    ax = MT - 12
    o.append(f'<line x1="{X0}" y1="{ax}" x2="{X0 + PLOT_W}" y2="{ax}" stroke="#8A8A8A" stroke-width="1"/>')
    step = 20 if tc <= 260 else 25 if tc <= 460 else 50
    v = 0
    while v <= tc + 0.01:
        x = X(v)
        o.append(f'<line x1="{x:.1f}" y1="{ax}" x2="{x:.1f}" y2="{ax + 4}" stroke="#8A8A8A"/>')
        o.append(
            f'<text x="{x:.1f}" y="{ax - 7}" font-size="8.8" fill="{CM}" '
            f'text-anchor="middle">{v:.0f}</text>'
        )
        v += step
    o.append(f'<text x="{X0 + PLOT_W + 8}" y="{ax - 7}" font-size="8.8" fill="{CM}">天</text>')

    if start:
        prev = None
        for off, lb in month_ticks(start, start + timedelta(days=int(tc))):
            x = X(off)
            o.append(
                f'<line x1="{x:.1f}" y1="{ax - 4}" x2="{x:.1f}" y2="{MT + plot_h}" '
                f'stroke="#E8E8E8" stroke-width="1"/>'
            )
            # 月份标签放到天数之上单独一行，避免与天数挤在一起
            if prev is None or x - prev > 34:
                o.append(f'<text x="{x + 3:.1f}" y="{ax - 22}" font-size="8" fill="#A6A6A6">{lb}</text>')
                prev = x

    # 行带 + 左侧工作列
    for t in tasks:
        y = Y(t["row"])
        top = y - rh / 2
        if t["row"] % 2 == 1:
            o.append(f'<rect x="0" y="{top:.1f}" width="{ML}" height="{rh}" fill="#FAFBFD"/>')
        o.append(
            f'<line x1="0" y1="{top:.1f}" x2="{X0 + PLOT_W}" y2="{top:.1f}" '
            f'stroke="#F1F1F1" stroke-width="1"/>'
        )
        col = FC if t["critical"] else "#333333"
        star = "★" if t["level"] == 1 else "☆" if t["level"] == 2 else ""
        o.append(
            f'<text x="40" y="{y + 3.2:.1f}" font-size="8.4" fill="{CM}" text-anchor="end">'
            f'{esc(t["id"])}</text>'
        )
        nm = t["name"]
        if len(nm) > 25:
            nm = nm[:24] + "…"
        b = ' font-weight="600"' if t["critical"] else ""
        o.append(
            f'<text x="46" y="{y + 3.6:.1f}" font-size="{9 if rh < 30 else 10}" fill="{col}"{b}>{esc(nm)}</text>'
        )
        o.append(
            f'<text x="{ML - 16}" y="{y + 3.2:.1f}" font-size="8.4" fill="{CM}" '
            f'text-anchor="end">{t["dur"]:.0f}d{star}</text>'
        )

    # 左侧工作列表头
    o.append(f'<rect x="0" y="{MT - 32}" width="{ML}" height="30" fill="#EDF2F9"/>')
    o.append(
        f'<text x="40" y="{MT - 12}" font-size="8.6" font-weight="600" fill="#40556E" '
        f'text-anchor="end">编号</text>'
    )
    o.append(
        f'<text x="46" y="{MT - 12}" font-size="8.6" font-weight="600" fill="#40556E">'
        f"工作（分部）名称</text>"
    )
    o.append(
        f'<text x="{ML - 16}" y="{MT - 12}" font-size="8.6" font-weight="600" fill="#40556E" '
        f'text-anchor="end">工期</text>'
    )

    # 起点／终点母线
    srcs = [t for t in tasks if t["_src"]]
    snks = [t for t in tasks if t["_snk"]]
    yS = Y(t["row"]) if len(srcs) == 1 else Y(median([t["row"] for t in srcs]))
    yE = Y(t["row"]) if len(snks) == 1 else Y(median([t["row"] for t in snks]))
    if len(srcs) > 1:
        ys = [Y(t["row"]) for t in srcs] + [yS]
        o.append(
            f'<line x1="{X(0):.1f}" y1="{min(ys):.1f}" x2="{X(0):.1f}" y2="{max(ys):.1f}" '
            f'stroke="#404040" stroke-width="1.3"/>'
        )
    if len(snks) > 1:
        ys = [Y(t["row"]) for t in snks] + [yE]
        o.append(
            f'<line x1="{X(tc):.1f}" y1="{min(ys):.1f}" x2="{X(tc):.1f}" y2="{max(ys):.1f}" '
            f'stroke="#404040" stroke-width="1.3"/>'
        )

    # 虚箭线（底层）：水平波形线 + 垂直虚线
    seen = set()
    for pred, t in dummies:
        if t["_src"]:
            continue                       # 起点已由母线表达
        xp, xt = X(pred["ef"]), X(t["es"])
        yp, yt = Y(pred["row"]), Y(t["row"])
        crit = pred["critical"] and t["critical"] and xt - xp < 1.5
        # 波形线只表示时间间隔，固定用时差色，不随关键工作转红
        if xt - xp > 5 and (pred["row"], round(xt, 1)) not in seen:
            seen.add((pred["row"], round(xt, 1)))
            p = wavy(xp, yp, xt)
            if p:
                o.append(f'<path d="{p}" fill="none" stroke="{FW}" stroke-width="1.0"/>')
        # 虚箭线必须垂直；箭头止于节点圆圈边缘
        if abs(yt - yp) > 1:
            y_end = yt - r_node - 0.6 if yt > yp else yt + r_node + 0.6
            o.append(
                f'<line x1="{xt:.1f}" y1="{yp:.1f}" x2="{xt:.1f}" y2="{y_end:.1f}" '
                f'stroke="{FC if crit else FD}" stroke-width="{1.4 if crit else 1.0}" '
                f'stroke-dasharray="4 3" marker-end="url(#{"aC" if crit else "aD"})"/>'
            )

    # 实箭线（水平，长度＝持续时间；箭头止于节点圆圈边缘）
    for t in tasks:
        x1, x2, y = X(t["es"]), X(t["ef"]), Y(t["row"])
        crit = t["critical"]
        x2 -= r_node + 1.0
        if x2 - x1 < 3:
            x2 = x1 + 3
        o.append(
            f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" '
            f'stroke="{FC if crit else FN}" stroke-width="{3.2 if crit else 1.7}" '
            f'marker-end="url(#{"aC" if crit else "aN"})" stroke-linecap="round"/>'
        )

    # 节点圆圈（先铺白底，压住穿过的虚线）
    def circle(cx, cy, n, kind):
        if kind == "crit":
            fill, stroke, tc_ = "#F4DADA", FC, "#8A0000"
        elif kind in ("S", "E"):
            fill, stroke, tc_ = "#DCE9F7", "#2E5F8A", "#17385A"
        else:
            fill, stroke, tc_ = "#FFFFFF", "#4D4D4D", "#1A1A1A"
        r = r_node + 1.4 if kind in ("S", "E") else r_node
        o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 2.6}" fill="#FFFFFF" stroke="none"/>')
        o.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{1.5 if kind != "norm" else 1.0}"/>'
        )
        fw = ' font-weight="600"' if kind in ("S", "E") else ""
        o.append(
            f'<text x="{cx:.1f}" y="{cy + 3.1:.1f}" font-size="8" fill="{tc_}"'
            f'{fw} text-anchor="middle">{n}</text>'
        )

    for t in tasks:
        if not t["_src"]:
            circle(X(t["es"]), Y(t["row"]), t["i"], "crit" if t["critical"] else "norm")
        if not t["_snk"]:
            circle(X(t["ef"]), Y(t["row"]), t["j"], "crit" if t["critical"] else "norm")
    circle(X(0), yS, 1, "S")
    circle(X(tc), yE, max(t["j"] for t in tasks), "E")

    # 图注
    fy = MT + plot_h + 32
    o.append(f'<text x="44" y="{fy}" font-size="10.5" font-weight="700" fill="{FC}">关键线路</text>')
    chain = " → ".join(cpath_names) + f"（{tc:.0f} 天）"
    per = 60
    for k in range(0, len(chain), per):
        o.append(
            f'<text x="110" y="{fy + (k // per) * 15}" font-size="9.4" fill="{FC}">'
            f"{esc(chain[k : k + per])}</text>"
        )
    fy += 17 + (len(chain) - 1) // per * 15
    o.append(
        f'<text x="44" y="{fy + 20}" font-size="8.8" fill="{CM}">'
        f"共 {len(tasks)} 项工作、{len(dummies)} 条虚工作；★一级节点　☆二级节点；"
        f"节点编号可不连续，箭尾号小于箭头号</text>"
    )

    lg = fy + 40
    lx = 44
    for kind, col, wd, lb in [
        ("line", FC, 3.2, "关键工作"),
        ("line", FN, 1.7, "非关键工作"),
        ("dash", FD, 1.0, "虚工作（垂直）"),
        ("wave", FW, 1.0, "自由时差（波形线）"),
    ]:
        if kind == "line":
            o.append(f'<line x1="{lx}" y1="{lg}" x2="{lx + 28}" y2="{lg}" stroke="{col}" stroke-width="{wd}"/>')
        elif kind == "dash":
            o.append(
                f'<line x1="{lx}" y1="{lg}" x2="{lx + 28}" y2="{lg}" stroke="{col}" '
                f'stroke-width="{wd}" stroke-dasharray="4 3"/>'
            )
        else:
            p = wavy(lx, lg, lx + 28)
            o.append(f'<path d="{p}" fill="none" stroke="{col}" stroke-width="1"/>')
        o.append(f'<text x="{lx + 34}" y="{lg + 3.2}" font-size="8.8" fill="#555">{lb}</text>')
        lx += 160

    o.append("</svg>")
    return "\n".join(o)


# ---------------------------------------------------------------- 参数表

def write_xlsx(tasks, arrows, tc, cpath, path, cfg):
    wb = Workbook()
    ws = wb.active
    ws.title = "六参数表"
    head = ["工作编号", "节点(i-j)", "工作名称", "类别", "节点级别", "持续(天)",
            "ES", "EF", "LS", "LF", "TF", "FF", "关键"]
    for i, (h, w) in enumerate(zip(head, [11, 10, 34, 8, 9, 9, 7, 7, 7, 7, 7, 7, 6]), 1):
        c = ws.cell(1, i, h)
        c.font = Font(bold=True, size=10)
        c.fill = PatternFill("solid", fgColor="D9E2F3")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = w
    thin = Side(style="thin", color="BFBFBF")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)

    for r, t in enumerate(sorted(tasks, key=lambda x: x["row"]), 2):
        vals = [t["id"], f'{t["i"]}-{t["j"]}', t["name"], t["cat"],
                "一级" if t["level"] == 1 else "二级" if t["level"] == 2 else "",
                f"{t['dur']:.0f}", f"{t['es']:.0f}", f"{t['ef']:.0f}",
                f"{t['ls']:.0f}", f"{t['lf']:.0f}", f"{t['tf']:.0f}", f"{t['ff']:.0f}",
                "★" if t["critical"] else ""]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = bd
            cell.font = Font(size=9, bold=t["critical"])
            if t["critical"]:
                cell.fill = PatternFill("solid", fgColor="FDE9E9")
    ws.freeze_panes = "C2"

    ws2 = wb.create_sheet("关键线路")
    ws2.column_dimensions["A"].width = 100
    ws2["A1"] = "关键线路（TF=0 的工作序列）"
    ws2["A1"].font = Font(bold=True, size=12)
    ws2["A3"] = " → ".join(t["name"] for t in cpath)
    ws2["A3"].font = Font(size=10, color="C00000")
    ws2["A5"] = f"计算工期：{tc:.0f} 天"
    ws2["A6"] = f"关键工作数：{sum(1 for t in tasks if t['critical'])}／{len(tasks)}"
    ws2["A7"] = f"虚工作数：{sum(1 for a in arrows if a['dummy'])}"
    ws2["A9"] = "注：TF>0 的工作均有总时差，压缩非关键工作不影响总工期。"
    ws2["A9"].font = Font(size=9, color="595959")

    ws3 = wb.create_sheet("虚工作")
    for i, h in enumerate(["序号", "从节点", "到节点", "逻辑类型", "表达的逻辑关系"], 1):
        c = ws3.cell(1, i, h)
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="D9E2F3")
        c.alignment = Alignment(horizontal="center")
        ws3.column_dimensions[get_column_letter(i)].width = [8, 10, 10, 11, 62][i - 1]
    by = {t["id"]: t for t in tasks}
    n = 0
    for a in arrows:
        if not a["dummy"]:
            continue
        n += 1
        ws3.cell(n + 1, 1, n)
        ws3.cell(n + 1, 2, a["i"])
        ws3.cell(n + 1, 3, a["j"])
        ws3.cell(n + 1, 4, a["rel"])
        ws3.cell(n + 1, 5, _rel_desc(a, by))
    ws3.freeze_panes = "A2"
    for _w in (ws, ws2, ws3):
        pe.print_setup(_w, title_row=1, paper="A4", orient="portrait", margin=0.6)
    wb.save(path)


def _rel_desc(a, by):
    """把虚箭线翻译成人话——评审看得懂的是这句话，不是 i-j 编号。"""
    lag = a.get("lag") or 0
    src, dst = by.get(a.get("from")), by.get(a.get("to"))
    if a["rel"] == "FINISH":
        return f"「{src['name'] if src else '末端工作'}」完成后汇入竣工节点（收口）"
    if not src or not dst:
        return "逻辑传递"
    if a["rel"] == "FS":
        return f"「{dst['name']}」须在「{src['name']}」完成后开始"
    if a["rel"] == "SS":
        return (f"「{dst['name']}」须在「{src['name']}」开始后 {lag:g} 天开始"
                if abs(lag) > 1e-9 else
                f"「{dst['name']}」与「{src['name']}」同时开始（搭接）")
    if a["rel"] == "FF":
        return f"「{dst['name']}」须在「{src['name']}」完成后 {lag:g} 天完成"
    return f"「{dst['name']}」须在「{src['name']}」开始后 {lag:g} 天完成"


def main():
    ap = argparse.ArgumentParser(description="生成双代号时标网络计划图（SVG）+ 六参数表（xlsx）")
    ap.add_argument("config")
    ap.add_argument("-o", "--output", default="网络图.svg")
    ap.add_argument("--xlsx", default=None, help="参数表输出路径，默认与 SVG 同名 .xlsx")
    ap.add_argument("--template", default=None)
    ap.add_argument(
        "--style", default="zebra", choices=["zebra", "list"],
        help="zebra=斑马梦龙式纯时标网络图（默认，对标本机样张）；list=带左侧明细列",
    )
    ap.add_argument("--no-groups", action="store_true", help="不画左侧阶段色带")
    ap.add_argument("--no-legend", action="store_true", help="不画图例")
    ap.add_argument("--show-ff", action="store_true", help="画自由时差绿点线（默认不画，避免长线横穿）")
    ap.add_argument("--show-dur", action="store_true", help="在箭尾下方标工期天数（行距紧时默认关）")
    ap.add_argument("--order", default="building", choices=["building", "chapter"],
                    help="行序：building=按楼栋成组（默认，同栋工序相邻）；chapter=按 WBS 分部（适合按分部汇报）")
    args = ap.parse_args()

    # 统一入口：项目配置（现场算）和 plan.json（已算好）都收。
    # 原先直接 pe.prepare(cfg)，拿到 plan.json 会报"缺少开工日期"，把真因藏起来。
    import plan_io
    tasks, cfg, start, issues, _tc0 = plan_io.load(args.config, None, args.template)

    folded = pe.fold_tasks(tasks)   # 折叠只改展示粒度；再拿跨度当工期重算会把工期越算越长
    tc = max(t["ef"] for t in folded)

    # 行序：先按 WBS 章节（同一分部排在一起，虚工作跨行短、图面成块），
    # 章内再按最早开始时间（箭线阶梯状、不交叉）
    # 行序：前期→各栋全流程→室外→验收移交。
    # 按栋成组后，同栋上下工序相邻，虚箭线只跨一两行；
    # 若按"分部"排（所有栋的基础在一起），栋内依赖就会跨十几行，图面成栅栏。
    _bnames = [x.get("name", "") for x in cfg.get("buildings", []) or []]

    def _rowkey_chapter(t):
        parts = tuple(int(x) for x in str(t.get("wbs", "")).split(".") if x.isdigit())
        return (parts, t["es"], -t["dur"])

    def _rowkey(t):
        wbs = str(t.get("wbs", ""))
        parts = tuple(int(x) for x in wbs.split(".") if x.isdigit())
        c1 = parts[0] if parts else 0
        b = t.get("building") or ""
        if c1 <= 2:
            g = 0
        elif c1 == 3:
            g = (_bnames.index(b) + 1) if b in _bnames else len(_bnames) + 1
        else:
            g = len(_bnames) + 2
        return (g, parts, t["es"], -t["dur"])

    order = sorted(folded, key=_rowkey_chapter if args.order == "chapter" else _rowkey)
    for k, t in enumerate(order):
        t["row"] = k

    # 双代号转换：节点、实箭线、虚箭线全部由 aoa 统一生成并自检
    import aoa

    nodes, arrows, ainfo = aoa.build(order, tc)
    net_issues, net_stat = aoa.check(order, nodes, arrows, ainfo)
    by = {t["id"]: t for t in order}
    for a in arrows:
        if not a["dummy"]:
            by[a["task"]]["i"], by[a["task"]]["j"] = a["i"], a["j"]
    # 兼容旧参数表格式：[(紧前工作, 本工作), ...]
    dummies = [(by[a["from"]], by[a["to"]]) for a in arrows
               if a["dummy"] and a.get("from") in by and a.get("to") in by]

    start = None
    if cfg.get("start_date"):
        try:
            start = pe.parse_date(cfg["start_date"])
        except Exception:
            start = None

    if args.style == "zebra":
        import zebra_net

        txt, stat = zebra_net.render(
            order, tc, cfg, start,
            groups=not args.no_groups, legend=not args.no_legend,
            sheet_note="SCH-NET-01", show_ff=args.show_ff, show_dur=args.show_dur,
            nodes=nodes, arrows=arrows, ainfo=ainfo,
        )
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(txt)
        print(f"  图幅 {stat['w']}×{stat['h']}px（A3 高 {int(zebra_net.A3H)}px，"
              f"超出 {stat['a3_overflow_h']}px）｜横向 {stat['ppd']}px/天｜网格 {stat['grid_step']} 天")
    else:
        # 旧两栏式自个儿建事件（它要用 _src/_snk 标起终点），与 zebra 的分支互不影响
        order_l, dummies_l, _, _, _, _ = build_events(order)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(svg(order_l, dummies_l, tc, pe.compress_path(pe.critical_path(order_l)), cfg, start))

    xp = args.xlsx or str(Path(args.output).with_suffix(".xlsx"))
    write_xlsx(order, arrows, tc, pe.critical_path(order), xp, cfg)

    print(f"已生成 {args.output}（{len(order)} 项工作、{len(dummies)} 条虚工作）")
    print(f"已生成 {xp}")
    print(f"计算工期 {tc:.0f} 天｜关键线路：" + " → ".join(pe.compress_path(pe.critical_path(order))))
    if net_issues:
        print(f"  ✗ 网络逻辑自检 {len(net_issues)} 项问题（图不可直接报审）：")
        for m in net_issues[:8]:
            print("    -", m)
    else:
        print("  ✓ 网络逻辑自检通过：唯一始点／终点、无环、无悬空、无同向重复、紧前关系全部可达")
    if issues:
        for m in issues[:5]:
            print("  ⚠", m)


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
