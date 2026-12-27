#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""broadsheet_direction.py — 0.63 视觉世界实验:审美日报(报纸头版/杂志跨页)。

不是纵向文档:报头、头条、主图、双栏正文、侧栏、三条短讯、数据匣、引文,
全部在同一张“纸”上按报纸网格排。无渐变/阴影/大圆角;纸墨+朱红单点。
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

ART = r"""
<svg class="art" viewBox="0 0 760 430" role="img" aria-labelledby="art-t art-d">
<title id="art-t">山高月小 — 水墨意象</title>
<desc id="art-d">朱红落日、三层远山、前景松枝与飞鸟；几何化水墨，非照片。</desc>
<rect width="760" height="430" fill="#EFE6D6"/>
<circle cx="560" cy="128" r="78" fill="#B23A2E"/>
<path d="M0 300 C90 250 150 285 220 245 C300 200 350 250 430 225 C520 195 600 235 760 205 L760 430 L0 430 Z" fill="#1A1815" opacity=".12"/>
<path d="M0 340 C80 300 170 330 240 295 C330 250 420 300 510 270 C610 238 690 280 760 255 L760 430 L0 430 Z" fill="#1A1815" opacity=".28"/>
<path d="M0 385 C100 345 190 385 280 350 C380 310 470 355 560 330 C650 305 710 335 760 318 L760 430 L0 430 Z" fill="#1A1815" opacity=".78"/>
<path d="M60 430 C75 360 70 330 95 295 M95 295 C80 315 65 320 48 318 M95 295 C112 312 128 320 145 318 M95 295 C98 270 105 255 118 245" fill="none" stroke="#1A1815" stroke-width="2" opacity=".7"/>
<path d="M300 120 q12 -10 24 0 q-12 8 -24 0 M330 138 q10 -8 20 0 q-10 6 -20 0 M280 150 q8 -6 16 0 q-8 6 -16 0" fill="none" stroke="#1A1815" stroke-width="1.6" opacity=".65"/>
<g fill="#1A1815" opacity=".65" font-family="Songti SC, SimSun, serif" font-size="13" letter-spacing="4">
<text x="28" y="34">山高月小</text><text x="28" y="54">水落石出</text>
</g>
</svg>
"""

