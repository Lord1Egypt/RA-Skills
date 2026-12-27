#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""textile_page.py — 0.63 顶级美学实验:WEAVE / 织造档案。

深梅紫 + 沙色 + 藏红 + 靛蓝;真实公有领域织物图像;
竖排标题、非对称纹样墙、规格表、色样、长文、灯箱。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagekit import FONTS, css, write, LIGHTBOX, DIALOG  # noqa: E402

PLATES = [
    ("01", "仿丝织纹挂帷", "Hanging with a Simulated Silk Textile Pattern", "ca. 1475–1520", "1.jpg", "丝 / 金属线", "意大利"),
    ("02", "仿丝织纹残片", "Fragment with a Simulated Silk Textile Pattern", "ca. 1450–1550", "2.jpg", "丝", "意大利"),
    ("03", "织物纹样样本册", "Textile Pattern Sample Book", "mid-19th century", "3.jpg", "纸 / 墨 / 颜料", "欧洲"),
    ("04", "几何纹样设计稿", "Design for a Geometric Pattern", "1923–24", "4.jpg", "纸 / 水彩", "法国"),
    ("05", "菱格纹织物", "Textile with Diaper Pattern", "6th–9th century", "5.jpg", "羊毛", "埃及"),
]

TOK = {"plum": "#2B1A2A", "plum2": "#3A2438", "sand": "#E8DCC6", "muted": "#B9A9B4",
       "saffron": "#D99A2B", "indigo": "#2E3A5F", "line": "#4A3346",
       "accent": "#D99A2B", "serif": FONTS["serif"], "sans": FONTS["sans"], "mono": FONTS["mono"]}

