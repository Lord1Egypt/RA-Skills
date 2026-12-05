# -*- coding: utf-8 -*-
"""统一深度投研报告 · 内联 SVG 图表库（0 外部依赖，打印/PDF 安全）
涨=红 #C1272D 跌=绿 #1E8449（A股惯例）
"""
import html as _html

PAL = {
    "ink": "#0B2545", "ink2": "#13315C", "muted": "#64748B",
    "line": "#D9E2EC", "band": "#EEF3F8", "paper": "#FFFFFF",
    "gold": "#C9A227", "up": "#C1272D", "down": "#1E8449",
    "blue": "#1D4E89", "blue2": "#4A7FB5", "blue3": "#8FB3D9",
    "teal": "#0F766E", "amber": "#B45309", "violet": "#6D28D9",
    "grey": "#94A3B8", "rose": "#FBE9EA", "mint": "#E8F3EC",
    "sand": "#F7F3E9",
}
UP, DOWN = PAL["up"], PAL["down"]


def esc(s):
    return _html.escape(str(s), quote=True)


def _svg(w, h, body):
    return (f'<svg class="chart" viewBox="0 0 {w} {h}" '
            f'xmlns="http://www.w3.org/2000/svg" role="img" '
            f'preserveAspectRatio="xMidYMid meet">{body}</svg>')


def fig(title, svg, source="", note="", num=""):
    n = f'<span class="fignum">图 {num}</span>' if num else ""
    s = f'<div class="figsrc">资料来源：{esc(source)}</div>' if source else ""
    t = f'<div class="fignote">{note}</div>' if note else ""
    return (f'<figure class="fig"><figcaption>{n}{esc(title)}</figcaption>'
            f'<div class="figbody">{svg}</div>{s}{t}</figure>')


def _txt(x, y, s, size=11, fill=None, anchor="start", weight="normal", family=None):
    f = fill or PAL["ink"]
    fam = f' font-family="{family}"' if family else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{f}" '
            f'text-anchor="{anchor}" font-weight="{weight}"{fam}>{esc(s)}</text>')


def _fmt(v, fmt=None):
    if fmt:
        return fmt(v)
    if isinstance(v, float):
        return f"{v:,.2f}" if abs(v) < 100 else f"{v:,.0f}"
    return f"{v:,}" if isinstance(v, int) else str(v)


# ---------------------------------------------------------------- 横向条形
def bar_h(items, width=660, row_h=27, label_w=140, unit="", fmt=None,
          pos_color=None, neg_color=None, band=None, title=""):
    """items: [(label, value, color?)]，支持负值（零轴居中）"""
    pc, nc = pos_color or UP, neg_color or DOWN
    vals = [it[1] for it in items]
    vmin, vmax = min(0, min(vals)), max(0, max(vals))
    if vmax == vmin:
        vmax = vmin + 1
    if band:
        vmin, vmax = min(vmin, band[0]), max(vmax, band[1])
    span = vmax - vmin
    px, pw = label_w + 12, width - label_w - 12 - 74
    zero = px + (0 - vmin) / span * pw
    h = 26 + row_h * len(items) + 20
    b = [f'<rect x="0" y="0" width="{width}" height="{h}" fill="{PAL["paper"]}"/>']
    # 网格
    for i in range(5):
        gx = px + pw * i / 4
        b.append(f'<line x1="{gx:.1f}" y1="16" x2="{gx:.1f}" y2="{h-22:.1f}" '
                 f'stroke="{PAL["line"]}" stroke-width="1" stroke-dasharray="2,3"/>')
    b.append(f'<line x1="{zero:.1f}" y1="16" x2="{zero:.1f}" y2="{h-22:.1f}" '
             f'stroke="{PAL["ink2"]}" stroke-width="1.2"/>')
    for i, it in enumerate(items):
        lab, v = it[0], it[1]
        col = it[2] if len(it) > 2 and it[2] else (pc if v >= 0 else nc)
        y = 22 + i * row_h
        bh = row_h - 11
        vx = px + (v - vmin) / span * pw if False else zero + (v / span) * pw
        x0, x1 = min(zero, vx), max(zero, vx)
        b.append(_txt(label_w, y + bh - 2, lab, 10.5, PAL["ink"], "end"))
        b.append(f'<rect x="{x0:.1f}" y="{y:.1f}" width="{max(1.2,x1-x0):.1f}" '
                 f'height="{bh}" fill="{col}" rx="1.5"/>')
        tx = x1 + 5 if v >= 0 else x0 - 5
        anc = "start" if v >= 0 else "end"
        b.append(_txt(tx, y + bh - 2, _fmt(v, fmt), 10, col, anc, "600"))
    if unit:
        b.append(_txt(width - 4, h - 4, unit, 9, PAL["muted"], "end"))
    return _svg(width, h, "".join(b))