CSS = Template(r"""
*{box-sizing:border-box;margin:0}
html{color-scheme:light;scroll-behavior:smooth}
body{background:$paper;color:$ink;font:400 15px/1.7 $sans;font-synthesis:none;
  text-autospace:normal;font-kerning:normal;font-optical-sizing:auto;font-variant-numeric:oldstyle-nums;
  -webkit-font-smoothing:antialiased;text-wrap:pretty}
a{color:inherit;text-underline-offset:.18em;text-decoration-thickness:1px}
.wrap{max-width:1280px;margin:0 auto;padding:0 clamp(20px,4vw,56px)}
.skip{position:absolute;left:-999px;top:8px;background:$paper;color:$ink;padding:8px 14px;z-index:9}
.skip:focus{left:12px}
:focus-visible{outline:2px solid $accent;outline-offset:3px}
.masthead{padding:18px 0 0}
.meta-top{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;
  font:400 12px/1 $mono;letter-spacing:.14em;color:$muted;padding-bottom:10px}
.meta-top b{font-weight:500;color:$ink}
.rule-3{border-top:3px solid $ink}
.rule-1{border-top:1px solid $ink}
.name{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;padding:14px 0 10px}
.name h1{font:600 clamp(56px,9vw,120px)/.95 $serif;letter-spacing:.02em;color:$ink}
.name h1 span{color:$accent}
.name .right{text-align:right;font:400 12px/1.6 $mono;letter-spacing:.12em;color:$muted;max-inline-size:16em}
.name .right b{display:block;font:600 22px/1.2 $serif;color:$ink;letter-spacing:.06em;margin-bottom:6px}
.subrule{display:flex;justify-content:space-between;gap:18px;flex-wrap:wrap;border-top:1px solid $ink;
  border-bottom:1px solid $ink;padding:8px 0;font:400 12px/1 $mono;letter-spacing:.14em;color:$muted}
.subrule b{color:$accent;font-weight:500}
.lead{display:grid;grid-template-columns:repeat(12,1fr);gap:0;border-bottom:1px solid $ink}
.lead-main{grid-column:1/span 8;padding:28px 32px 30px 0;border-right:1px solid $ink}
.kicker{font:500 12px/1 $mono;letter-spacing:.18em;text-transform:uppercase;color:$accent}
.lead h2{font:600 clamp(40px,5.6vw,76px)/1.02 $serif;letter-spacing:.01em;color:$ink;margin:14px 0 16px;text-wrap:balance}
.lead h2 em{font-style:normal;color:$accent}
.deck{font:400 16px/1.75 $serif;color:$muted;max-inline-size:34em;margin-bottom:14px}
.byline{font:400 12px/1.6 $mono;letter-spacing:.1em;color:$muted;margin-bottom:18px}
.body-cols{column-count:2;column-gap:28px;column-rule:1px solid $line;font-size:14px;line-height:1.85;color:$ink}
.body-cols p+p{margin-top:10px}
.body-cols p{break-inside:avoid}
.body-cols p:first-child::first-letter{float:left;font:600 3.4em/1 $serif;color:$accent;padding:4px 8px 0 0}
.pull{margin:22px 0 0;padding:14px 0 0;border-top:3px solid $accent;font:600 26px/1.35 $serif;color:$ink;max-inline-size:24em}
.pull small{display:block;margin-top:8px;font:400 12px/1.5 $mono;letter-spacing:.1em;color:$muted}
.side{grid-column:9/span 4;padding:28px 0 30px 28px;display:flex;flex-direction:column;gap:18px}
.art{display:block;width:100%;height:auto;border:1px solid $ink}
.caption{font:400 12px/1.6 $mono;letter-spacing:.06em;color:$muted}
.brief{border-top:1px solid $ink;padding-top:10px}
.brief .k{font:500 12px/1 $mono;letter-spacing:.16em;color:$accent;text-transform:uppercase}
.brief h3{font:600 20px/1.3 $serif;color:$ink;margin:7px 0 6px}
.brief p{font-size:13px;line-height:1.75;color:$muted}
.brief a{font:400 12px/1 $mono;letter-spacing:.08em;color:$ink;text-decoration:none;border-bottom:1px solid $accent;padding-bottom:3px}
.band{display:grid;grid-template-columns:repeat(12,1fr);gap:0;border-bottom:1px solid $ink}
.story{padding:20px 22px 22px 0;border-right:1px solid $line}
.story:nth-child(1){grid-column:1/span 4}
.story:nth-child(2){grid-column:5/span 4;padding-left:22px}
.story:nth-child(3){grid-column:9/span 4;padding-left:22px;border-right:0}
.story .k{font:500 12px/1 $mono;letter-spacing:.16em;color:$accent}
.story h3{font:600 24px/1.25 $serif;color:$ink;margin:8px 0 8px}
.story p{font-size:13px;line-height:1.75;color:$muted}
.data{grid-column:1/span 8;display:grid;grid-template-columns:repeat(3,1fr);border-right:1px solid $line;padding:18px 22px 18px 0}
.data .cell{padding-right:16px;border-right:1px solid $line}
.data .cell:last-child{border-right:0;padding-left:16px}
.data .n{font:600 clamp(34px,4vw,52px)/1 $serif;color:$ink;font-variant-numeric:tabular-nums lining-nums}
.data .l{font:400 12px/1.5 $mono;letter-spacing:.1em;color:$muted;margin-top:6px}
.quote{grid-column:9/span 4;padding:18px 0 18px 22px}
.quote p{font:600 20px/1.45 $serif;color:$ink}
.quote small{display:block;margin-top:8px;font:400 12px/1.5 $mono;letter-spacing:.08em;color:$muted}
footer{padding:18px 0 26px;font:400 12px/1.6 $mono;letter-spacing:.08em;color:$muted}
.foot{display:flex;justify-content:space-between;gap:18px;flex-wrap:wrap}
@media (max-width:900px){
  .lead{display:block}
  .lead-main{border-right:0;padding-right:0}
  .side{border-top:1px solid $ink;padding-left:0;display:block}
  .art{margin-bottom:10px}
  .band{display:block}
  .story{border-right:0;border-bottom:1px solid $line;padding-left:0}
  .data{display:grid;grid-template-columns:1fr 1fr 1fr;border-right:0;padding-right:0}
  .quote{border-top:1px solid $ink;padding-left:0}
  .body-cols{column-count:1}
  .name h1{font-size:clamp(44px,13vw,72px)}
  .name .right{text-align:left}
}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
""")

