#!/usr/bin/env python3
"""斑马梦龙（Zebra/Menglong）风格双代号时标网络图渲染器。

对标样张：
    本机《工程总承包计划管控实操指引》模板附件(会议展览)
    「会议展览模块计划网络图6.22.pdf」的实际画法。

与旧版（左侧明细列表 + 右侧箭线）的差别：
    1. 取消左侧"编号／名称／工期"三列明细，信息全部落在图面上，
       这是本机样张的做法，也是解决"图面凌乱"的关键；
    2. 工序名称压（贴）在水平实箭线上，白描边保证不被线穿透；
    3. 持续时间写在箭尾下方，小字，不占行；
    4. 节点为小圆圈（白底细边），节点编号标在圆圈右上斜角；
    5. 虚工作画竖直细虚线（无箭头），与样张一致的"垂直线=逻辑"；
    6. 自由时差画绿色点线，向右延伸至紧后工作最早开始；
    7. 全图铺等距竖向时间网格线，上下各一条日历轴（上：年月／下：日）；
    8. 招采／设计／验收类节点文字用紫色（样张中的紫框文字），
       实体施工类用蓝色，关键线路红色加粗。

只用标准库，输出 SVG（可直接插 Word／转 PDF／浏览器查看）。
"""

import math
from datetime import date, timedelta

PXMM = 4.0                 # 1 mm = 4 px，A3 横向 420×297mm → 1680×1188
A3W, A3H = 420 * PXMM, 297 * PXMM

# 样张取色
C_GRID = "#DCE0E6"
C_GRID2 = "#EDF0F4"
C_AXIS = "#7F7F7F"
C_NODE = "#3A3A3A"
C_LV1 = "#C00000"
C_LV2 = "#1F4E79"
C_KEY = "#C00000"          # 关键线路（红）
C_WORK = "#1F4E79"         # 实体施工（蓝）
C_BUY = "#7030A0"          # 招采／设计（紫）
C_CHK = "#1F6F4A"          # 验收（墨绿）
C_DUMMY = "#98A0AD"
C_FF = "#2E9E4F"           # 自由时差点线（绿）
C_WAVE = "#AEB6C2"         # 波形线（时差）——必须淡，否则整张图被它抢走
C_DUR = "#7F7F7F"
C_BAND = ("#F7F9FC", "#FFFFFF")
C_FRONT = "#D9480F"        # 前锋线（检查日折线）——用深橙，与关键线路的红、逾期的橙都分得开
C_LAG = "#C00000"          # 滞后点
C_AHEAD = "#2E9E4F"        # 超前点

BUY_CATS = {"招采", "采购", "设计", "招标"}
CHK_CATS = {"验收", "调试", "移交"}


def esc(s):
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _name_w(s, fs):
    """粗略估算文字像素宽：中文按 1 个字号，ASCII 按 0.55。"""
    w = 0.0
    for ch in str(s):
        w += fs * (0.55 if ord(ch) < 128 else 1.0)
    return w


def _clip(s, maxw, fs):
    if _name_w(s, fs) <= maxw:
        return s
    out = ""
    for ch in str(s):
        if _name_w(out + ch + "…", fs) > maxw:
            return out + "…"
        out += ch
    return out


def _pick_step(ppd):
    """时间网格步长：使一格 ≥ 13px。"""
    for s in (1, 2, 3, 5, 7, 10, 14, 15, 20, 30, 60, 90, 120):
        if s * ppd >= 13:
            return s
    return 180


def _cal_ticks(start, tc):
    """返回 [(偏移天数, 'YYYY-MM'), ...] 月份切换点。"""
    out = []
    y, m = start.year, start.month
    while True:
        d = date(y, m, 1)
        off = (d - start).days
        if off > tc:
            break
        if off >= 0:
            out.append((off, f"{y}-{m:02d}"))
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


def _wave_path(x1, x2, y, amp=2.4, wl=9.0):
    """波形线：时标网络图里表示时差／等待段的标准画法。
    直线水平段会被读成"还有一项工作"，波形线一眼就是"等"。
    """
    span = abs(x2 - x1)
    if span < 6:
        return f"M{x1:.2f},{y:.2f} L{x2:.2f},{y:.2f}"
    cycles = max(1, round(span / wl))
    n = cycles * 8
    pts = []
    for i in range(n + 1):
        t = i / n
        x = x1 + (x2 - x1) * t
        yy = y + amp * math.sin(2 * math.pi * cycles * t)
        pts.append(f"{x:.2f},{yy:.2f}")
    return "M" + " L".join(pts)