EXTRA = """
html{color-scheme:dark}
body{background:@PLUM@;color:@SAND@;font:400 14px/1.75 @SANS@}
.skip{background:@SAND@;color:@PLUM@}
header{position:sticky;top:0;z-index:20;background:@PLUM@;border-bottom:1px solid @LINE@}
.hbar{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:13px clamp(18px,3.5vw,48px)}
.brand{display:flex;align-items:baseline;gap:12px;min-height:44px;font:600 18px/1 @SERIF@;letter-spacing:.08em;text-decoration:none}
.brand small{font:400 12px/1 @MONO@;letter-spacing:.18em;color:@MUTED@}
.nav{display:flex;gap:20px;font:400 12px/1 @MONO@;letter-spacing:.1em;color:@MUTED@}
.nav a{text-decoration:none}
.nav a:hover{color:@SAFFRON@}
.hero{display:grid;grid-template-columns:1.25fr 1fr;border-bottom:1px solid @LINE@}
.hero-art{position:relative;background:@PLUM2@;overflow:hidden}
.hero-art img{width:100%;height:100%;object-fit:cover;min-height:58svh}
.hero-copy{padding:clamp(26px,4.5vw,56px);border-left:1px solid @LINE@;display:flex;flex-direction:column;justify-content:space-between}
.hero-copy>div{padding-right:26px}
.kicker{font:500 12px/1 @MONO@;letter-spacing:.22em;text-transform:uppercase;color:@SAFFRON@}
h1{flex:none;writing-mode:vertical-rl;text-orientation:upright;height:260px;width:210px;font:600 clamp(72px,8vw,110px)/1.02 @SERIF@;letter-spacing:.08em;margin:14px 0 0 auto;white-space:nowrap;color:@SAND@}
h1 span{color:@SAFFRON@}
.en{font:400 12px/1.6 @MONO@;letter-spacing:.18em;color:@MUTED@;text-align:right;margin-top:12px}
.hero p{font-size:13px;line-height:1.9;color:@MUTED@;max-inline-size:26em;margin-top:16px}
.meta{display:grid;grid-template-columns:1fr 1fr;gap:8px 18px;margin-top:18px;font:400 12px/1.6 @MONO@;color:@MUTED@}
.meta b{display:block;color:@SAND@;font-weight:500}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 16px;border:1px solid @SAFFRON@;color:@PLUM@;background:@SAFFRON@;font:500 12px/1 @MONO@;letter-spacing:.08em;text-decoration:none;cursor:pointer}
.btn:hover{background:@SAND@;border-color:@SAND@}
section{border-bottom:1px solid @LINE@;padding:clamp(42px,5.5vw,76px) clamp(18px,3.5vw,48px)}
.shead{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);margin-bottom:clamp(20px,3vw,32px)}
.shead h2{grid-column:1/span 4;font:600 clamp(26px,3.4vw,42px)/1.15 @SERIF@}
.shead p{grid-column:6/span 6;font-size:13px;line-height:1.85;color:@MUTED@;max-inline-size:34em}
.patterns{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,22px);align-items:start}
.pat{text-decoration:none;position:relative}
.pat img{width:100%;height:100%;object-fit:cover;border:1px solid @LINE@;transition:transform .25s ease}
.pat:hover img{transform:scale(1.012)}
.pat .n{position:absolute;left:8px;top:8px;background:@PLUM@;padding:3px 6px;font:500 12px/1 @MONO@;color:@SAFFRON@}
.pat figcaption{padding:8px 0 0;font:400 12px/1.6 @MONO@;color:@MUTED@}
.pat figcaption b{display:block;font:600 16px/1.4 @SERIF@;color:@SAND@;margin-bottom:2px}
.p1{grid-column:1/span 7}.p1 img{height:440px}
.p2{grid-column:8/span 5}.p2 img{height:300px}
.p3{grid-column:1/span 4}.p3 img{height:300px}
.p4{grid-column:5/span 4}.p4 img{height:300px}
.p5{grid-column:9/span 4}.p5 img{height:300px}
.spec{width:100%;border-collapse:collapse}
.spec th{font:500 12px/1 @MONO@;letter-spacing:.12em;text-transform:uppercase;color:@MUTED@;text-align:left;padding:8px 6px;border-bottom:1px solid @SAND@}
.spec td{font-size:13px;line-height:1.6;padding:12px 6px;border-bottom:1px solid @LINE@;color:@MUTED@}
.spec td b{color:@SAND@;font-weight:500}
.spec td.n{font:600 12px/1 @MONO@;color:@SAFFRON@;width:48px}
.essay{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,28px)}
.essay h2{grid-column:1/span 3;font:600 clamp(26px,3.2vw,38px)/1.2 @SERIF@}
.essay .body{grid-column:4/span 5;font-size:13px;line-height:1.95}
.essay .body p+p{margin-top:12px}
.pull{margin:16px 0;padding:12px 0 0;border-top:2px solid @SAFFRON@;font:600 21px/1.45 @SERIF@;color:@SAND@}
.pull small{display:block;margin-top:7px;font:400 12px/1.5 @MONO@;color:@MUTED@}
.swatches{grid-column:10/span 3}
.swatches h3{font:500 12px/1 @MONO@;letter-spacing:.16em;text-transform:uppercase;color:@MUTED@;margin-bottom:12px}
.sw{display:flex;align-items:center;gap:9px;font:400 12px/1.6 @MONO@;color:@MUTED@;padding:6px 0;border-bottom:1px solid @LINE@}
.sw i{width:26px;height:26px;border:1px solid @LINE@;display:block}
footer{padding:22px clamp(18px,3.5vw,48px);font:400 12px/1.7 @MONO@;color:@MUTED@;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
@media (max-width:900px){
  .nav{display:none}
  .hero{display:block}
  .hero-copy{border-left:0;border-top:1px solid @LINE@}
  h1{writing-mode:horizontal-tb;height:auto;width:auto;font-size:clamp(52px,15vw,92px);margin:14px 0 0}
  .en{text-align:left}
  .shead h2,.shead p,.essay h2,.essay .body,.swatches{grid-column:1/-1}
  .patterns{display:flex;flex-direction:column}
  .p1,.p2,.p3,.p4,.p5{grid-column:1/-1}
  .p1 img,.p2 img,.p3 img,.p4 img,.p5 img{height:280px}
}
"""


