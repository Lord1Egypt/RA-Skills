#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""poster_direction.py — 0.63 视觉世界实验:INK POSTER(东方前卫海报)。

和 Paper & Ink 的“安静纸面”相反:近黑底、骨白字、朱红单点;
巨型竖排、超大数字、断裂网格、滚动字带、排版对照。
仍然:无渐变、无阴影、圆角 0、强调面积克制、reduced-motion 退场。
"""
import os
import sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

FONTS = {
    "serif": '"Songti SC","Noto Serif CJK SC","Noto Serif SC","Source Han Serif SC","STSong","SimSun",Georgia,serif',
    "sans": '"PingFang SC","Noto Sans CJK SC","Noto Sans SC","Microsoft YaHei","Source Han Sans SC","Segoe UI",sans-serif',
    "mono": '"SF Mono","JetBrains Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace',
}

CSS = Template(r"""
*{box-sizing:border-box;margin:0}
html{color-scheme:dark;scroll-behavior:smooth}
body{--serif:$serif;--text:$text;--muted:$muted;background:$bg;color:$text;font:400 16px/1.7 $sans;font-synthesis:none;
  text-autospace:normal;font-kerning:normal;font-optical-sizing:auto;
  -webkit-font-smoothing:antialiased;overflow-x:hidden}
a{color:inherit;text-underline-offset:.18em;text-decoration-thickness:1px}
.wrap{max-width:1320px;margin:0 auto;padding:0 clamp(20px,4vw,64px)}
.skip{position:absolute;left:-999px;top:10px;background:$text;color:$bg;padding:10px 16px;z-index:9}
.skip:focus{left:16px}
:focus-visible{outline:2px solid $accent;outline-offset:3px}
header{border-bottom:1px solid $line;padding:18px 0}
.hbar{display:flex;justify-content:space-between;align-items:baseline;gap:20px;flex-wrap:wrap}
.brand{font:600 20px/1 $serif;letter-spacing:.04em;color:$text;text-decoration:none}
.brand small{display:block;margin-top:6px;font:400 12px/1 $mono;letter-spacing:.18em;color:$muted}
.nav{display:flex;gap:24px;font:400 12px/1 $mono;letter-spacing:.12em;text-transform:uppercase;color:$muted}
.nav a{text-decoration:none;border-bottom:1px solid transparent;padding-bottom:4px}
.nav a:hover{border-bottom-color:$accent}
.hero{min-height:88svh;display:flex;align-items:flex-end;padding:clamp(48px,8vw,100px) 0 0;position:relative}
.hero .grid{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);width:100%;align-items:end}
.hero-copy{grid-column:1/span 5;padding-bottom:clamp(40px,7vw,88px)}
.kicker{font:500 12px/1 $mono;letter-spacing:.22em;text-transform:uppercase;color:$accent}
.hero h1{font:600 clamp(44px,7vw,104px)/1.02 $serif;letter-spacing:.02em;color:$text;margin:22px 0 24px;text-wrap:balance}
.hero h1 em{font-style:normal;color:$accent}
.deck{font-size:15px;line-height:1.8;color:$muted;max-inline-size:26em}
.meta{display:flex;gap:20px;flex-wrap:wrap;margin-top:28px;font:400 12px/1 $mono;letter-spacing:.1em;color:$muted}
.vertical{grid-column:8/span 5;justify-self:end;writing-mode:vertical-rl;text-orientation:upright;
  font:600 clamp(96px,18vw,240px)/1 $serif;letter-spacing:.08em;color:$text;position:relative;z-index:2;
  max-height:78svh}
.vertical span{color:$accent}
.disc{position:absolute;right:clamp(20px,6vw,100px);bottom:clamp(60px,10vw,140px);
  width:clamp(140px,20vw,300px);height:clamp(140px,20vw,300px);border-radius:50%;
  border:1px solid $accent;z-index:1;display:flex;align-items:center;justify-content:center;
  font:400 12px/1 $mono;letter-spacing:.2em;color:$accent;transform:rotate(-8deg)}
.marquee{border-top:1px solid $line;border-bottom:1px solid $line;overflow:hidden;white-space:nowrap;
  font:500 13px/1 $mono;letter-spacing:.22em;text-transform:uppercase;color:$muted;padding:12px 0}