# ---------------------------------------------------------------- 折线 / 多系列
def line_chart(labels, series, width=660, height=250, fmt=None,
               ymin=None, ymax=None, hline=None, hline_label="",
               area=False, colors=None, legend=True, ylabel=""):
    """series: [(name, [values...], color?)]"""
    cs = colors or [PAL["blue"], UP, PAL["teal"], PAL["gold"], PAL["violet"]]
    allv = [v for _, vs, *_ in series for v in vs if v is not None]
    lo = ymin if ymin is not None else min(allv)
    hi = ymax if ymax is not None else max(allv)
    pad = (hi - lo) * 0.18 or 1
    lo, hi = lo - pad, hi + pad
    L, R, T, B = 52, 18, 20 if legend else 14, 34
    pw, ph = width - L - R, height - T - B
    span = hi - lo or 1

    def X(i):
        return L + (pw * i / max(1, len(labels) - 1))

    def Y(v):
        return T + ph - (v - lo) / span * ph

    b = [f'<rect x="0" y="0" width="{width}" height="{height}" fill="{PAL["paper"]}"/>']
    for i in range(5):
        gy = T + ph * i / 4
        gv = hi - span * i / 4
        b.append(f'<line x1="{L}" y1="{gy:.1f}" x2="{L+pw}" y2="{gy:.1f}" '
                 f'stroke="{PAL["line"]}" stroke-width="1" stroke-dasharray="2,3"/>')
        b.append(_txt(L - 7, gy + 3.5, _fmt(gv, fmt or (lambda x: f"{x:.1f}")),
                      9.5, PAL["muted"], "end"))
    if hline is not None:
        hy = Y(hline)
        b.append(f'<line x1="{L}" y1="{hy:.1f}" x2="{L+pw}" y2="{hy:.1f}" '
                 f'stroke="{PAL["gold"]}" stroke-width="1.4" stroke-dasharray="5,3"/>')
        if hline_label:
            b.append(_txt(L + pw - 3, hy - 4, hline_label, 9, PAL["gold"], "end", "600"))
    for si, s in enumerate(series):
        name, vals = s[0], s[1]
        col = s[2] if len(s) > 2 and s[2] else cs[si % len(cs)]
        pts = [(X(i), Y(v)) for i, v in enumerate(vals) if v is not None]
        if not pts:
            continue
        if area and len(pts) > 1:
            d = f'M {pts[0][0]:.1f},{Y(lo):.1f} ' + " ".join(
                f'L {x:.1f},{y:.1f}' for x, y in pts) + f' L {pts[-1][0]:.1f},{Y(lo):.1f} Z'
            b.append(f'<path d="{d}" fill="{col}" opacity="0.10"/>')
        b.append('<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) +
                 f'" fill="none" stroke="{col}" stroke-width="2.2" '
                 f'stroke-linejoin="round" stroke-linecap="round"/>')
        for x, y in pts:
            b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{PAL["paper"]}" '
                     f'stroke="{col}" stroke-width="1.8"/>')
        if len(pts) <= 12:
            for i, (x, y) in enumerate(pts):
                v = [v for v in vals if v is not None][i]
                b.append(_txt(x, y - 9, _fmt(v, fmt), 9, col, "middle", "600"))
    for i, lab in enumerate(labels):
        b.append(_txt(X(i), height - 10, lab, 9.5, PAL["muted"], "middle"))
    if legend:
        lx = L
        for si, s in enumerate(series):
            col = s[2] if len(s) > 2 and s[2] else cs[si % len(cs)]
            b.append(f'<rect x="{lx}" y="2" width="10" height="3" fill="{col}" rx="1"/>')
            b.append(_txt(lx + 14, 7, s[0], 9.5, PAL["ink2"]))
            lx += 20 + len(s[0]) * 8.5
    if ylabel:
        b.append(_txt(2, 11, ylabel, 9, PAL["muted"]))
    return _svg(width, height, "".join(b))