def build(out=None):
    pats = "\n".join(f'''<figure class="pat p{i+1}"><a href="#" data-img="assets/textile/{f}" data-cap="{zh} · {en} · {date}">
<img src="assets/textile/{f}" alt="{zh} — {en}" width="1000" height="1000" loading="lazy"><span class="n">{no}</span></a>
<figcaption><b>{zh}</b>{en}<br>{date} · {medium} · {place}</figcaption></figure>'''
                       for i, (no, zh, en, date, f, medium, place) in enumerate(PLATES))
    rows = "\n".join(f'<tr><td class="n">{no}</td><td><b>{zh}</b> {en}</td><td>{date}</td><td>{medium}</td><td>{place}</td></tr>' for no, zh, en, date, f, medium, place in PLATES)
    sw = "".join(f'<span class="sw"><i style="background:{c}"></i>{n} {c}</span>'
                 for n, c in (("梅紫", "#2B1A2A"), ("沙", "#E8DCC6"), ("藏红", "#D99A2B"), ("靛蓝", "#2E3A5F"), ("雾", "#B9A9B4")))
    html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="2B1A2A,3A2438,E8DCC6,B9A9B4,D99A2B,2E3A5F,4A3346">
<title>WEAVE — 织造档案 / 1450–1924</title>
<style>{css(TOK, EXTRA)}</style></head>
<body>
<a class="skip" href="#main">跳到主内容</a>
<header><div class="hbar">
  <a class="brand" href="#main">WEAVE<small>织造档案 · 1450–1924</small></a>
  <nav class="nav" aria-label="主导航"><a href="#patterns">纹样</a><a href="#spec">规格</a><a href="#essay">经纬</a></nav>
</div></header>
<main id="main">
<section class="hero" style="padding:0">
  <div class="hero-art"><img src="assets/textile/2.jpg" alt="仿丝织纹残片" width="1391" height="1400"></div>
  <div class="hero-copy">
    <div><p class="kicker">Weave / 1450—1924</p>
      <h1>经<span>纬</span></h1><p class="en">WARP &amp; WEFT</p>
      <p>五件公有领域织物与纹样稿。看经线与纬线如何把一个图案拆成秩序：重复、对称、错位。</p>
      <div class="meta"><span><b>年代</b>1450—1924</span><span><b>材质</b>丝 / 羊毛 / 纸</span>
        <span><b>产地</b>意大利 / 欧洲 / 埃及</span><span><b>数量</b>5 件 / 公有领域</span></div>
    </div>
    <a class="btn" href="#patterns">看纹样 ↓</a>
  </div>
</section>
<section id="patterns"><div class="shead"><h2>纹样</h2><p>点开看大图；每件只给编号、名称、年代、材质与产地。</p></div>
  <div class="patterns">{pats}</div>
</section>
<section id="spec"><div class="shead"><h2>规格</h2><p>五件织物的著录信息；顺序与纹样墙一致。</p></div>
  <table class="spec"><thead><tr><th>No.</th><th>作品</th><th>年代</th><th>材质</th><th>产地</th></tr></thead><tbody>{rows}</tbody></table>
</section>
<section id="essay"><div class="essay">
  <h2>经纬</h2>
  <div class="body">
    <p>织物的图案不是画上去的，是算出来的：经线与纬线的交叉决定了每一个点的位置。错一格，图案就变。</p>
    <p>所以看织物要算。看久了你会发现，重复不等于单调——重复里有节奏，节奏里有停顿。</p>
    <div class="pull">「重复不是单调，<br>是节奏。」<small>织造档案 / 2026</small></div>
  </div>
  <div class="swatches"><h3>色样</h3>{sw}</div>
</div></section>
</main>
<footer><span>WEAVE / 织造档案 · 2026</span><span>图像：The Metropolitan Museum of Art, Open Access（公有领域）</span><span>演示内容</span></footer>
{DIALOG}
<script>{LIGHTBOX}</script>
</body></html>'''
    if out:
        write(out, html)
    return html


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    print("weave:", len(build(a.out)), "chars")
