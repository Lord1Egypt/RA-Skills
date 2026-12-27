#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dataviz.py — 0.58 数据可视化语法(Paper & Ink)。

零依赖、确定性 SVG:
- line_chart / area_chart:直接标注末端值,不设图例;3–4 条 hairline 刻度。
- sparkline:无坐标轴,末端一点强调,适合小倍数与行内趋势。
- 所有图带 role="img" + title/desc;数据表作为回退在页面中给出。
- 只允许 ink/accent 两种图形色;面积用墨色低透明,强调只给一个数据点。
"""
import argparse
import math
import re
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from art_direction import paper_ink, print_css, mobile_css  # noqa: E402

FONTS = {
    "serif": '"Songti SC","Noto Serif CJK SC","Noto Serif SC","Source Han Serif SC","STSong","SimSun","LXGW WenKai","AR PL UKai CN",Georgia,serif',
    "sans": '"PingFang SC","Noto Sans CJK SC","Noto Sans SC","Microsoft YaHei","Source Han Sans SC","Segoe UI",sans-serif',
    "mono": '"SF Mono","JetBrains Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace',
}


def _color(c):
    """接受 F3E7D4 或 #F3E7D4;SVG 属性必须是合法色值。"""
    c = str(c).strip()
    if re.fullmatch(r"[0-9a-fA-F]{3,8}", c):
        return "#" + c
    return c


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _fmt(v, unit=""):
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v))}{unit}"
    return f"{v:.1f}{unit}"


def nice_scale(vmin, vmax, n=4):
    """返回 (lo, hi, ticks):步长取 1/2/2.5/5/10 × 10^n。"""
    if vmax <= vmin:
        vmax = vmin + 1
    raw = (vmax - vmin) / max(n - 1, 1)
    mag = 10 ** math.floor(math.log10(raw))
    step = 10 * mag
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            step = m * mag
            break
    lo = math.floor(vmin / step) * step
    hi = math.ceil(vmax / step) * step
    ticks = []
    v = lo
    while v <= hi + 1e-9:
        ticks.append(v)
        v += step
    return lo, hi, ticks


def _desc(values, labels, unit):
    return "；".join(f"{lab} {_fmt(v, unit)}" for lab, v in zip(labels, values)) + "。"


def _geometry(values, labels, width, height, unit, y_zero, pad):
    vmin, vmax = min(values), max(values)
    if y_zero:
        vmin = min(0, vmin)
    lo, hi, ticks = nice_scale(vmin, vmax)
    pl, pr, pt, pb = pad
    x0, x1 = pl, width - pr
    y0, y1 = pt, height - pb
    n = max(len(values) - 1, 1)
    xs = [x0 + (x1 - x0) * i / n for i in range(len(values))]
    ys = [y1 - (v - lo) / (hi - lo) * (y1 - y0) for v in values]
    return dict(lo=lo, hi=hi, ticks=ticks, x0=x0, x1=x1, y0=y0, y1=y1,
                xs=xs, ys=ys)


def _svg_open(idp, title, desc, width, height):
    return (f'<svg class="viz-svg" role="img" aria-labelledby="{idp}-t {idp}-d" '
            f'viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'preserveAspectRatio="xMidYMid meet">'
            f'<title id="{idp}-t">{_esc(title)}</title>'
            f'<desc id="{idp}-d">{_esc(desc)}</desc>')


def _axes(g, labels, width, height, ink, muted, unit, idp):
    out = []
    for t in g["ticks"]:
        y = g["y1"] - (t - g["lo"]) / (g["hi"] - g["lo"]) * (g["y1"] - g["y0"])
        out.append(f'<line x1="{g["x0"]:.1f}" y1="{y:.1f}" x2="{g["x1"]:.1f}" y2="{y:.1f}" '
                   f'stroke="{ink}" stroke-opacity=".14"/>')
        out.append(f'<text x="{g["x0"] - 10:.1f}" y="{y + 3.5:.1f}" text-anchor="end" '
                   f'fill="{muted}" font-size="12" font-family="SF Mono,Consolas,monospace">'
                   f'{_fmt(t, unit)}</text>')
    idx = [0, len(labels) - 1] if len(labels) > 3 else list(range(len(labels)))
    for i in idx:
        anchor = "start" if i == 0 else ("end" if i == len(labels) - 1 else "middle")
        out.append(f'<text x="{g["xs"][i]:.1f}" y="{height - 8:.1f}" text-anchor="{anchor}" '
                   f'fill="{muted}" font-size="12" font-family="SF Mono,Consolas,monospace">'
                   f'{_esc(labels[i])}</text>')
    return "".join(out)