# ---------------------------------------------------------------- 分组柱
def grouped_bars(groups, series, width=660, height=250, fmt=None, unit="",
                 colors=None, zero_line=True):
    """groups: [names]; series: [(name, [values], color?)]"""
    cs = colors or [PAL["blue"], UP, PAL["gold"], PAL["teal"]]
    allv = [v for _, vs, *_ in series for v in vs]
    lo, hi = min(0, min(allv)), max(0, max(allv))
    pad = (hi - lo) * 0.15 or 1
    lo, hi = lo - pad * (0 if lo == 0 else 1), hi + pad
    L, R, T, B = 50, 16, 26, 44
    pw, ph = width - L - R, height - T - B
    span = hi - lo or 1
    zy = T + ph - (0 - lo) / span * ph
    gw = pw / len(groups)
    n = len(series)
    bw = min(34, gw * 0.72 / n)
    b = [f'<rect width="{width}" height="{height}" fill="{PAL["paper"]}"/>']
    for i in range(5):
        gy = T + ph * i / 4
        b.append(f'<line x1="{L}" y1="{gy:.1f}" x2="{L+pw}" y2="{gy:.1f}" '
                 f'stroke="{PAL["line"]}" stroke-dasharray="2,3"/>')
        b.append(_txt(L - 6, gy + 3.5, f"{hi - span*i/4:.0f}", 9.5, PAL["muted"], "end"))
    b.append(f'<line x1="{L}" y1="{zy:.1f}" x2="{L+pw}" y2="{zy:.1f}" '
             f'stroke="{PAL["ink2"]}" stroke-width="1.2"/>')
    for gi, g in enumerate(groups):
        gx = L + gi * gw
        for si, s in enumerate(series):
            v = s[1][gi]
            col = s[2] if len(s) > 2 and s[2] else cs[si % len(cs)]
            x = gx + gw / 2 - n * bw / 2 + si * bw + bw * 0.08
            w = bw * 0.84
            yv = T + ph - (v - lo) / span * ph
            y0, y1 = min(zy, yv), max(zy, yv)
            b.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{w:.1f}" '
                     f'height="{max(1,y1-y0):.1f}" fill="{col}" rx="1.5"/>')
            ty = y0 - 4 if v >= 0 else y1 + 10
            b.append(_txt(x + w / 2, ty, _fmt(v, fmt), 8.8, col, "middle", "600"))
        b.append(_txt(gx + gw / 2, height - 24, g, 10, PAL["ink"], "middle", "600"))
        b.append(_txt(gx + gw / 2, height - 10, "", 9, PAL["muted"], "middle"))
    lx = L
    for si, s in enumerate(series):
        col = s[2] if len(s) > 2 and s[2] else cs[si % len(cs)]
        b.append(f'<rect x="{lx}" y="4" width="10" height="3" fill="{col}" rx="1"/>')
        b.append(_txt(lx + 14, 9, s[0], 9.5, PAL["ink2"]))
        lx += 24 + len(s[0]) * 8.5
    if unit:
        b.append(_txt(width - 3, 11, unit, 9, PAL["muted"], "end"))
    return _svg(width, height, "".join(b))


# ---------------------------------------------------------------- 分位点阵量尺
def dot_scale(items, width=660, row_h=34, title=""):
    """items: [(label, pct 0-100, note?)]"""
    L, R = 168, 64
    pw = width - L - R
    h = 30 + row_h * len(items) + 20
    b = [f'<rect width="{width}" height="{h}" fill="{PAL["paper"]}"/>']
    for i in range(6):
        gx = L + pw * i / 5
        b.append(f'<line x1="{gx:.1f}" y1="18" x2="{gx:.1f}" y2="{h-24:.1f}" '
                 f'stroke="{PAL["line"]}" stroke-dasharray="2,3"/>')
        b.append(_txt(gx, h - 8, f"{i*20}", 9, PAL["muted"], "middle"))
    b.append(f'<rect x="{L+pw*0.0:.1f}" y="18" width="{pw*0.25:.1f}" height="{h-42:.1f}" '
             f'fill="{PAL["mint"]}" opacity="0.45"/>')
    b.append(f'<rect x="{L+pw*0.75:.1f}" y="18" width="{pw*0.25:.1f}" height="{h-42:.1f}" '
             f'fill="{PAL["rose"]}" opacity="0.45"/>')
    for i, it in enumerate(items):
        lab, pct = it[0], it[1]
        note = it[2] if len(it) > 2 else ""
        y = 30 + i * row_h + 8
        b.append(_txt(L - 10, y + 4, lab, 10.5, PAL["ink"], "end"))
        b.append(f'<line x1="{L}" y1="{y:.1f}" x2="{L+pw}" y2="{y:.1f}" '
                 f'stroke="{PAL["line"]}" stroke-width="3" stroke-linecap="round"/>')
        cx = L + pw * max(0, min(100, pct)) / 100
        col = DOWN if pct < 25 else (UP if pct >= 75 else PAL["amber"])
        b.append(f'<circle cx="{cx:.1f}" cy="{y:.1f}" r="6.5" fill="{col}" '
                 f'stroke="{PAL["paper"]}" stroke-width="2"/>')
        b.append(_txt(L + pw + 8, y + 4, f"{pct:.1f}%", 10, col, "start", "700"))
        if note:
            b.append(_txt(L + pw + 8, y + 15, note, 8.5, PAL["muted"]))
    b.append(_txt(L, 12, "低估区 ≤25%", 9, DOWN))
    b.append(_txt(L + pw, 12, "高估区 ≥75%", 9, UP, "end"))
    return _svg(width, h, "".join(b))


