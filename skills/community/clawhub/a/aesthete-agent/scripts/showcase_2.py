#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""showcase_2.py — 0.53 Showcase 2.0:Paper & Ink 画廊首页。

三方向(editorial/gallery/product)+ 十幕场景索引;本页自身就是 Paper & Ink 的样板。
输出 docs/demo/showcase.html;旧十幕页迁移为 docs/demo/scenes.html。
"""
import os
import sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from art_direction import paper_ink  # noqa: E402

PAL = ["FAF3DD", "5E6472", "8A93A3", "FFA69E", "AED9E0"]

CSS = Template(r"""
*{box-sizing:border-box;margin:0}
html{color-scheme:light;scroll-behavior:smooth}
body{background:#$paper;color:#$ink2;--measure:34em;--line-strong:var(--line-strong);--line:var(--line);--line-soft:var(--line-soft);--line-faint:var(--line-faint);--line-dark:var(--line-dark);--line-dark-soft:var(--line-dark-soft);font:400 17px/1.75 $sans;
  font-synthesis:none;text-autospace:normal;-webkit-font-smoothing:antialiased}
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
.nav a{text-decoration:none;border-bottom:1px solid transparent;padding-bottom:3px;transition:border-color 150ms ease}
.nav a:hover{border-bottom-color:#$accent}
.hero{padding:clamp(56px,9vw,112px) 0 clamp(36px,5vw,56px)}
.kicker{font:500 12px/1 $mono;letter-spacing:.18em;text-transform:uppercase;color:#$accent}
h1{font:600 clamp(42px,6.4vw,84px)/1.08 $serif;letter-spacing:.01em;color:#$ink;margin:20px 0 22px;max-inline-size:10em;text-wrap:balance}
.deck{font-size:17px;line-height:1.75;color:#$ink2;max-inline-size:32em}
.meta{display:flex;gap:26px;flex-wrap:wrap;margin-top:26px;font:400 12px/1 $mono;letter-spacing:.1em;color:#$ink3}
.dir{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(20px,4vw,64px);
  padding:clamp(40px,5vw,64px) 0;border-top:1px solid var(--line);align-items:center}
.dir.a .copy{grid-column:1/span 5}.dir.a .preview{grid-column:7/span 6}
.dir.b .preview{grid-column:1/span 6}.dir.b .copy{grid-column:8/span 5}
.copy h2{font:600 clamp(28px,3.6vw,40px)/1.2 $serif;color:#$ink;letter-spacing:.01em;margin:14px 0 12px}
.copy p{font-size:14px;line-height:1.7;color:#$ink2;max-inline-size:30em}
.go{display:inline-block;margin-top:22px;font:500 13px/1 $mono;letter-spacing:.08em;color:#$ink;
  border-bottom:1px solid #$accent;padding-bottom:5px;text-decoration:none}
.preview{background:#$paper2;border:1px solid var(--line-strong);
  padding:clamp(20px,3vw,32px);border-radius:2px}
.pk{font:500 12px/1 $mono;letter-spacing:.16em;color:#$ink3;text-transform:uppercase}
.big{font:600 clamp(28px,3.4vw,42px)/1.1 $serif;color:#$ink;margin:18px 0 20px;letter-spacing:.01em}
.rule{height:1px;background:var(--line-strong);margin:16px 0}
.tiny{font-size:12px;line-height:1.6;color:#$ink2;max-inline-size:28em}
.acc{color:#$accent}
.prow{display:flex;align-items:baseline;gap:16px;padding:12px 0;border-bottom:1px solid var(--line-soft);font-size:13px;color:#$ink2}
.prow span{font:400 12px/1 $mono;color:#$ink3;width:2em}
.prow b{font:500 16px/1.4 $serif;color:#$ink;flex:1}
.prow em{font:400 12px/1 $mono;color:#$ink3;font-style:normal}
.metrics{display:flex;gap:32px;margin:18px 0 16px}
.metrics b{display:block;font:600 34px/1 $serif;color:#$ink;font-variant-numeric:tabular-nums}
.metrics span{display:block;margin-top:6px;font:400 12px/1 $mono;color:#$ink3}
.scenes{padding:clamp(56px,8vw,96px) 0;border-top:1px solid var(--line)}
.shead{display:flex;justify-content:space-between;align-items:baseline;gap:24px;flex-wrap:wrap;margin-bottom:24px}
.shead h2{font:600 clamp(28px,3.4vw,40px)/1.2 $serif;color:#$ink}
.shead p{font-size:14px;color:#$ink2;max-inline-size:32em}
.sgrid{display:grid;grid-template-columns:1fr 1fr;column-gap:clamp(24px,4vw,64px)}
.slink{display:flex;align-items:baseline;gap:14px;padding:13px 0;border-top:1px solid var(--line-soft);
  text-decoration:none;font-size:15px;color:#$ink2}
.slink span{font:400 12px/1 $mono;color:#$ink3;width:2em}
.slink b{font-weight:500;color:#$ink}
.slink:hover b{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
footer{border-top:1px solid var(--line);padding:30px 0;font-size:12px;line-height:1.7;color:#$ink3}
.foot{display:grid;grid-template-columns:repeat(12,1fr);gap:16px}
.foot .a{grid-column:1/span 5}.foot .b{grid-column:7/span 3}.foot .c{grid-column:10/span 3;text-align:right}
@media (max-width:900px){
  .dir.a .copy,.dir.a .preview,.dir.b .copy,.dir.b .preview{grid-column:1/-1}
  .dir.b .preview{order:2}
  .sgrid{grid-template-columns:1fr}
  .foot .a,.foot .b,.foot .c{grid-column:1/-1;text-align:left}
}
@media (max-width:600px){
  .wrap{padding:0 20px}
  .nav{gap:14px}
  .nav a{display:inline-flex;align-items:center;min-height:44px;padding:0}
  .brand{display:inline-flex;flex-direction:column;justify-content:center;min-height:44px}
  .go{display:inline-flex;align-items:center;min-height:44px;margin-top:16px;padding:0}
  h1{font-size:clamp(34px,10.5vw,44px);line-height:1.15}
  .dir{padding:32px 0}
  .preview{padding:20px}
}
.folio{font:400 12px/1 $mono;letter-spacing:.12em;color:#$ink3;font-variant-numeric:oldstyle-nums}
.caption{font-size:12px;line-height:1.6;color:#$ink2;max-inline-size:26em}

@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}}
""")

HTML = Template(r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="$meta">
<title>aesthete-agent — Gallery 2026</title>
<style>$css</style></head>
<body>
<a class="skip" href="#main">跳到主内容</a>
<header><div class="wrap hbar">
  <a class="brand" href="../">aesthete-agent<small>Frontend aesthetics, proof-tested</small></a>
  <nav class="nav" aria-label="主导航"><a href="#directions">Directions</a><a href="#scenes">Scenes</a><a href="../">&larr; Overview</a><a href="https://github.com/docsor1212/aesthete-agent">GitHub</a></nav>
</div></header>
<main id="main">
<section class="hero"><div class="wrap">
  <p class="kicker">Gallery 2026 — Paper &amp; Ink</p>
  <h1>四种方向，<br>十幕场景。</h1>
  <p class="deck">默认即最佳：纸、墨、单点强调。每个方向都能直接生成整页，不用从空白画布开始。</p>
  <div class="meta"><span>4 directions</span><span>10 scenes</span><span>119 palettes</span><span>0 network</span></div>
</div></section>

<section id="directions"><div class="wrap">
  <article class="dir a">
    <div class="copy">
      <p class="kicker">01 / Editorial</p>
      <h2>品牌与编辑长文</h2>
      <p>7:5 hero、material ledger、作品列表、深色方法幕。纸与墨的默认关系，留给内容呼吸。</p>
      <a class="go" href="editorial-2026.html">打开 Editorial 2026 &rarr;</a>
      <a class="go" href="editorial-night.html" style="margin-left:18px">夜读版 &rarr;</a>
    </div>
    <div class="preview">
      <p class="pk">Nightpine — Vol.04 / 2026</p>
      <p class="big">设计是材料的<br>第二层。</p>
      <div class="rule"></div>
      <p class="tiny">老料取形，三道手检，木蜡油收面。批次与木料来源写进随附卡，可查证。</p>
      <p class="tiny acc" style="margin-top:10px">预约工坊 →</p>
    </div>
  </article>

  <article class="dir b">
    <div class="preview">
      <p class="pk">Selected work / 2021—2026</p>
      <div class="prow"><span>01</span><b>山止川行</b><em>2026</em></div>
      <div class="prow"><span>02</span><b>空白书店</b><em>2025</em></div>
      <div class="prow"><span>03</span><b>慢岛茶事</b><em>2024</em></div>
      <div class="prow"><span>04</span><b>西岸美术馆</b><em>2023</em></div>
    </div>
    <div class="copy">
      <p class="kicker">02 / Gallery</p>
      <h2>事务所与作品集</h2>
      <p>巨型宣言、7:5/5:7 交替索引、年份梯；让作品自己说话，不用卡片和阴影。</p>
      <a class="go" href="gallery-2026.html">打开 Gallery 2026 &rarr;</a>
    </div>
  </article>

  <article class="dir a">
    <div class="copy">
      <p class="kicker">03 / Product</p>
      <h2>产品与工具</h2>
      <p>5:7 hero、指标 ledger、feature 行、规格表、价格行；把可信度写进版式。</p>
      <a class="go" href="product-2026.html">打开 Product 2026 &rarr;</a>
    </div>
    <div class="preview">
      <p class="pk">Engine ledger / 2026</p>
      <div class="metrics"><div><b>119</b><span>palettes</span></div><div><b>41</b><span>commands</span></div><div><b>0</b><span>network</span></div></div>
      <div class="prow"><span>01</span><b>机械闸</b><em>PASS/FAIL</em></div>
      <div class="prow"><span>02</span><b>令牌</b><em>DTCG</em></div>
      <div class="prow"><span>03</span><b>方向</b><em>3 modes</em></div>
    </div>
  </article>

  <article class="dir b">
    <div class="preview">
      <p class="pk">Annual report / 2026</p>
      <div class="metrics"><div><b>82%</b><span>首轮过闸</span></div><div><b>5.2%</b><span>强调面积</span></div><div><b>34em</b><span>行长</span></div></div>
      <div class="prow"><span>01</span><b>默认决定上限</b><em>82%</em></div>
      <div class="prow"><span>02</span><b>面积决定气质</b><em>5.2%</em></div>
    </div>
    <div class="copy">
      <p class="kicker">04 / Report</p>
      <h2>报告与数据</h2>
      <p>密集表格、tabular、脚注与平铺条形图；用数据页证明审美不是口号。</p>
      <a class="go" href="report-2026.html">打开 Report 2026 &rarr;</a>
    </div>
  </article>
</div></section>

<section class="scenes" id="scenes"><div class="wrap">
  <div class="shead">
    <h2>十幕场景</h2>
    <p>同一套色板引擎的十种真实前端场景；点击进入旧版场景画廊。</p>
  </div>
  <div class="sgrid">
    <a class="slink" href="scenes.html#s01"><span>01</span><b>Mobile App — Finance wallet</b></a>
    <a class="slink" href="scenes.html#s02"><span>02</span><b>Landing — SaaS hero</b></a>
    <a class="slink" href="scenes.html#s03"><span>03</span><b>Dashboard — KPI + revenue</b></a>
    <a class="slink" href="scenes.html#s04"><span>04</span><b>Branding — card &amp; letterhead</b></a>
    <a class="slink" href="scenes.html#s05"><span>05</span><b>Typography — scale specimen</b></a>
    <a class="slink" href="scenes.html#s06"><span>06</span><b>Data chart — bars &amp; trend</b></a>
    <a class="slink" href="scenes.html#s07"><span>07</span><b>E-commerce — product card</b></a>
    <a class="slink" href="scenes.html#s08"><span>08</span><b>Email — client &amp; newsletter</b></a>
    <a class="slink" href="scenes.html#s09"><span>09</span><b>Editorial — magazine spread</b></a>
    <a class="slink" href="scenes.html#s10"><span>10</span><b>Pattern — wallpaper rotation</b></a>
  </div>
</div></section>
</main>
<footer><div class="wrap foot">
  <div class="a">aesthete-agent · Gallery 2026<br>Paper &amp; Ink directions</div>
  <div class="b">Docs / Changelog<br>docsor.cn</div>
  <div class="c">© 2026 aesthete-agent<br>字体：思源宋体 / 思源黑体<br><span class="folio">01 / 03</span></div>
</div></footer>
</body></html>""")


def main():
    c = paper_ink(PAL)
    c.update({
        "serif": '"Songti SC","Noto Serif CJK SC","Noto Serif SC","Source Han Serif SC","STSong","SimSun","LXGW WenKai","AR PL UKai CN",Georgia,serif',
        "sans": '"PingFang SC","Noto Sans CJK SC","Noto Sans SC","Microsoft YaHei","Source Han Sans SC","Segoe UI",sans-serif',
        "mono": '"SF Mono","JetBrains Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace',
    })
    meta = ",".join((c["paper"], c["paper2"], c["ink"], c["ink2"], c["ink3"],
                     c["accent"], c["dark"], c["on_dark"]))
    css = CSS.substitute(**c)
    html = HTML.substitute(css=css, meta=meta)
    out = os.path.join(HERE, "..", "docs", "demo", "showcase.html")
    open(out, "w", encoding="utf-8", newline="\n").write(html)
    print("showcase 2.0:", os.path.abspath(out), len(html), "chars")


if __name__ == "__main__":
    main()