def line_chart(values, labels, *, width=720, height=300, ink="#1f1b16",
               muted="#6d675c", accent="#a4344a", unit="", title="趋势",
               desc="", y_zero=False, idp="lv", end_label=None,
               pad=(46, 78, 24, 30)):
    """折线图:直接标注末端值,不设图例;返回 SVG 字符串。"""
    if len(values) != len(labels) or not values:
        raise ValueError("values/labels 长度不一致或为空")
    ink, muted, accent = _color(ink), _color(muted), _color(accent)
    g = _geometry(values, labels, width, height, unit, y_zero, pad)
    if not desc:
        desc = _desc(values, labels, unit)
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in zip(g["xs"], g["ys"]))
    out = [_svg_open(idp, title, desc, width, height), _axes(g, labels, width, height, ink, muted, unit, idp)]
    out.append(f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="1.5" '
               f'stroke-linejoin="round" stroke-linecap="round"/>')
    for x, y in zip(g["xs"], g["ys"]):
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.1" fill="{ink}"/>')
    lx, ly = g["xs"][-1], g["ys"][-1]
    lab = end_label if end_label is not None else _fmt(values[-1], unit)
    dy = -10 if ly > g["y0"] + 16 else 18
    out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.4" fill="{accent}"/>')
    out.append(f'<text x="{lx + 12:.1f}" y="{ly + dy:.1f}" fill="{ink}" font-size="13" '
               f'font-weight="600" font-family="SF Mono,Consolas,monospace" '
               f'font-variant-numeric="tabular-nums">{_esc(lab)}</text>')
    out.append("</svg>")
    return "".join(out)


def area_chart(values, labels, *, width=720, height=300, ink="#1f1b16",
               muted="#6d675c", accent="#a4344a", unit="", title="累计",
               desc="", y_zero=True, idp="av", pad=(46, 78, 24, 30)):
    """面积图:墨色低透明填充(不抢强调),线条墨色,末端一点强调。"""
    if len(values) != len(labels) or not values:
        raise ValueError("values/labels 长度不一致或为空")
    ink, muted, accent = _color(ink), _color(muted), _color(accent)
    g = _geometry(values, labels, width, height, unit, y_zero, pad)
    if not desc:
        desc = _desc(values, labels, unit)
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in zip(g["xs"], g["ys"]))
    area = (f"M{g['xs'][0]:.1f} {g['y1']:.1f} L"
            + " L".join(f"{x:.1f} {y:.1f}" for x, y in zip(g["xs"], g["ys"]))
            + f" L{g['xs'][-1]:.1f} {g['y1']:.1f} Z")
    out = [_svg_open(idp, title, desc, width, height), _axes(g, labels, width, height, ink, muted, unit, idp)]
    out.append(f'<path d="{area}" fill="{ink}" fill-opacity=".07" stroke="none"/>')
    out.append(f'<path d="{line}" fill="none" stroke="{ink}" stroke-width="1.5" '
               f'stroke-linejoin="round" stroke-linecap="round"/>')
    lx, ly = g["xs"][-1], g["ys"][-1]
    out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.4" fill="{accent}"/>')
    out.append(f'<text x="{lx + 12:.1f}" y="{ly - 8:.1f}" fill="{ink}" font-size="13" '
               f'font-weight="600" font-family="SF Mono,Consolas,monospace" '
               f'font-variant-numeric="tabular-nums">{_esc(_fmt(values[-1], unit))}</text>')
    out.append("</svg>")
    return "".join(out)