# ---------------------------------------------------------------- 漏斗
def funnel(stages, width=660, row_h=46, unit="只"):
    """stages: [(label, count, note?)]"""
    mx = max(s[1] for s in stages) or 1
    L, R = 116, 200
    pw = width - L - R
    h = 24 + row_h * len(stages) + 12
    b = [f'<rect width="{width}" height="{h}" fill="{PAL["paper"]}"/>']
    cols = [PAL["blue"], PAL["blue2"], PAL["teal"], PAL["gold"], PAL["violet"]]
    for i, s in enumerate(stages):
        lab, cnt = s[0], s[1]
        note = s[2] if len(s) > 2 else ""
        w = pw * (cnt / mx) if cnt else 2
        y = 12 + i * row_h
        col = cols[i % len(cols)]
        b.append(f'<rect x="{L}" y="{y:.1f}" width="{max(2,w):.1f}" height="{row_h-10}" '
                 f'fill="{col}" rx="2" opacity="{0.95 - i*0.09:.2f}"/>')
        b.append(_txt(L - 10, y + (row_h-10)/2 + 4, lab, 10.5, PAL["ink"], "end", "600"))
        b.append(_txt(L + 8, y + (row_h-10)/2 + 4, f"{cnt} {unit}", 11, "white", "start", "700"))
        if note:
            b.append(_txt(L + pw + 12, y + (row_h-10)/2 + 4, note, 9.5, PAL["muted"]))
    return _svg(width, h, "".join(b))


# ---------------------------------------------------------------- 2x2 象限
def quadrant(points, xlab, ylab, width=660, height=330,
             xlabels=("低", "高"), ylabels=("低", "高")):
    """points: [(name, x 0-1, y 0-1, color?)]"""
    L, R, T, B = 60, 26, 24, 46
    pw, ph = width - L - R, height - T - B
    b = [f'<rect width="{width}" height="{height}" fill="{PAL["paper"]}"/>',
         f'<rect x="{L}" y="{T}" width="{pw}" height="{ph}" fill="{PAL["band"]}" '
         f'stroke="{PAL["line"]}"/>',
         f'<rect x="{L+pw/2}" y="{T}" width="{pw/2}" height="{ph/2}" fill="{PAL["rose"]}" opacity="0.35"/>',
         f'<rect x="{L}" y="{T+ph/2}" width="{pw/2}" height="{ph/2}" fill="{PAL["mint"]}" opacity="0.30"/>',
         f'<line x1="{L+pw/2}" y1="{T}" x2="{L+pw/2}" y2="{T+ph}" stroke="{PAL["ink2"]}" stroke-dasharray="4,3"/>',
         f'<line x1="{L}" y1="{T+ph/2}" x2="{L+pw}" y2="{T+ph/2}" stroke="{PAL["ink2"]}" stroke-dasharray="4,3"/>']
    for i, p in enumerate(points):
        name, x, y = p[0], p[1], p[2]
        col = p[3] if len(p) > 3 else PAL["blue"]
        cx, cy = L + pw * x, T + ph * (1 - y)
        b.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="{col}" '
                 f'stroke="white" stroke-width="2"/>')
        b.append(_txt(cx + 10, cy + 3.5, name, 9.5, PAL["ink"], "start", "600"))
    b.append(_txt(L + pw / 2, height - 12, xlab, 10, PAL["ink2"], "middle", "600"))
    b.append(_txt(12, T + ph / 2, ylab, 10, PAL["ink2"], "middle", "600"))
    b.append(_txt(L + 4, height - 12, xlabels[0], 9, PAL["muted"]))
    b.append(_txt(L + pw - 4, height - 12, xlabels[1], 9, PAL["muted"], "end"))
    b.append(_txt(L - 8, T + 10, ylabels[1], 9, PAL["muted"], "end"))
    b.append(_txt(L - 8, T + ph - 2, ylabels[0], 9, PAL["muted"], "end"))
    return _svg(width, height, "".join(b))