def render(tasks, tc, cfg, start=None, groups=True, legend=True,
           name_fs=7.6, sheet_note="", show_ff=False, show_dur=False,
           nodes=None, arrows=None, ainfo=None, frontline=None):
    """返回 (svg字符串, 统计dict)。

    nodes/arrows: aoa.build() 的双代号结构。给了就按真实节点编号与虚工作画，
                  没给则内部现算一份，保证任何调用方式都不会画出"没有逻辑依据的连线"。
    show_ff: 是否画自由时差绿点线。默认关闭——总计划里自由时差动辄几十天，
             长绿线横穿图面是"凌乱"的主要来源；需要看时差时再开。
    frontline: 前锋线（进度对比）。结构见 progress_front.py：
             {"offset": 检查日距开工天数, "check": "2026-11-30",
              "points": [{"row": 行号, "x_off": 实际进度所处时刻, "lag": 滞后天数}, ...]}
             只连"在建／应开工未开工／已完成"的工作，计划尚未开始的不连（标准画法）。
    """
    if nodes is None or arrows is None:
        import aoa

        nodes, arrows, ainfo = aoa.build(tasks, tc)
    ts = [t for t in tasks if t.get("dur", 0) > 0 or True]
    ts.sort(key=lambda t: t["row"])
    n = len(ts)
    if n == 0:
        return "<svg xmlns='http://www.w3.org/2000/svg'/>", {}

    # 节点所在的行：取该节点所属工作的行；共享节点取先出现的那个
    tid_row = {t["id"]: t["row"] for t in ts}
    node_row = {}
    for nid, nd in nodes.items():
        tid = nd.get("task")
        if tid in tid_row and nid not in node_row:
            node_row[nid] = tid_row[tid]
    for t in ts:
        for side in ("i", "j"):
            nid = t.get(side)
            if nid in nodes and nid not in node_row:
                node_row[nid] = t["row"]

    # ---------------- 幅面与行高
    ML = 52.0 if groups else 26.0
    MR = 64.0
    TOP = 118.0
    BOT = 132.0
    rh = (A3H - TOP - BOT) / n
    rh = max(17.0, min(30.0, rh))
    plot_h = n * rh
    H = TOP + plot_h + BOT

    avail = A3W - ML - MR
    ppd = max(1.9, min(9.0, avail / max(tc, 1e-9)))
    W = max(A3W, ML + tc * ppd + MR)
    plot_w = tc * ppd

    def X(v):
        return ML + v * ppd

    Y0 = TOP + rh / 2

    def Y(i):
        return Y0 + i * rh

    step = _pick_step(ppd)
    _day_every = 1
    while (step * ppd * _day_every) < 24 and _day_every < 12:
        _day_every += 1
    o = []
    o.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" '
        f'width="{W:.0f}" height="{H:.0f}" '
        'font-family="PingFang SC, Hiragino Sans GB, Microsoft YaHei, sans-serif">'
    )
    o.append(f'<rect width="{W:.0f}" height="{H:.0f}" fill="#FFFFFF"/>')

    # ---------------- 标题区
    proj = cfg.get("project", "")
    o.append(
        f'<text x="{ML:.1f}" y="34" font-size="15.5" font-weight="700" fill="#111">'
        f"{esc(proj)}</text>"
    )
    o.append(
        f'<text x="{ML:.1f}" y="54" font-size="12.5" font-weight="700" fill="#111">'
        "双代号时标网络计划图</text>"
    )
    if start:
        sub = (
            f"开工 {start.isoformat()}　计算工期 {tc:.0f} 天"
            f"（{start.isoformat()} ～ {(start + timedelta(days=int(math.ceil(tc)) - 1)).isoformat()}）"
        )
    else:
        sub = f"计算工期 {tc:.0f} 天（相对第 0 天起算）"
    if cfg.get("contract_days"):
        cd = float(cfg["contract_days"])
        tag = "满足合同工期" if tc <= cd + 1e-6 else f"超合同工期 {tc - cd:.0f} 天"
        sub += f"　合同工期 {cd:.0f} 天　{tag}"
    o.append(f'<text x="{ML:.1f}" y="71" font-size="9" fill="#666">{esc(sub)}</text>')
    o.append(
        f'<text x="{W - MR:.1f}" y="34" font-size="9" fill="#666" text-anchor="end">'
        "编制依据：施工管理手册 2024 版《施工管理手册》3.4.3　JGJ/T 121</text>"
    )
    o.append(
        f'<text x="{W - MR:.1f}" y="50" font-size="9" fill="#666" text-anchor="end">'
        f"工作 {n} 项　关键工作 {sum(1 for t in ts if t.get('critical'))} 项</text>"
    )
    if ainfo:
        n_rel = sum(len(t.get("preds", [])) for t in ts)
        o.append(
            f'<text x="{W - MR:.1f}" y="65" font-size="9" fill="#666" text-anchor="end">'
            f"节点 {ainfo.get('n_node', 0)} 个　虚工作 {ainfo.get('n_dummy', 0)} 项　"
            f"逻辑关系 {n_rel} 条　关键线路 {cfg.get('critical_note', '见红线')}</text>"
        )

    # ---------------- 竖向时间网格
    _gap_drawn = set()
    v = 0.0
    while v <= tc + 1e-6:
        x = X(v)
        major = abs(v % (step * 5)) < 1e-6 or v == 0
        o.append(
            f'<line x1="{x:.2f}" y1="{TOP - 26:.1f}" x2="{x:.2f}" y2="{TOP + plot_h:.1f}" '
            f'stroke="{C_GRID if not major else C_GRID}" stroke-width="{1 if not major else 1.15}"/>'
        )
        v += step
    # 收尾一条
    o.append(
        f'<line x1="{X(tc):.2f}" y1="{TOP - 26:.1f}" x2="{X(tc):.2f}" y2="{TOP + plot_h:.1f}" '
        f'stroke="{C_AXIS}" stroke-width="1"/>'
    )

    # ---------------- 上下日历轴（上：年月＋日号；下：日号）
    def axis(y_base, up, show_day=True):
        o.append(
            f'<line x1="{ML:.1f}" y1="{y_base:.1f}" x2="{X(tc):.2f}" y2="{y_base:.1f}" '
            f'stroke="{C_AXIS}" stroke-width="1"/>'
        )
        v = 0.0
        while v <= tc + 1e-6:
            x = X(v)
            o.append(
                f'<line x1="{x:.2f}" y1="{y_base:.1f}" x2="{x:.2f}" y2="{y_base + (-4 if up else 4):.1f}" '
                f'stroke="{C_AXIS}" stroke-width="0.9"/>'
            )
            if show_day:
                if start:
                    d = start + timedelta(days=int(v))
                    lab = f"{d.month}.{d.day}"
                else:
                    lab = f"{v:.0f}"
                # 间距不够就隔几个显示，避免日号挤成一团
                if v == 0 or (step * ppd) >= 24 or int(v / step) % _day_every == 0:
                    o.append(
                        f'<text x="{x:.2f}" y="{y_base + (-8 if up else 13):.1f}" font-size="7.2" '
                        f'fill="{C_AXIS}" text-anchor="middle">{lab}</text>'
                    )
            v += step
        # 月／年切换
        if start:
            for off, lb in _cal_ticks(start, tc):
                x = X(off)
                o.append(
                    f'<line x1="{x:.2f}" y1="{y_base:.1f}" x2="{x:.2f}" y2="{(TOP + plot_h) if not up else y_base + 3:.1f}" '
                    f'stroke="{C_AXIS}" stroke-width="0.9" stroke-dasharray="4,3"/>'
                )
                o.append(
                    f'<text x="{x + 2.5:.2f}" y="{y_base + (-20 if up else 26):.1f}" font-size="7.6" '
                    f'fill="#8A8A8A">{lb}</text>'
                )

    axis(TOP - 12, True, show_day=False)   # 上轴只标年月，避免与标题挤
    axis(TOP + plot_h + 6, False, show_day=True)  # 下轴标日号

    # ---------------- 分组色带（左侧）
    if groups:
        segs = []
        for i, t in enumerate(ts):
            key = t.get("stage") or t.get("cat") or ""
            if not segs or segs[-1][0] != key:
                segs.append([key, i, i])
            else:
                segs[-1][2] = i
        for k, (key, a, b) in enumerate(segs):
            y1, y2 = Y(a) - rh / 2, Y(b) + rh / 2
            o.append(
                f'<rect x="0" y="{y1:.2f}" width="{ML:.1f}" height="{y2 - y1:.2f}" '
                f'fill="{C_BAND[k % 2]}"/>'
            )
            o.append(
                f'<line x1="0" y1="{y1:.2f}" x2="{ML:.1f}" y2="{y1:.2f}" stroke="#D0D5DD" stroke-width="0.8"/>'
            )
            o.append(
                f'<line x1="{ML:.1f}" y1="{y1:.2f}" x2="{ML:.1f}" y2="{y2:.2f}" stroke="#C8CDD6" stroke-width="1"/>'
            )
            if key:
                cy = (y1 + y2) / 2
                o.append(
                    f'<text x="{ML / 2:.1f}" y="{cy:.1f}" font-size="9" font-weight="600" '
                    f'fill="#40506A" text-anchor="middle" '
                    f'transform="rotate(-90 {ML / 2:.1f} {cy:.1f})">{esc(key)}</text>'
                )

    # ---------------- 自由时差（默认不画，见 show_ff）
    if show_ff:
        for t in ts:
            ff = t.get("ff", 0) or 0
            if 0.5 < ff <= 40 and not t.get("_snk"):
                x1, x2 = X(t["ef"]), X(t["ef"] + ff)
                y = Y(t["row"])
                if x2 - x1 >= 4:
                    o.append(
                        f'<line x1="{x1:.2f}" y1="{y:.2f}" x2="{x2:.2f}" y2="{y:.2f}" '
                        f'stroke="{C_FF}" stroke-width="1.5" stroke-dasharray="1.2,2.6" '
                        f'stroke-linecap="round"/>'
                    )

    # ---------------- 虚工作：严格按 AOA 结构画，从源节点连到目标节点
    # 规矩：同一时刻的逻辑传递画成竖直细虚线；跨时刻的，先垂直到目标行再水平到目标列，
    # 水平段代表时差（等待），末端带小箭头。虚工作不带工期数字。
    def _arrow_head(x, y, dx, dy, col, size=4.6):
        if dx:
            s = 1 if dx > 0 else -1
            return (f'<path d="M{x:.2f},{y:.2f} l{-size * s:.2f},{-size * 0.48:.2f} '
                    f'l0,{size * 0.96:.2f} z" fill="{col}"/>')
        s = 1 if dy > 0 else -1
        return (f'<path d="M{x:.2f},{y:.2f} l{-size * 0.48:.2f},{-size * s:.2f} '
                f'l{size * 0.96:.2f},0 z" fill="{col}"/>')

    n_dummy_drawn = 0
    # 母线画法：同一源节点引出的所有虚工作，共用一条沿源行的水平线，
    # 到各自目标列再垂直落下。水平段因此不会横穿中间的每一行——
    # 这正是"先竖后横"画法看起来乱的根本原因。
    by_src = {}
    for a in arrows:
        if a.get("dummy"):
            by_src.setdefault(a["i"], []).append(a)

    for src, lst in by_src.items():
        y1 = Y(node_row.get(src, 0))
        x1 = X(nodes[src]["t"])
        down = any(Y(node_row.get(a["j"], 0)) > y1 for a in lst)
        yc = y1 + (rh * 0.44 if down else -rh * 0.44)
        o.append(f'<circle cx="{x1:.2f}" cy="{y1:.2f}" r="1.7" fill="{C_DUMMY}"/>')
        for a in lst:
            x2 = X(nodes[a["j"]]["t"])
            y2 = Y(node_row.get(a["j"], 0))
            if abs(y1 - y2) < 0.4 and abs(x1 - x2) < 0.4:
                continue
            n_dummy_drawn += 1
            if abs(x2 - x1) > 3.0:
                dy0 = 1 if y2 >= y1 else -1
                # 从节点沿源行让开半行，再走波形线到时差末端——每条只画自己的长度
                o.append(
                    f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x1:.2f}" y2="{yc:.2f}" '
                    f'stroke="{C_DUMMY}" stroke-width="0.8" stroke-dasharray="3,2.6"/>'
                )
                o.append(
                    f'<path d="{_wave_path(x1, x2, yc, amp=1.7, wl=7.0)}" fill="none" '
                    f'stroke="{C_WAVE}" stroke-width="0.8"/>'
                )
                y_start = yc
            else:
                y_start = y1
            dy = 1 if y2 > y1 else -1
            o.append(
                f'<line x1="{x2:.2f}" y1="{y_start:.2f}" x2="{x2:.2f}" y2="{y2 - 2.8 * dy:.2f}" '
                f'stroke="{C_DUMMY}" stroke-width="0.8" stroke-dasharray="3,2.6"/>'
            )
            o.append(_arrow_head(x2, y2, 0, dy, C_DUMMY))

    # ---------------- 工作箭线 + 文字
    for t in ts:
        y = Y(t["row"])
        x1, x2 = X(t["es"]), X(t["ef"])
        col = C_KEY if t.get("critical") else (
            C_BUY if t.get("cat") in BUY_CATS else
            C_CHK if t.get("cat") in CHK_CATS else C_WORK
        )
        # 箭线只用两色（关键红／非关键深灰），类别色只用在文字上——与本机样张一致
        line_c = C_KEY if t.get("critical") else "#3A3A3A"
        sw = 1.90 if t.get("critical") else 1.05
        if x2 - x1 < 1.2:
            x2 = x1 + 1.2
        o.append(
            f'<line x1="{x1:.2f}" y1="{y:.2f}" x2="{x2 - 0.6:.2f}" y2="{y:.2f}" '
            f'stroke="{line_c}" stroke-width="{sw}" stroke-linecap="round"/>'
        )
        # 箭头
        o.append(
            f'<path d="M{x2:.2f},{y:.2f} l-6.2,-2.9 l0,5.8 z" fill="{line_c}"/>'
        )
        # 名称：从箭尾起贴线上方，白描边（起点各异，天然错开不叠字）
        nm = t.get("name", "")
        fs = name_fs if rh >= 22 else max(6.6, name_fs - 1.4)
        lv = t.get("level") or 0
        mark = "◆ " if lv == 1 else ("◇ " if lv == 2 else "")
        nm = mark + _clip(nm, 168 - (14 if mark else 0), fs)
        weight = ' font-weight="600"' if t.get("critical") else ""
        tw = _name_w(nm, fs)
        right = x1 + 11 + tw > W - MR + 6      # 右边界外溢：改为右对齐到箭尾左侧
        tx = (x1 - 6) if right else (x1 + 11)
        anchor = "end" if right else "start"
        # 招采／设计类加淡紫底框——本机样张就是这么标的，一眼能分出"买/设计"与"干"
        if t.get("cat") in BUY_CATS:
            bx = (tx - tw - 3.5) if right else (tx - 3.5)
            o.append(
                f'<rect x="{bx:.2f}" y="{y - 4.6 - fs * 0.96:.2f}" width="{tw + 7:.2f}" '
                f'height="{fs * 1.26:.2f}" fill="#F5EDFA" stroke="#B98BD6" stroke-width="0.55"/>'
            )
        if mark:
            # 一级/二级节点在名称前加实心/空心菱形：时标图上一眼能认出"哪几条是节点级工作"
            o.append(
                f'<text x="{tx:.2f}" y="{y - 4.6:.2f}" font-size="{fs}" fill="{col}"{weight} '
                f'text-anchor="{anchor}" paint-order="stroke" stroke="#FFFFFF" stroke-width="2.8" '
                f'stroke-linejoin="round"><tspan fill="{C_LV1 if lv == 1 else C_LV2}">{esc(mark)}</tspan>'
                f'{esc(nm[len(mark):])}</text>'
            )
        else:
            o.append(
                f'<text x="{tx:.2f}" y="{y - 4.6:.2f}" font-size="{fs}" fill="{col}"{weight} '
                f'text-anchor="{anchor}" paint-order="stroke" stroke="#FFFFFF" stroke-width="2.8" '
                f'stroke-linejoin="round">{esc(nm)}</text>'
            )
        # 工期数字默认不画：时标图的箭线长度本身就是工期，
        # 行高 22px 时再塞一行小字只会跟下一行名称打架。要看数字加 --show-dur。
        if show_dur:
            o.append(
                f'<text x="{x1 + 1.5:.2f}" y="{y + 10.0:.2f}" font-size="6.8" fill="#8A8A8A">'
                f'{t["dur"]:.0f}d</text>'
            )
        # 共享节点跨行：同一事件编号落在别的行时，用细灰竖线引到本行（同号＝同一事件）
        for nid, xe in ((t.get("i"), x1), (t.get("j"), x2)):
            if nid in nodes:
                nr = node_row.get(nid, t["row"])
                if nr != t["row"]:
                    o.append(
                        f'<line x1="{xe:.2f}" y1="{Y(nr):.2f}" x2="{xe:.2f}" y2="{y:.2f}" '
                        f'stroke="#B9C0CC" stroke-width="0.75" stroke-dasharray="1.6,2.2"/>'
                    )
        # 节点圆圈 + 编号
        for xx, num in ((x1, t.get("i")), (x2, t.get("j"))):
            o.append(
                f'<circle cx="{xx:.2f}" cy="{y:.2f}" r="{6.4 if rh >= 22 else 5.6:.1f}" '
                f'fill="#FFFFFF" stroke="{C_KEY if t.get("critical") else C_NODE}" '
                f'stroke-width="{1.5 if t.get("critical") else 1.1}"/>'
            )
            if num is not None:
                o.append(
                    f'<text x="{xx + 6.8:.2f}" y="{y - 6.8:.2f}" font-size="7.0" fill="#777">'
                    f"{num}</text>"
                )

    # ---------------- 前锋线（检查日进度对比）
    if frontline:
        fl = frontline
        xf = X(float(fl.get("offset") or 0.0))
        y_top, y_bot = TOP - 8.0, TOP + plot_h + 8.0
        # 检查日竖参考线：虚线＋半透明，压不实箭线，避免被误读成逻辑关系
        o.append(
            f'<line x1="{xf:.2f}" y1="{y_top:.2f}" x2="{xf:.2f}" y2="{y_bot:.2f}" '
            f'stroke="{C_FRONT}" stroke-width="1.05" stroke-dasharray="5,3.4" opacity="0.72"/>'
        )
        lab = str(fl.get("check") or "")
        if lab:
            lab = "检查日 " + lab
            tw = _name_w(lab, 7.4) + 12
            o.append(
                f'<rect x="{xf - tw / 2:.2f}" y="{y_top - 16.5:.2f}" width="{tw:.2f}" '
                f'height="13.5" fill="#FFFFFF" stroke="{C_FRONT}" stroke-width="0.7" rx="2"/>'
            )
            o.append(
                f'<text x="{xf:.2f}" y="{y_top - 6.4:.2f}" font-size="7.4" fill="{C_FRONT}" '
                f'text-anchor="middle">{esc(lab)}</text>'
            )
        pts = [p for p in (fl.get("points") or []) if p.get("row") is not None]
        pts.sort(key=lambda p: int(p["row"]))
        # 折线：按行序把各工作实际进度点连起来。点落在检查日左侧＝滞后，右侧＝超前。
        if len(pts) > 1:
            d = " ".join(
                ("M" if i == 0 else "L") + f"{X(float(p['x_off'])):.2f} {Y(int(p['row'])):.2f}"
                for i, p in enumerate(pts)
            )
            o.append(
                f'<path d="{d}" fill="none" stroke="{C_FRONT}" stroke-width="1.85" '
                f'stroke-linejoin="round" stroke-linecap="round" opacity="0.88"/>'
            )
        for p in pts:
            xp = X(float(p["x_off"]))
            yp = Y(int(p["row"]))
            lag = p.get("lag")
            lag = float(lag) if isinstance(lag, (int, float)) else 0.0
            if p.get("state") == "done":
                col = C_AHEAD if lag < -0.5 else C_NODE
            else:
                col = C_LAG if lag > 0.5 else (C_AHEAD if lag < -0.5 else C_NODE)
            o.append(
                f'<circle cx="{xp:.2f}" cy="{yp:.2f}" r="{4.4 if rh >= 22 else 3.8:.1f}" '
                f'fill="{col}" stroke="#FFFFFF" stroke-width="1.15"/>'
            )
            if abs(lag) >= 0.5:
                o.append(
                    f'<text x="{xp + 6.6:.2f}" y="{yp - 4.6:.2f}" font-size="7.2" fill="{col}" '
                    f'paint-order="stroke" stroke="#FFFFFF" stroke-width="2.4" '
                    f'stroke-linejoin="round">{lag:+.0f}d</text>'
                )

    # ---------------- 图例（两行，避开右下角图签）
    if legend:
        items = [
            ("line", C_KEY, 2.15, "关键线路／关键工作"),
            ("line", "#3A3A3A", 1.10, "非关键工作"),
            ("dash", C_DUMMY, 0.9, "虚工作（竖虚线＝逻辑关系）"),
            ("wave", C_WAVE, 0.9, "波形线＝时差／等待"),
            ("circle", C_NODE, 1.1, "节点及编号（同号＝同一事件）"),
            ("text", C_LV1, 0, "◆ 一级节点（分部/验收/移交）"),
            ("text", C_LV2, 0, "◇ 二级节点（子分部/深化/准备）"),
            ("text", C_BUY, 0, "招采／设计类"),
            ("text", C_CHK, 0, "验收类"),
        ]
        if frontline:
            items.append(("dash", C_FRONT, 1.05, "前锋线（检查日进度）"))
        limit = W - MR - 380
        ly, lx = H - 76, ML
        for kind, c, w, lab in items:
            need = 30 + _name_w(lab, 8) + 18
            if lx + need > limit:
                ly, lx = ly + 18, ML
            if kind == "line":
                o.append(f'<line x1="{lx}" y1="{ly}" x2="{lx + 26}" y2="{ly}" stroke="{c}" stroke-width="{w}"/>')
            elif kind == "dash":
                o.append(f'<line x1="{lx}" y1="{ly}" x2="{lx + 26}" y2="{ly}" stroke="{c}" stroke-width="{w}" stroke-dasharray="3,2.4"/>')
            elif kind == "wave":
                o.append(f'<path d="{_wave_path(lx, lx + 26, ly, amp=2.2, wl=8.5)}" fill="none" '
                         f'stroke="{c}" stroke-width="{w}"/>')
            elif kind == "dot":
                o.append(f'<line x1="{lx}" y1="{ly}" x2="{lx + 26}" y2="{ly}" stroke="{c}" stroke-width="{w}" stroke-dasharray="1.2,2.6"/>')
            elif kind == "circle":
                o.append(f'<circle cx="{lx + 13}" cy="{ly}" r="5" fill="#fff" stroke="{c}" stroke-width="{w}"/>')
            else:
                o.append(f'<text x="{lx + 13}" y="{ly + 3}" font-size="8" fill="{c}" text-anchor="middle">A</text>')
            o.append(f'<text x="{lx + 32}" y="{ly + 3}" font-size="8" fill="#555">{esc(lab)}</text>')
            lx += need

    # ---------------- 图签（右下）
    bw, bh = 352, 62
    bx, by = W - MR - bw, H - bh - 26
    o.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="none" stroke="#8A8A8A" stroke-width="0.9"/>')
    o.append(f'<line x1="{bx}" y1="{by + 21}" x2="{bx + bw}" y2="{by + 21}" stroke="#8A8A8A" stroke-width="0.7"/>')
    o.append(f'<line x1="{bx}" y1="{by + 41}" x2="{bx + bw}" y2="{by + 41}" stroke="#8A8A8A" stroke-width="0.7"/>')
    o.append(f'<line x1="{bx + 176}" y1="{by}" x2="{bx + 176}" y2="{by + bh}" stroke="#8A8A8A" stroke-width="0.7"/>')
    who = cfg.get("resp", {}) or {}
    o.append(f'<text x="{bx + 6}" y="{by + 14}" font-size="8" fill="#333">编制：{esc(who.get("项目经理") or "【待填】")}</text>')
    o.append(f'<text x="{bx + 182}" y="{by + 14}" font-size="8" fill="#333">审核：{esc(who.get("项目总工程师") or "【待填】")}</text>')
    o.append(f'<text x="{bx + 6}" y="{by + 34}" font-size="8" fill="#333">图号：{esc(sheet_note or "SCH-NET-01")}</text>')
    o.append(f'<text x="{bx + 182}" y="{by + 34}" font-size="8" fill="#333">单位：某施工企业</text>')
    o.append(f'<text x="{bx + 6}" y="{by + 54}" font-size="8" fill="#333">日期：{date.today().isoformat()}</text>')
    o.append(f'<text x="{bx + 182}" y="{by + 54}" font-size="8" fill="#333">幅面：A3 横向</text>')

    o.append("</svg>")
    stat = {"rows": n, "w": round(W), "h": round(H), "ppd": round(ppd, 2),
            "grid_step": step, "a3_overflow_h": round(H - A3H)}
    return "\n".join(o), stat