def sparkline(values, *, width=132, height=32, ink="#1f1b16",
              accent="#a4344a", title="", desc="", idp="sp", pad=3):
    """行内趋势:无坐标轴/刻度,末端一点强调;返回 SVG 字符串。"""
    if not values:
        raise ValueError("values 为空")
    ink, accent = _color(ink), _color(accent)
    vmin, vmax = min(values), max(values)
    if vmax <= vmin:
        vmax = vmin + 1
    n = max(len(values) - 1, 1)
    xs = [pad + (width - 2 * pad) * i / n for i in range(len(values))]
    ys = [height - pad - (v - vmin) / (vmax - vmin) * (height - 2 * pad)
          for v in values]
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in zip(xs, ys))
    label = title or "趋势"
    desc = desc or "，".join(_fmt(v) for v in values)
    out = [_svg_open(idp, label, desc, width, height)]
    out.append(f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="1.3" '
               f'stroke-linejoin="round" stroke-linecap="round"/>')
    out.append(f'<circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="2.6" fill="{accent}"/>')
    out.append("</svg>")
    return "".join(out)


CSS = r"""
*{box-sizing:border-box;margin:0}
html{color-scheme:light;scroll-behavior:smooth}
body{background:#$paper;color:#$ink2;--measure:34em;
  --line-strong:color-mix(in oklab,#$ink 16%,transparent);
  --line:color-mix(in oklab,#$ink 14%,transparent);
  --line-soft:color-mix(in oklab,#$ink 12%,transparent);
  --line-faint:color-mix(in oklab,#$ink 10%,transparent);
  --line-dark:color-mix(in oklab,#$on_dark 22%,transparent);
  font:400 17px/1.75 $sans;font-synthesis:none;text-autospace:normal;
  font-kerning:normal;font-optical-sizing:auto;font-variant-numeric:oldstyle-nums proportional-nums;
  text-wrap:pretty;-webkit-font-smoothing:antialiased}
a{color:inherit;text-underline-offset:.18em;text-decoration-thickness:1px}
.wrap{max-width:1240px;margin:0 auto;padding:0 clamp(24px,6vw,96px)}
.skip{position:absolute;left:-999px;top:10px;background:#$paper;color:#$ink;padding:10px 16px;z-index:9}
.skip:focus{left:16px}
:focus-visible{outline:2px solid #$accent;outline-offset:3px}
header{border-bottom:1px solid var(--line);padding:22px 0}
.hbar{display:flex;justify-content:space-between;align-items:baseline;gap:24px;flex-wrap:wrap}
.brand{font:600 19px/1 $serif;letter-spacing:.02em;color:#$ink;text-decoration:none}
.brand small{display:block;margin-top:6px;font:400 12px/1 $mono;letter-spacing:.14em;color:#$ink3}
.nav{display:flex;gap:26px;font:400 13px/1 $sans;letter-spacing:.04em;color:#$ink2}
.nav a{text-decoration:none;border-bottom:1px solid transparent;padding-bottom:3px}
.nav a:hover{border-bottom-color:#$accent}
.hero{padding:clamp(56px,9vw,112px) 0 clamp(36px,5vw,56px)}
.grid{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,24px)}
.hero-copy{grid-column:1/span 7}
.hero-aside{grid-column:9/span 4;align-self:end}
.kicker{font:500 12px/1 $mono;letter-spacing:.18em;text-transform:uppercase;color:#$accent}
h1{font:600 clamp(40px,5.8vw,76px)/1.1 $serif;letter-spacing:.01em;color:#$ink;
  margin:20px 0 22px;max-inline-size:10em;text-wrap:balance}
.deck{font-size:17px;line-height:1.75;color:#$ink2;max-inline-size:30em}
.meta{display:flex;gap:24px;flex-wrap:wrap;margin-top:26px;font:400 12px/1 $mono;letter-spacing:.1em;color:#$ink3}
.ledger{border:1px solid var(--line-strong);background:#$paper2;padding:24px;border-radius:2px}
.ledger .lab{font:500 12px/1 $mono;letter-spacing:.14em;color:#$ink3;text-transform:uppercase}
.ledger .big{font:600 52px/1 $serif;color:#$ink;margin:14px 0 18px;font-variant-numeric:tabular-nums lining-nums}
.ledger .rows{display:grid;grid-template-columns:auto 1fr;gap:8px 16px;font-size:12px;color:#$ink2}
.ledger .rows b{font:500 12px/1.5 $mono;color:#$ink3}
.section{border-top:1px solid var(--line);padding:clamp(56px,8vw,96px) 0}
.shead{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,24px);margin-bottom:36px}
.shead h2{grid-column:1/span 4;font:600 clamp(28px,3.4vw,40px)/1.2 $serif;color:#$ink;letter-spacing:.01em;text-wrap:balance}
.shead p{grid-column:6/span 6;font-size:14px;line-height:1.7;color:#$ink2;max-inline-size:34em}
figure{margin:0}
.viz-svg{display:block;width:100%;height:auto;max-width:100%;overflow:visible}
.caption{font-size:12px;line-height:1.6;color:#$ink2;max-inline-size:34em;margin-top:14px}
.multiples{display:grid;grid-template-columns:1fr 1fr;border-top:1px solid var(--line-strong);border-left:1px solid var(--line-soft)}
.mcell{padding:24px 24px 26px;border-right:1px solid var(--line-soft);border-bottom:1px solid var(--line-soft)}
.mcell .lab{font:500 12px/1 $mono;letter-spacing:.14em;color:#$ink3;text-transform:uppercase}
.mcell .val{display:flex;align-items:baseline;gap:14px;margin:12px 0 10px}
.mcell .val b{font:600 30px/1 $serif;color:#$ink;font-variant-numeric:tabular-nums lining-nums}
.mcell .val span{font:400 12px/1 $mono;color:#$ink3;font-variant-numeric:tabular-nums}
.mcell .spark svg{display:block;width:100%;height:auto}
.inverse{background:#$dark;color:#$on_dark;padding:clamp(72px,10vw,128px) 0}
.inverse .k{font:500 12px/1 $mono;letter-spacing:.18em;color:color-mix(in oklab,#$on_dark 55%,transparent);text-transform:uppercase}
.inverse .stmt{font:600 clamp(32px,4.4vw,52px)/1.3 $serif;color:#$on_dark;max-inline-size:20em;margin-top:18px;text-wrap:balance}
.principles{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--line-dark);margin-top:48px}
.principle{padding:22px 24px 0;border-right:1px solid var(--line-dark)}
.principle:last-child{border-right:0}
.principle h3{font:600 22px/1.3 $serif;color:#$on_dark;margin-bottom:10px}
.principle p{font-size:13px;line-height:1.7;color:color-mix(in oklab,#$on_dark 70%,transparent)}
.method{padding:clamp(48px,6vw,72px) 0}
.method .grid{grid-template-columns:repeat(12,1fr)}
.method h2{grid-column:1/span 3;font:600 24px/1.3 $serif;color:#$ink}
.method .notes{grid-column:5/span 8;font-size:12px;line-height:1.7;color:#$ink2;max-inline-size:34em}
.method .notes p+p{margin-top:8px}
.method .notes b{color:#$ink3;font-weight:500}
table{width:100%;border-collapse:collapse;margin-top:14px}
th{font:500 12px/1 $mono;letter-spacing:.1em;color:#$ink3;text-align:left;padding:8px 0;border-bottom:1px solid var(--line-strong)}
td{font-size:12px;line-height:1.6;color:#$ink2;padding:7px 0;border-bottom:1px solid var(--line-faint);font-variant-numeric:tabular-nums lining-nums}
td.num,th.num{text-align:right}
footer{border-top:1px solid var(--line);padding:30px 0;font-size:12px;line-height:1.7;color:#$ink3}
.foot{display:grid;grid-template-columns:repeat(12,1fr);gap:16px}
.foot .a{grid-column:1/span 5}.foot .b{grid-column:7/span 3}.foot .c{grid-column:10/span 3;text-align:right}
.folio{font:400 12px/1 $mono;letter-spacing:.12em;color:#$ink3;font-variant-numeric:oldstyle-nums}
@supports (hanging-punctuation:first){h1,h2{hung-punctuation:first last;hanging-punctuation:first last}}
@supports (text-spacing-trim:space-all){body{text-spacing-trim:space-all}}
@media (max-width:900px){
  .hero-copy,.hero-aside,.shead h2,.shead p,.method h2,.method .notes{grid-column:1/-1}
  .multiples{grid-template-columns:1fr}
  .principles{grid-template-columns:1fr}
  .principle{border-right:0;border-bottom:1px solid var(--line-dark);padding:20px 0}
  .foot .a,.foot .b,.foot .c{grid-column:1/-1;text-align:left}
}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}}
"""