.marquee span{display:inline-block;padding-right:2.5em;animation:drift 26s linear infinite}
@keyframes drift{to{transform:translateX(-50%)}}
.section{padding:clamp(64px,9vw,120px) 0;border-bottom:1px solid $line}
.shead{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);margin-bottom:clamp(36px,5vw,64px)}
.shead h2{grid-column:1/span 3;font:600 clamp(28px,4vw,52px)/1.1 $serif;color:$text}
.shead p{grid-column:6/span 6;font-size:14px;line-height:1.8;color:$muted;max-inline-size:30em}
.principles{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px)}
.principle{padding:26px 0 30px;border-top:1px solid $line;position:relative}
.principle:nth-child(1){grid-column:1/span 5}
.principle:nth-child(2){grid-column:6/span 4;margin-top:clamp(20px,5vw,70px)}
.principle:nth-child(3){grid-column:10/span 3;margin-top:clamp(40px,9vw,130px)}
.principle .no{font:400 clamp(48px,7vw,96px)/1 $serif;color:$accent;display:block;margin-bottom:10px}
.principle h3{font:600 24px/1.3 $serif;color:$text;margin-bottom:8px}
.principle p{font-size:13px;line-height:1.8;color:$muted;max-inline-size:22em}
.compare{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(20px,4vw,56px);align-items:start}
.bad,.good{grid-column:span 6;position:relative}
.bad{padding-right:8%}
.bad p{margin:0 0 14px;font-size:14px;line-height:1.7;color:$muted}
.bad p:nth-child(2){margin-left:18%}
.bad p:nth-child(3){margin-left:4%}
.bad p:nth-child(4){margin-left:26%}
.good p{margin:0 0 14px;font-size:14px;line-height:1.7;color:$text;max-inline-size:30em}
.label{font:400 12px/1 $mono;letter-spacing:.16em;text-transform:uppercase;margin-bottom:18px;color:$accent}
.good .label{color:$text}
.posters{display:grid;grid-template-columns:1.2fr .8fr 1fr;gap:clamp(16px,3vw,40px);align-items:end}
.poster{border-top:1px solid $line;padding-top:18px;min-height:320px;position:relative}
.poster .tag{font:400 12px/1 $mono;letter-spacing:.16em;color:$muted}
.poster .big{font:600 clamp(48px,7vw,110px)/.92 $serif;color:$text;margin-top:22px;letter-spacing:.02em}
.poster .big span{color:$accent}
.poster p{font-size:12px;line-height:1.7;color:$muted;max-inline-size:20em;margin-top:14px}
.poster:nth-child(2) .big{writing-mode:vertical-rl;text-orientation:upright;margin-left:auto;font-size:clamp(48px,6vw,88px)}
.poster:nth-child(3) .big{transform:rotate(-3deg);transform-origin:left bottom;font-size:clamp(48px,6vw,80px)}
footer{padding:34px 0;font-size:12px;line-height:1.7;color:$muted}
.foot{display:grid;grid-template-columns:repeat(12,1fr);gap:14px}
.foot .a{grid-column:1/span 5}.foot .b{grid-column:7/span 3}.foot .c{grid-column:10/span 3;text-align:right}
.folio{font:400 12px/1 $mono;letter-spacing:.14em}
@media (max-width:900px){
  .hero{min-height:auto;align-items:flex-start;padding-top:36px}
  .marquee{display:none}
  .hero-copy,.vertical,.shead h2,.shead p{grid-column:1/-1}
  .vertical{writing-mode:horizontal-tb;justify-self:start;font-size:clamp(60px,18vw,120px);max-height:none;margin-top:32px}
  .disc{right:24px;bottom:auto;top:110px;width:180px;height:180px}
  .principles{grid-template-columns:1fr}
  .principle:nth-child(1),.principle:nth-child(2),.principle:nth-child(3){grid-column:1/-1;margin-top:0}
  .compare{grid-template-columns:1fr}
  .bad,.good{grid-column:1/-1;padding-right:0}
  .posters{grid-template-columns:1fr}
  .poster{min-height:0}
  .poster:nth-child(2) .big{writing-mode:horizontal-tb;margin-left:0}
  .foot .a,.foot .b,.foot .c{grid-column:1/-1;text-align:left}
}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
""")

HTML = Template(r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="$meta">
<title>Aesthete — 美是秩序 / INK POSTER 2026</title>
<style>$css</style></head>
<body data-direction="poster">
<a class="skip" href="#main">跳到主内容</a>
<header><div class="wrap hbar">
  <a class="brand" href="#main">AESTHETE<small>INK POSTER — 2026</small></a>
  <nav class="nav" aria-label="主导航"><a href="#principles">三条</a><a href="#compare">对照</a><a href="#wall">海报</a></nav>
</div></header>
<main id="main">
<section class="hero"><div class="wrap grid">
  <div class="hero-copy">
    <p class="kicker">Manifesto / 01</p>
    <h1>美不是装饰，<br><em>美是秩序。</em></h1>
    <p class="deck">同一段话，排得对，才有分量。先决定读者先看什么，再决定用什么字、留多少空。</p>
    <div class="meta"><span>3 rules</span><span>1 accent</span><span>0 decoration</span></div>
  </div>
  <div class="vertical">秩<span>·</span>序</div>
  <div class="disc">FORM / 01</div>
</div></section>
<div class="marquee"><span>美是秩序 — 先看什么 — 再排什么 — 留白也是内容 — 美是秩序 — 先看什么 — 再排什么 — 留白也是内容 — 美是秩序 — 先看什么 — 再排什么 — 留白也是内容 — 美是秩序 — 先看什么 — 再排什么 — 留白也是内容 —</span></div>

<section class="section" id="principles"><div class="wrap">
  <div class="shead"><h2>三条</h2><p>不是风格清单，是排版的先后顺序。顺序错了，再贵的字也救不回来。</p></div>
  <div class="principles">
    <div class="principle"><span class="no">01</span><h3>先定焦点</h3><p>一页只允许一个主角。标题、数字、图像，只选一个；其余全部退后。</p></div>
    <div class="principle"><span class="no">02</span><h3>再定节奏</h3><p>大、小、空、密，要有呼吸。每加一个层级，就删掉一个装饰。</p></div>
    <div class="principle"><span class="no">03</span><h3>最后才是颜色</h3><p>颜色不负责救场。纸、墨、一个强调色，够了。</p></div>
  </div>
</div></section>

<section class="section" id="compare"><div class="wrap">
  <div class="shead"><h2>对照</h2><p>同一段话，两种排法。左边不是丑，是还没决定让读者看什么。</p></div>
  <div class="compare">
    <div class="bad">
      <p class="label">未决定 / noise</p>
      <p>美不是装饰。</p>
      <p>美是秩序。</p>
      <p>先决定读者先看什么。</p>
      <p>再决定用什么字、留多少空。</p>
    </div>
    <div class="good">
      <p class="label">已决定 / order</p>
      <p style="font-family:var(--serif);font-weight:600;font-size:clamp(28px,4vw,44px);line-height:1.2;color:var(--text);margin-bottom:18px">美不是装饰。<br>美是秩序。</p>
      <p>先决定读者先看什么，再决定用什么字、留多少空。顺序对了，普通字也有分量。</p>
    </div>
  </div>
</div></section>

<section class="section" id="wall"><div class="wrap">
  <div class="shead"><h2>海报</h2><p>同一套字，三种构图。不是模板，是三种“先看什么”。</p></div>
  <div class="posters">
    <div class="poster"><p class="tag">A / 横</p><p class="big">美是<br><span>秩序</span></p><p>焦点在第二行；第一行只负责把视线带下来。</p></div>
    <div class="poster"><p class="tag">B / 竖</p><p class="big">秩序</p><p>竖排让阅读变成往下走；适合门口、书脊、窄屏。</p></div>
    <div class="poster"><p class="tag">C / 斜</p><p class="big">先看<br><span>什么</span></p><p>轻微倾斜制造动势；只歪一点，多了就轻浮。</p></div>
  </div>
</div></section>
</main>
<footer><div class="wrap foot">
  <div class="a">AESTHETE / INK POSTER<br>2026 · 视觉世界实验</div>
  <div class="b">Paper &amp; Ink 之外<br>一种更响亮的可能</div>
  <div class="c">© 2026 Aesthete<br><span class="folio">POSTER / 01</span></div>
</div></footer>
</body></html>""")


def build(hexes=None, out=None):
    c = {"bg": "11100E", "surface": "1A1916", "text": "F3E7D4",
         "muted": "A8A296", "accent": "E24A2A", "line": "3A3832"}
    d = dict(c)
    d.update(FONTS)
    d["css"] = CSS.substitute(**d)
    d["meta"] = ",".join((c["bg"], c["surface"], c["text"], c["muted"], c["accent"], c["line"]))
    html = HTML.substitute(**d)
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        open(out, "w", encoding="utf-8", newline="\n").write(html)
    return html


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    h = build(None, a.out)
    print("poster:", len(h), "chars ->", a.out or "(stdout)")