HTML = Template(r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="$meta">
<title>审美日报 — AESTHETE DAILY / 2026.12.12</title>
<style>$css</style></head>
<body data-direction="broadsheet">
<a class="skip" href="#main">跳到主内容</a>
<div class="wrap masthead">
  <div class="meta-top"><span><b>AESTHETE DAILY</b> · 审美日报</span><span>2026.12.12 / 星期六</span><span>No. 001</span><span>免费 · 内部样张</span></div>
  <div class="rule-3"></div>
  <div class="name"><h1>审美<span>日报</span></h1><div class="right"><b>纸 · 墨 · 秩序</b>一份关于排版、颜色与观看顺序的日报<br>今日八版 / 头版</div></div>
  <div class="rule-1"></div>
  <div class="subrule"><span><b>头条</b> 美不是装饰</span><span>评论 / 03</span><span>数据 / 06</span><span>海报 / 08</span><span>印刷 / 尾版</span></div>
</div>
<main id="main"><div class="wrap">
<section class="lead">
  <div class="lead-main">
    <p class="kicker">Theory / 头版头条</p>
    <h2>美不是装饰，<br><em>美是秩序。</em></h2>
    <p class="deck">同一段话，排得对，才有分量。先决定读者先看什么，再决定用什么字、留多少空。</p>
    <p class="byline">本报评论员 · 2026.12.12</p>
    <div class="body-cols">
      <p>排版不是把字放进格子。它是决定视线先落在哪里、停留多久、再往哪里走。一个页面只允许一个主角；主角之外，全部退后。</p>
      <p>颜色不负责救场。纸、墨、一个强调色，够了。每加一个层级，就删掉一个装饰；每加一种颜色，就删掉一个理由。</p>
      <p>留白不是空。它是让读者喘气的地方，也是让重点显形的地方。密的地方要能读，空的地方要有用。</p>
    </div>
    <div class="pull">「先决定读者要读哪一个数，<br>再决定画什么。」<small>AESTHETE / 编辑准则 01</small></div>
  </div>
  <aside class="side">
    $art
    <p class="caption">图 01 — 山高月小，水落石出。几何化水墨，非照片；朱红只出现一次。</p>
    <div class="brief"><p class="k">今日三条 / 01</p><h3>一页一个主角</h3><p>标题、数字、图像，只选一个。其余全部退后；退得越干净，主角越站得住。</p><a href="poster-2026.html">看海报实验 →</a></div>
    <div class="brief"><p class="k">今日三条 / 02</p><h3>颜色是最后一步</h3><p>先有线、有层级、有留白；颜色只负责把重点再推一步，不负责遮掩结构。</p></div>
    <div class="brief"><p class="k">今日三条 / 03</p><h3>留白也是内容</h3><p>空的地方不是浪费，是给视线休息；密的地方没有呼吸，读者就会离开。</p></div>
  </aside>
</section>

<section class="band">
  <article class="story"><p class="k">观察 / 02</p><h3>为什么“安全”的页面不感人</h3><p>不犯错只是及格。真正让人记住的，是比例、对比和一次克制的冒险：一个巨大的字，一片安静的空白，或一个只出现一次的颜色。</p></article>
  <article class="story"><p class="k">方法 / 04</p><h3>先排黑白，再加颜色</h3><p>把颜色关掉，页面还站得住，颜色才有意义。靠颜色撑起来的版式，关掉颜色就散了。</p></article>
  <article class="story"><p class="k">器物 / 05</p><h3>纸的脾气</h3><p>米色纸吸墨，黑字会稍软；纯白纸反差大，字会显硬。选纸，其实是在选语气。</p></article>
</section>

<section class="band">
  <div class="data">
    <div class="cell"><p class="n">82%</p><p class="l">首轮过闸率 / 2026</p></div>
    <div class="cell"><p class="n">5.2%</p><p class="l">强调色面积 / 均值</p></div>
    <div class="cell"><p class="n">34em</p><p class="l">正文行长 / 中文</p></div>
  </div>
  <div class="quote"><p>「默认不是起点，是产品。调内容，不调色板。」</p><small>— 年度设计报告 / 2026</small></div>
</section>
</div></main>
<footer><div class="wrap foot"><span>AESTHETE DAILY · 审美日报 / 头版样张</span><span>纸 90% · 墨 · 强调 ≤5%</span><span>2026.12.12 / No.001</span></div></footer>
</body></html>""")


def build(out=None):
    c = {"paper": "EFE6D6", "ink": "1A1815", "muted": "5E5A52",
         "accent": "B23A2E", "line": "B9AE9B"}
    d = dict(c)
    d.update(FONTS)
    d["css"] = CSS.substitute(**d)
    d["meta"] = ",".join((c["paper"], c["ink"], c["muted"], c["accent"], c["line"]))
    d["art"] = ART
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
    h = build(a.out)
    print("broadsheet:", len(h), "chars ->", a.out or "(stdout)")