def build_demo(out=None):
    c = paper_ink(["F3E7D4", "D7AF70", "937D64", "585B56", "EA526F"])
    d = dict(c)
    d.update(FONTS)
    d.update(css=CSS.replace("$paper", c["paper"]).replace("$paper2", c["paper2"])
             .replace("$ink3", c["ink3"]).replace("$ink2", c["ink2"])
             .replace("$ink", c["ink"]).replace("$accent", c["accent"])
             .replace("$dark", c["dark"]).replace("$on_dark", c["on_dark"])
             .replace("$serif", FONTS["serif"]).replace("$sans", FONTS["sans"])
             .replace("$mono", FONTS["mono"]) + print_css(c) + mobile_css())
    line = line_chart([61, 74, 82], ["2024", "2025", "2026"], width=980, height=300, ink=c["ink"],
                      muted=c["ink3"], accent=c["accent"], unit="%",
                      title="首轮过闸率趋势", desc="2024 61%，2025 74%，2026 82%；引擎自测。",
                      idp="dv-line")
    line_m = line_chart([61, 74, 82], ["2024", "2025", "2026"], width=342, height=250,
                        ink=c["ink"], muted=c["ink3"], accent=c["accent"], unit="%",
                        title="首轮过闸率趋势", desc="2024 61%，2025 74%，2026 82%；引擎自测。",
                        idp="dv-line-m")
    area = area_chart([24, 48, 72, 96, 214, 361],
                      ["2021", "2022", "2023", "2024", "2025", "2026"],
                      width=980, height=300,
                      ink=c["ink"], muted=c["ink3"], accent=c["accent"],
                      title="回归测试累计", desc="2021 24；2022 48；2023 72；2024 96；2025 214；2026 361。",
                      idp="dv-area")
    area_m = area_chart([24, 48, 72, 96, 214, 361],
                        ["2021", "2022", "2023", "2024", "2025", "2026"],
                        width=342, height=250, ink=c["ink"], muted=c["ink3"], accent=c["accent"],
                        title="回归测试累计", desc="2021 24；2022 48；2023 72；2024 96；2025 214；2026 361。",
                        idp="dv-area-m")
    # 六点是 2021-2026;标签与数据一一对应
    sparks = [
        ("首轮过闸率", "82%", "+8pp", [61, 74, 82], "dv-s1"),
        ("强调面积", "5.2%", "−1.9pp", [9.8, 7.1, 5.2], "dv-s2"),
        ("正文行长", "34em", "−4em", [72, 38, 34], "dv-s3"),
        ("回归测试", "361", "+147", [96, 214, 361], "dv-s4"),
    ]
    cells = []
    for lab, val, delta, vals, idp in sparks:
        sp = sparkline(vals, width=460, height=56, ink=c["ink"], accent=c["accent"], title=lab,
                       desc="，".join(str(v) for v in vals), idp=idp)
        cells.append(f'<div class="mcell"><p class="lab">{lab}</p>'
                     f'<p class="val"><b>{val}</b><span>{delta}</span></p>'
                     f'<div class="spark">{sp}</div></div>')
    html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="{",".join((c["paper"], c["paper2"], c["ink"], c["ink2"], c["ink3"], c["accent"], c["dark"], c["on_dark"]))}">