# ---------------------------------------------------------------- 流程链路
def flow(nodes, width=660, node_w=None, height=126):
    """nodes: [(label, sub?, color?)]"""
    n = len(nodes)
    gap = 16
    nw = node_w or (width - gap * (n - 1)) / n
    b = [f'<rect width="{width}" height="{height}" fill="{PAL["paper"]}"/>']
    for i, nd in enumerate(nodes):
        lab = nd[0]
        sub = nd[1] if len(nd) > 1 else ""
        col = nd[2] if len(nd) > 2 else PAL["blue"]
        x = i * (nw + gap)
        y = 24
        b.append(f'<rect x="{x:.1f}" y="{y}" width="{nw:.1f}" height="64" rx="4" '
                 f'fill="{col}" opacity="0.10" stroke="{col}" stroke-width="1.2"/>')
        b.append(_txt(x + nw / 2, y + 26, lab, 10.5, PAL["ink"], "middle", "700"))
        if sub:
            b.append(_txt(x + nw / 2, y + 44, sub, 9, PAL["muted"], "middle"))
        if i < n - 1:
            ax = x + nw + 2
            b.append(f'<line x1="{ax:.1f}" y1="{y+32}" x2="{ax+gap-4:.1f}" y2="{y+32}" '
                     f'stroke="{PAL["gold"]}" stroke-width="2" marker-end="url(#arw)"/>')
    b.insert(1, f'<defs><marker id="arw" markerWidth="7" markerHeight="7" refX="6" refY="3.5" '
                f'orient="auto"><polygon points="0 0, 7 3.5, 0 7" fill="{PAL["gold"]}"/></marker></defs>')
    return _svg(width, height, "".join(b))


# ---------------------------------------------------------------- 堆叠条
def stack_bar(parts, width=660, height=96, title=""):
    """parts: [(label, value, color?)] 单条 100% 堆叠"""
    cs = [PAL["blue"], PAL["gold"], PAL["teal"], PAL["violet"], PAL["blue2"], PAL["amber"]]
    tot = sum(p[1] for p in parts) or 1
    L, R, T = 16, 16, 30
    pw = width - L - R
    b = [f'<rect width="{width}" height="{height}" fill="{PAL["paper"]}"/>']
    x = L
    for i, p in enumerate(parts):
        lab, v = p[0], p[1]
        col = p[2] if len(p) > 2 else cs[i % len(cs)]
        w = pw * v / tot
        b.append(f'<rect x="{x:.1f}" y="{T}" width="{max(0.5,w):.1f}" height="34" fill="{col}"/>')
        if w > 42:
            b.append(_txt(x + w / 2, T + 21, f"{v:.1f}", 9.5, "white", "middle", "700"))
        x += w
    lx = L
    for i, p in enumerate(parts):
        col = p[2] if len(p) > 2 else cs[i % len(cs)]
        b.append(f'<rect x="{lx}" y="{height-14}" width="9" height="9" fill="{col}" rx="1"/>')
        b.append(_txt(lx + 13, height - 6, f"{p[0]} {p[1]:.1f}", 9, PAL["ink2"]))
        lx += 22 + len(p[0]) * 9 + 26
    return _svg(width, height, "".join(b))


# ---------------------------------------------------------------- 阶梯连板
def ladder(steps, width=660, row_h=44):
    """steps: [(boards, [names])] 由高到低"""
    h = 24 + row_h * len(steps) + 14
    b = [f'<rect width="{width}" height="{h}" fill="{PAL["paper"]}"/>']
    for i, (bd, names) in enumerate(steps):
        y = 12 + i * row_h
        col = UP if bd >= 4 else (PAL["gold"] if bd == 3 else PAL["blue2"])
        bw = 46 + bd * 26
        b.append(f'<rect x="20" y="{y}" width="{bw}" height="{row_h-10}" fill="{col}" '
                 f'rx="2" opacity="{0.92 - i*0.10:.2f}"/>')
        b.append(_txt(28, y + (row_h-10)/2 + 4, f"{bd} 板", 10.5, "white", "start", "700"))
        b.append(_txt(20 + bw + 14, y + (row_h-10)/2 - 1, " · ".join(names), 10.5, PAL["ink"]))
        b.append(_txt(20 + bw + 14, y + (row_h-10)/2 + 11, f"{len(names)} 只", 9, PAL["muted"]))
    return _svg(width, h, "".join(b))


