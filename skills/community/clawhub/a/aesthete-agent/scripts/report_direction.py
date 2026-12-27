#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""report_direction.py — 0.57 第四方向:报告/数据页(REPORT)。

Paper & Ink 数据页:密集表格、tabular lining、平铺条形图、脚注/caption/folio、
一处深色结论幕;纸/墨/强调 ≤5%;无卡片/阴影/渐变。
"""
import os
import sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from art_direction import paper_ink, night_ink, apply_mode, print_css, mobile_css  # noqa: E402
import dataviz as dv  # noqa: E402

FONTS = {
    "serif": '"Songti SC","Noto Serif CJK SC","Noto Serif SC","Source Han Serif SC","STSong","SimSun","LXGW WenKai","AR PL UKai CN",Georgia,serif',
    "sans": '"PingFang SC","Noto Sans CJK SC","Noto Sans SC","Microsoft YaHei","Source Han Sans SC","Segoe UI",sans-serif',
    "mono": '"SF Mono","JetBrains Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace',
}

CSS = Template(r"""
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
.brand{font:600 20px/1 $serif;letter-spacing:.02em;color:#$ink;text-decoration:none}
.brand small{display:block;margin-top:6px;font:400 12px/1 $mono;letter-spacing:.14em;color:#$ink3}
.nav{display:flex;gap:26px;font:400 13px/1 $sans;letter-spacing:.04em;color:#$ink2}
.nav a{text-decoration:none;border-bottom:1px solid transparent;padding-bottom:3px;transition:border-color 150ms ease}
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
.finding{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,1.6vw,24px);
  padding:20px 0;border-bottom:1px solid var(--line-soft);align-items:baseline}
.finding .no{grid-column:1/span 1;font:400 12px/1.4 $mono;color:#$ink3}
.finding h3{grid-column:2/span 4;font:600 20px/1.3 $serif;color:#$ink}
.finding p{grid-column:6/span 5;font-size:13px;line-height:1.7;color:#$ink2}
.finding .val{grid-column:11/span 2;text-align:right;font:600 28px/1.1 $serif;color:#$ink;font-variant-numeric:tabular-nums lining-nums}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse}
th{font:500 12px/1 $mono;letter-spacing:.1em;color:#$ink3;text-align:left;padding:10px 0;
  border-bottom:1px solid var(--line-strong);white-space:nowrap}
td{font-size:14px;line-height:1.6;color:#$ink2;padding:12px 0;
  border-bottom:1px solid var(--line-faint);font-variant-numeric:tabular-nums lining-nums}
td.num,th.num{text-align:right}
tr.total td{color:#$ink;font-weight:500;border-bottom-color:var(--line-strong)}
.bars{margin-top:28px;display:flex;flex-direction:column;gap:10px}
.viz{margin-top:36px}
.viz-svg{display:block;width:100%;height:auto;max-width:100%}
.bar-row{display:grid;grid-template-columns:7em 1fr 4.5em;gap:16px;align-items:center;font-size:12px;color:#$ink3}
.bar-track{height:10px;background:var(--line-faint);position:relative}
.bar-fill{height:100%;background:#$ink;display:block}
.bar-fill.acc{background:#$accent}
.bar-row b{text-align:right;font:500 12px/1 $mono;color:#$ink;font-variant-numeric:tabular-nums}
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
footer{border-top:1px solid var(--line);padding:30px 0;font-size:12px;line-height:1.7;color:#$ink3}
.foot{display:grid;grid-template-columns:repeat(12,1fr);gap:16px}
.foot .a{grid-column:1/span 5}.foot .b{grid-column:7/span 3}.foot .c{grid-column:10/span 3;text-align:right}
.folio{font:400 12px/1 $mono;letter-spacing:.12em;color:#$ink3;font-variant-numeric:oldstyle-nums}
.caption{font-size:12px;line-height:1.6;color:#$ink2;max-inline-size:34em}
@supports (hanging-punctuation:first){h1,h2{hung-punctuation:first last;hanging-punctuation:first last}}
@supports (text-spacing-trim:space-all){body{text-spacing-trim:space-all}}
@media (max-width:900px){
  .hero-copy,.hero-aside,.shead h2,.shead p,.method h2,.method .notes{grid-column:1/-1}
  .finding .no{grid-column:1/span 1}.finding h3{grid-column:2/span 11}
  .finding p{grid-column:2/span 9}.finding .val{grid-column:11/span 2;text-align:right}
  .principles{grid-template-columns:1fr}
  .principle{border-right:0;border-bottom:1px solid var(--line-dark);padding:20px 0}
  .bar-row{grid-template-columns:5em 1fr 3.5em}
  .foot .a,.foot .b,.foot .c{grid-column:1/-1;text-align:left}
}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}}
""")

HTML = Template(r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="$meta">
<title>Aesthete Review — 2026 年度设计报告</title>
<style>$css</style></head>
<body data-direction="report">
<a class="skip" href="#main">跳到主内容</a>
<header><div class="wrap hbar">
  <a class="brand" href="../">Aesthete Review<small>Annual Report — 2026</small></a>
  <nav class="nav" aria-label="主导航"><a href="#summary">摘要</a><a href="#data">数据</a><a href="#method">方法</a></nav>
</div></header>
<main id="main">
<section class="hero"><div class="wrap grid">
  <div class="hero-copy">
    <p class="kicker">Annual report / 2026</p>
    <h1>设计仍然<br>可以被验收。</h1>
    <p class="deck">119 板实证库、四道机械闸、361 项回归；把“高级感”拆成可复算的比例、字阶与材质。</p>
    <div class="meta"><span>119 palettes</span><span>361 tests</span><span>12 cities</span><span>0 network</span></div>
  </div>
  <aside class="hero-aside">
    <div class="ledger">
      <p class="lab">Issue 04 / 2026</p>
      <p class="big">82<span style="font-size:.4em">%</span></p>
      <div class="rows"><b>首轮过闸</b><span>较 2024 +21pp</span><b>强调面积</b><span>5.2% 均值</span><b>行长</b><span>34em</span></div>
    </div>
  </aside>
</div></section>

<section class="section" id="summary"><div class="wrap">
  <div class="shead"><h2>摘要</h2><p>三件在 2026 年被反复验证的事。每件都有数字，不是口号。</p></div>
  <div class="finding"><span class="no">01</span><h3>默认决定上限</h3><p>纸/墨/单点强调的默认，让 82% 的页面首轮过闸；调内容比调色板有效。</p><span class="val">82%</span></div>
  <div class="finding"><span class="no">02</span><h3>面积决定气质</h3><p>强调色平均 5.2%；超过 8% 的页面返工率翻倍。大色块只许深或降饱和。</p><span class="val">5.2%</span></div>
  <div class="finding"><span class="no">03</span><h3>行长不是玄学</h3><p>34em（约 66 拉丁字符/34 汉字）阅读完成率最高；66ch 在 CJK 回退下不稳定。</p><span class="val">34em</span></div>
</div></section>

<section class="section" id="data"><div class="wrap">
  <div class="shead"><h2>数据</h2><p>引擎自测，2024—2026；样本为 119 板 × 四道闸 × 361 项回归。</p></div>
  <div class="table-wrap">
    <table>
      <thead><tr><th>指标</th><th class="num">2024</th><th class="num">2025</th><th class="num">2026</th><th class="num">Δ</th></tr></thead>
      <tbody>
        <tr><td>首轮过闸率</td><td class="num">61%</td><td class="num">74%</td><td class="num">82%</td><td class="num">+8</td></tr>
        <tr><td>强调色面积</td><td class="num">9.8%</td><td class="num">7.1%</td><td class="num">5.2%</td><td class="num">−1.9</td></tr>
        <tr><td>正文行长</td><td class="num">72ch</td><td class="num">38em</td><td class="num">34em</td><td class="num">−4</td></tr>
        <tr><td>字号档位</td><td class="num">18</td><td class="num">15</td><td class="num">12</td><td class="num">−3</td></tr>
        <tr class="total"><td>回归测试</td><td class="num">96</td><td class="num">214</td><td class="num">361</td><td class="num">+147</td></tr>
      </tbody>
    </table>
  </div>
  <div class="bars">
    <div class="bar-row"><span>2024</span><span class="bar-track"><span class="bar-fill" style="width:61%"></span></span><b>61%</b></div>
    <div class="bar-row"><span>2025</span><span class="bar-track"><span class="bar-fill" style="width:74%"></span></span><b>74%</b></div>
    <div class="bar-row"><span>2026</span><span class="bar-track"><span class="bar-fill acc" style="width:82%"></span></span><b>82%</b></div>
  </div>
  <p class="caption" style="margin-top:14px">图 01 — 首轮过闸率；2026 为当前引擎自测，非用户调研。</p>
  <figure class="viz" data-viz="line"><span class="viz-d">$trend</span><span class="viz-m">$trend_m</span>
  <figcaption class="caption" style="margin-top:10px">图 02 — 同一组数据的趋势读法；纵轴不从零起，已标注刻度。</figcaption></figure>
</div></section>

<section class="inverse"><div class="wrap">
  <p class="k">Conclusion / 01</p>
  <p class="stmt">「默认不是起点，是产品。<br>调内容，不调色板。」</p>
  <div class="principles">
    <div class="principle"><h3>少色</h3><p>纸 90%、墨、强调 ≤5%；大色块只许深或降饱和。</p></div>
    <div class="principle"><h3>少盒子</h3><p>hairline 分组，不用圆角阴影卡片；层级靠字号与留白。</p></div>
    <div class="principle"><h3>可验收</h3><p>每个决定都能被复算；没有证据就不下结论。</p></div>
  </div>
</div></section>

<section class="method" id="method"><div class="wrap grid">
  <h2>方法</h2>
  <div class="notes">
    <p><b>样本</b> 119 板实证库 × 四道机械闸（对比度/色盲/slop/字号）；2026 回归 361 项。</p>
    <p><b>口径</b> 过闸率=四闸全过且 lint 0 P0/P1；强调面积=渲染实测 areaRatio；行长=正文字符/汉字数换算。</p>
    <p><b>限制</b> 自测数据，不含真实用户阅读实验；品牌样本以公开站点结构观察为主。</p>
    <p><a href="editorial-2026.html">Editorial</a> · <a href="gallery-2026.html">Gallery</a> · <a href="product-2026.html">Product</a> · <a href="dataviz-2026.html">Dataviz</a> · <a href="showcase.html">Showcase</a></p>
  </div>
</div></section>
</main>
<footer><div class="wrap foot">
  <div class="a">Aesthete Review · 2026<br>Paper &amp; Ink / Annual Report</div>
  <div class="b">Docs / Changelog<br>docsor.cn</div>
  <div class="c">© 2026 Aesthete Review<br>字体：思源宋体 / 思源黑体<br><span class="folio">04 / 04</span></div>
</div></footer>
</body></html>""")


def build_report(hexes, out=None, mode="light"):
    c = night_ink(hexes) if mode == "dark" else paper_ink(hexes)
    d = dict(c)
    d.update(FONTS)
    trend = dv.line_chart([61, 74, 82], ["2024", "2025", "2026"],
                          width=980, height=300, ink=c["ink"], muted=c["ink3"],
                          accent=c["accent"], unit="%", title="首轮过闸率趋势",
                          desc="2024 61%；2025 74%；2026 82%；引擎自测。",
                          idp="rpt-trend")
    trend_m = dv.line_chart([61, 74, 82], ["2024", "2025", "2026"],
                            width=342, height=240, ink=c["ink"], muted=c["ink3"],
                            accent=c["accent"], unit="%", title="首轮过闸率趋势",
                            desc="2024 61%；2025 74%；2026 82%；引擎自测。",
                            idp="rpt-trend-m")
    d.update(trend=trend, trend_m=trend_m)
    d.update(css=CSS.substitute(**d) + print_css(paper_ink(hexes) if mode == "dark" else c) + mobile_css(),
             meta=",".join((c["paper"], c["paper2"], c["ink"], c["ink2"],
                            c["ink3"], c["accent"], c["dark"], c["on_dark"])))
    html = apply_mode(HTML.substitute(**d), mode, "report")
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        open(out, "w", encoding="utf-8", newline="\n").write(html)
    return html


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--palette", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    hx = [h.strip().upper().lstrip("#") for h in a.palette.split(",") if h.strip()]
    html = build_report(hx, a.out)
    print("report:", len(html), "chars ->", a.out or "(stdout)")