<title>数据可视化语法 — Aesthete 2026</title>
<style>{d["css"]}</style></head>
<body data-direction="dataviz">
<a class="skip" href="#main">跳到主内容</a>
<header><div class="wrap hbar">
  <a class="brand" href="../">Aesthete Review<small>Data grammar — 2026</small></a>
  <nav class="nav" aria-label="主导航"><a href="#line">折线</a><a href="#area">面积</a><a href="#multiples">小倍数</a><a href="#method">口径</a></nav>
</div></header>
<main id="main">
<section class="hero"><div class="wrap grid">
  <div class="hero-copy">
    <p class="kicker">Data grammar / 2026</p>
    <h1>数据先说话。<br>图不装饰。</h1>
    <p class="deck">四种图，零依赖，一种强调。直接标注替代图例，数据表作为回退；每个形状都能被复算。</p>
    <div class="meta"><span>4 forms</span><span>0 dependencies</span><span>1 accent</span><span>SVG</span></div>
  </div>
  <aside class="hero-aside"><div class="ledger">
    <p class="lab">Rules / 04</p>
    <p class="big">0<span style="font-size:.4em">依赖</span></p>
    <div class="rows"><b>刻度</b><span>≤4 条 hairline</span><b>标注</b><span>末端直标</span><b>回退</b><span>数据表</span></div>
  </div></aside>