# ---------------------------------------------------------------- 热力矩阵
def heat_matrix(rows, cols, values, width=660, cell_h=30, fmt=None):
    """values[i][j] 数值 0-100，用于分位/强度着色"""
    L = 132
    cw = (width - L - 8) / len(cols)
    h = 40 + cell_h * len(rows)
    b = [f'<rect width="{width}" height="{h}" fill="{PAL["paper"]}"/>']
    for j, c in enumerate(cols):
        b.append(_txt(L + j * cw + cw / 2, 24, c, 9.5, PAL["ink2"], "middle", "700"))
    for i, r in enumerate(rows):
        y = 32 + i * cell_h
        b.append(_txt(L - 8, y + cell_h/2 + 3.5, r, 9.5, PAL["ink"], "end", "600"))
        for j, v in enumerate(values[i]):
            if v is None:
                col, txt = PAL["band"], "—"
            else:
                t = max(0, min(1, v / 100))
                col = f"rgba(193,39,45,{0.08+0.72*t:.2f})" if v >= 50 else f"rgba(30,132,73,{0.08+0.55*(1-t):.2f})"
                txt = _fmt(v, fmt) if fmt else f"{v:.1f}"
            b.append(f'<rect x="{L+j*cw+1:.1f}" y="{y+1}" width="{cw-2:.1f}" '
                     f'height="{cell_h-2}" fill="{col}" rx="2"/>')
            b.append(_txt(L + j*cw + cw/2, y + cell_h/2 + 3.5, txt, 9.5,
                          PAL["ink"], "middle", "600"))
    return _svg(width, h, "".join(b))


# ---------------------------------------------------------------- 环形 / 命中率
def donut(parts, width=660, height=190, center_title="", center_sub=""):
    """parts: [(label, value, color?)]"""
    import math
    cs = [UP, PAL["gold"], PAL["blue"], DOWN, PAL["grey"]]
    tot = sum(p[1] for p in parts) or 1
    cx, cy, r, thick = 110, height/2, 66, 24
    b = [f'<rect width="{width}" height="{height}" fill="{PAL["paper"]}"/>']
    ang = -90.0
    for i, p in enumerate(parts):
        col = p[2] if len(p) > 2 else cs[i % len(cs)]
        frac = p[1] / tot
        a2 = ang + 360 * frac
        large = 1 if (a2 - ang) > 180 else 0
        x1, y1 = cx + r*math.cos(math.radians(ang)), cy + r*math.sin(math.radians(ang))
        x2, y2 = cx + r*math.cos(math.radians(a2)), cy + r*math.sin(math.radians(a2))
        ri = r - thick
        xi1, yi1 = cx + ri*math.cos(math.radians(a2)), cy + ri*math.sin(math.radians(a2))
        xi2, yi2 = cx + ri*math.cos(math.radians(ang)), cy + ri*math.sin(math.radians(ang))
        d = (f'M {x1:.1f},{y1:.1f} A {r},{r} 0 {large} 1 {x2:.1f},{y2:.1f} '
             f'L {xi1:.1f},{yi1:.1f} A {ri},{ri} 0 {large} 0 {xi2:.1f},{yi2:.1f} Z')
        b.append(f'<path d="{d}" fill="{col}" stroke="white" stroke-width="1.5"/>')
        ang = a2
    b.append(_txt(cx, cy - 2, center_title, 17, PAL["ink"], "middle", "700"))
    b.append(_txt(cx, cy + 16, center_sub, 9.5, PAL["muted"], "middle"))
    lx = 230
    for i, p in enumerate(parts):
        col = p[2] if len(p) > 2 else cs[i % len(cs)]
        y = 34 + i * 26
        b.append(f'<rect x="{lx}" y="{y-9}" width="11" height="11" fill="{col}" rx="2"/>')
        b.append(_txt(lx + 18, y, p[0], 10.5, PAL["ink"]))
        b.append(_txt(width - 12, y, f"{p[1]}", 11, col, "end", "700"))
    return _svg(width, height, "".join(b))