</div></section>

<section class="section" id="line"><div class="wrap">
  <div class="shead"><h2>折线</h2><p>看方向，不看角度。末端直接写值；不设图例，只留横刻度。</p></div>
  <figure data-viz="line"><span class="viz-d">{line}</span><span class="viz-m">{line_m}</span>
    <figcaption class="caption">图 01 — 首轮过闸率，2024—2026；纵轴不从零起，已明确标注。</figcaption>
  </figure>
</div></section>

<section class="section" id="area"><div class="wrap">
  <div class="shead"><h2>面积</h2><p>面积只用来表达累积量；填充是墨的 7%，强调仍只给末端一点。</p></div>
  <figure data-viz="area"><span class="viz-d">{area}</span><span class="viz-m">{area_m}</span>
    <figcaption class="caption">图 02 — 回归测试累计，2021—2026；样本为引擎自测。</figcaption>
  </figure>
</div></section>

<section class="section" id="multiples"><div class="wrap">
  <div class="shead"><h2>小倍数</h2><p>同一套形状重复四次；行内趋势不带坐标轴，数值在左。</p></div>
  <div class="multiples">{"".join(cells)}</div>
</div></section>

<section class="inverse"><div class="wrap">
  <p class="k">Grammar / 03</p>
  <p class="stmt">「先决定读者要读哪一个数，<br>再决定画什么。」</p>
  <div class="principles">
    <div class="principle"><h3>直接标注</h3><p>能写在图上的，不做图例；能对齐的，不加网格。</p></div>
    <div class="principle"><h3>一种强调</h3><p>墨色承载结构，强调只给一个数据点；面积用低透明。</p></div>
    <div class="principle"><h3>可回退</h3><p>每张图都有 title/desc 与数据表；无 JS 也能读。</p></div>
  </div>
</div></section>

<section class="method" id="method"><div class="wrap grid">
  <h2>口径</h2>
  <div class="notes">
    <p><b>数据</b> 119 板实证库；过闸率=四闸全过且 lint 0 P0/P1；回归测试为 unittest 计数。</p>
    <p><b>限制</b> 自测数据，不含真实用户阅读实验；折线纵轴按数据范围取整，不从零起。</p>
    <p><b>回退</b> 图表下方数据表；SVG 均带 role="img"、title、desc。</p>
    <table><thead><tr><th>年份</th><th class="num">过闸率</th><th class="num">回归测试</th></tr></thead>
    <tbody><tr><td>2024</td><td class="num">61%</td><td class="num">96</td></tr>
    <tr><td>2025</td><td class="num">74%</td><td class="num">214</td></tr>
    <tr><td>2026</td><td class="num">82%</td><td class="num">361</td></tr></tbody></table>
    <p style="margin-top:14px"><a href="report-2026.html">Report 2026</a> · <a href="showcase.html">Showcase</a></p>
  </div>
</div></section>
</main>
<footer><div class="wrap foot">
  <div class="a">Aesthete Review · 2026<br>Paper &amp; Ink / Data grammar</div>
  <div class="b">Docs / Changelog<br>docsor.cn</div>
  <div class="c">© 2026 Aesthete Review<br>字体：思源宋体 / 思源黑体<br><span class="folio">05 / 05</span></div>
</div></footer>
</body></html>'''
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        open(out, "w", encoding="utf-8", newline="\n").write(html)
    return html


def main():
    ap = argparse.ArgumentParser(description="Paper & Ink 数据可视化语法(确定性 SVG)")
    ap.add_argument("--out", default=None, help="输出语法样张 HTML")
    a = ap.parse_args()
    html = build_demo(a.out)
    print("dataviz demo:", len(html), "chars ->", a.out or "(stdout)")


if __name__ == "__main__":
    main()
