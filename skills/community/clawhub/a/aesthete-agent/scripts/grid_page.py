#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""grid_page.py — 0.63 顶级美学实验:GRID / 建筑档案。

瑞士现代主义:骨白 + 墨黑 + 钴蓝 + 一点朱红;无衬线大字、严格 12 列、
黑白照片(悬停变彩色)、比例图、索引表、灯箱。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagekit import FONTS, css, write, LIGHTBOX, DIALOG  # noqa: E402

PLATES = [
    ("01", "阿尔及尔总督府", "Palace of the Dey of Algiers", "1859", "1.jpg", "蛋白照片", "阿尔及尔"),
    ("02", "卢浮宫帝国图书馆", "Imperial Library of the Louvre", "1856–57", "2.jpg", "蛋白照片", "巴黎"),
    ("03", "庞贝：马米亚墓", "Pompeii, Pompey's Lane", "ca. 1853", "3.jpg", "盐印", "庞贝"),
    ("04", "贝尼哈桑：地下建筑", "Béni-Haçan, Architecture Hypogéene", "1851–52", "4.jpg", "盐印", "埃及"),
    ("05", "贝尼哈桑：墓室", "Béni-Haçan, Tombeau d'Amo", "1851–52", "5.jpg", "盐印", "埃及"),
]

TOK = {"paper": "#F2F2EE", "paper2": "#E6E6E0", "ink": "#101214", "muted": "#5F6670",
       "cobalt": "#1F3FBF", "red": "#C93A25", "line": "#C9CCD2",
       "accent": "#1F3FBF", "serif": FONTS["sans"], "sans": FONTS["swiss"], "mono": FONTS["mono"]}

EXTRA = """
html{color-scheme:light}
body{background:@PAPER@;color:@INK@;font:400 14px/1.6 @SANS@;letter-spacing:.005em}
.skip{background:@INK@;color:@PAPER@}
.mast{display:flex;align-items:baseline;justify-content:space-between;gap:16px;padding:14px 0;border-bottom:3px solid @INK@}
.mast b{font:600 16px/1 @SANS@;letter-spacing:.14em}
.mast span{font:400 12px/1 @MONO@;letter-spacing:.1em;color:@MUTED@}
.nav{display:flex;gap:20px;font:400 12px/1 @MONO@;letter-spacing:.08em;color:@MUTED@}
.nav a{text-decoration:none}
.nav a:hover{color:@COBALT@}
.hero{display:grid;grid-template-columns:repeat(12,1fr);gap:0;border-bottom:1px solid @INK@}
.hero h1{grid-column:1/span 8;font:700 clamp(56px,9vw,132px)/.92 @SANS@;letter-spacing:-.03em;padding:clamp(24px,4vw,48px) 0}
.hero h1 em{font-style:normal;color:@COBALT@}
.hero aside{grid-column:9/span 4;border-left:1px solid @LINE@;padding:clamp(24px,4vw,48px) 0 clamp(24px,4vw,48px) clamp(16px,2vw,28px);display:flex;flex-direction:column;justify-content:space-between}
.big{font:700 clamp(72px,11vw,160px)/.85 @SANS@;letter-spacing:-.04em;color:@INK@}
.big small{display:block;font:400 12px/1.5 @MONO@;letter-spacing:.1em;color:@MUTED@;margin-top:10px}
.hero p{font-size:13px;line-height:1.8;color:@MUTED@;max-inline-size:26em}
.strip{display:flex;gap:14px;overflow-x:auto;padding:18px 0;border-bottom:1px solid @LINE@;scroll-snap-type:x mandatory}
.plate{flex:0 0 240px;scroll-snap-align:start;text-decoration:none}
.plate img{width:240px;height:320px;object-fit:cover;filter:grayscale(1) contrast(1.06);border:1px solid @LINE@;transition:filter .25s ease,transform .25s ease}
.plate:hover img{filter:none;transform:translateY(-2px)}
.plate .n{font:600 12px/1 @MONO@;color:@COBALT@;margin-top:8px}
.plate b{display:block;font:600 15px/1.35 @SANS@;margin:4px 0 2px}
.plate span{font:400 12px/1.5 @MONO@;color:@MUTED@}
section{border-bottom:1px solid @LINE@;padding:clamp(40px,5.5vw,72px) 0}
.shead{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);margin-bottom:clamp(20px,3vw,32px)}
.shead h2{grid-column:1/span 4;font:700 clamp(26px,3.4vw,44px)/1.05 @SANS@;letter-spacing:-.02em}
.shead p{grid-column:6/span 6;font-size:13px;line-height:1.8;color:@MUTED@;max-inline-size:34em}
.idx{width:100%;border-collapse:collapse}
.idx th{font:600 12px/1 @MONO@;letter-spacing:.1em;text-transform:uppercase;color:@MUTED@;text-align:left;padding:8px 6px;border-bottom:3px solid @INK@}
.idx td{font-size:13px;line-height:1.5;padding:12px 6px;border-bottom:1px solid @LINE@;color:@MUTED@}
.idx td.n{font:700 22px/1 @SANS@;color:@COBALT@;width:56px}
.idx td b{color:@INK@;font-weight:600}
.idx tr:hover td{background:@PAPER2@}
.ratios{display:grid;grid-template-columns:repeat(3,1fr);gap:clamp(16px,3vw,40px)}
.ratio{border-top:3px solid @INK@;padding-top:14px}
.ratio .r{font:700 clamp(44px,6vw,84px)/1 @SANS@;letter-spacing:-.03em}
.ratio .r span{color:@COBALT@}
.ratio svg{width:100%;height:120px;margin:14px 0;display:block}
.ratio p{font-size:13px;line-height:1.75;color:@MUTED@}
.gallery{display:grid;grid-template-columns:repeat(3,1fr);gap:clamp(12px,2vw,22px)}
.gallery a{text-decoration:none}
.gallery img{width:100%;height:260px;object-fit:cover;filter:grayscale(1) contrast(1.06);border:1px solid @LINE@;transition:filter .25s ease}
.gallery a:hover img{filter:none}
.gallery figcaption{font:400 12px/1.6 @MONO@;color:@MUTED@;padding-top:6px}
.note{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,28px)}
.note h2{grid-column:1/span 3;font:700 clamp(26px,3.2vw,40px)/1.05 @SANS@;letter-spacing:-.02em}
.note .body{grid-column:4/span 5;font-size:13px;line-height:1.9}
.note .body p+p{margin-top:10px}
.note .side{grid-column:10/span 3;font:400 12px/1.8 @MONO@;color:@MUTED@}
.note .side b{display:block;color:@INK@;font-weight:600;margin-bottom:4px}
footer{padding:22px 0;font:400 12px/1.7 @MONO@;color:@MUTED@;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
.wrap{max-width:1280px;margin:0 auto;padding:0 clamp(18px,3.5vw,48px)}
@media (max-width:900px){
  .nav a{display:inline-flex;align-items:center;min-height:44px;padding:0 8px}
  .hero{display:block}
  .hero aside{border-left:0;border-top:1px solid @LINE@;padding-left:0}
  .shead h2,.shead p,.note h2,.note .body,.note .side{grid-column:1/-1}
  .ratios,.gallery{grid-template-columns:1fr}
  .plate{flex-basis:180px}.plate img{width:180px;height:240px}
  .idx thead{display:none}
  .idx tr{display:block;border-bottom:1px solid @LINE@;padding:8px 0}
  .idx td{display:block;border-bottom:0;padding:3px 0}
}
"""


def build(out=None):
    strip = "\n".join(f'''<a class="plate" href="#" data-img="assets/arch/{f}" data-cap="{zh} · {en} · {date}">
<img src="assets/arch/{f}" alt="{zh} — {en}" width="240" height="320" loading="lazy"><span class="n">{no}</span><b>{zh}</b><span>{en}<br>{date}</span></a>''' for no, zh, en, date, f, medium, place in PLATES)
    rows = "\n".join(f'<tr><td class="n">{no}</td><td><b>{zh}</b> {en}</td><td>{date}</td><td>{medium}</td><td>{place}</td></tr>' for no, zh, en, date, f, medium, place in PLATES)
    gallery = "\n".join(f'''<a href="#" data-img="assets/arch/{f}" data-cap="{zh} · {en} · {date}">
<figure><img src="assets/arch/{f}" alt="{zh} — {en}" width="600" height="400" loading="lazy"><figcaption>{no} · {zh} · {date}</figcaption></figure></a>''' for no, zh, en, date, f, medium, place in PLATES)
    html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="F2F2EE,E6E6E0,101214,5F6670,1F3FBF,C93A25,C9CCD2">
<title>GRID — 建筑档案 / 1856–1859</title>
<style>{css(TOK, EXTRA)}</style></head>
<body>
<a class="skip" href="#main">跳到主内容</a>
<div class="wrap">
<div class="mast"><b>GRID / 建筑档案</b><span>1856—1859 · 05 PLATES</span><nav class="nav" aria-label="主导航"><a href="#plates">图版</a><a href="#index">索引</a><a href="#ratio">比例</a><a href="#photo">摄影</a></nav></div>
<main id="main">
<section class="hero" style="padding:0">
  <h1>建筑是<br><em>时间</em>的<br>几何。</h1>
  <aside><p class="big">05<small>PLATES / 蛋白与盐印</small></p>
    <p>五张十九世纪的建筑摄影。灰度是它们的原始语气；悬停，才看到真正的颜色。</p></aside>
</section>
<div class="strip" id="plates">{strip}</div>
<section id="index"><div class="shead"><h2>索引</h2><p>编号、地点、年代、印法。顺序按拍摄时间，不按地点。</p></div>
  <table class="idx"><thead><tr><th>No.</th><th>建筑</th><th>年代</th><th>印法</th><th>地点</th></tr></thead><tbody>{rows}</tbody></table>
</section>
<section id="ratio"><div class="shead"><h2>比例</h2><p>三种画幅，三种看法：方、竖、宽。画幅决定视线怎么走。</p></div>
  <div class="ratios">
    <div class="ratio"><p class="r">1<span>:</span>1</p>
      <svg viewBox="0 0 200 120" aria-hidden="true"><rect x="40" y="10" width="100" height="100" fill="none" stroke="#101214" stroke-width="2"/></svg>
      <p>方形：视线居中，四边等距；适合肖像与静物。</p></div>
    <div class="ratio"><p class="r">3<span>:</span>4</p>
      <svg viewBox="0 0 200 120" aria-hidden="true"><rect x="62" y="6" width="76" height="108" fill="none" stroke="#1F3FBF" stroke-width="2"/></svg>
      <p>竖幅：视线向下，适合建筑立面与图版。</p></div>
    <div class="ratio"><p class="r">16<span>:</span>9</p>
      <svg viewBox="0 0 200 120" aria-hidden="true"><rect x="12" y="34" width="176" height="52" fill="none" stroke="#C93A25" stroke-width="2"/></svg>
      <p>宽幅：视线横向移动，适合风景与叙事。</p></div>
  </div>
</section>
<section id="photo"><div class="shead"><h2>摄影</h2><p>悬停看原色；点开看大图。灰度不是风格，是这套照片本来的样子。</p></div>
  <div class="gallery">{gallery}</div>
</section>
<section><div class="note">
  <h2>说明</h2>
  <div class="body"><p>这批照片拍摄于 1856—1859 年，印法是蛋白与盐印。它们本来就没有颜色；我们把彩色留到悬停那一刻。</p>
  <p>所以这页只用四种颜色：骨白、墨黑、钴蓝、一点朱红。钴蓝负责“正在看”，朱红负责“点这里”。</p></div>
  <div class="side"><b>数据</b>5 张 / 4 种印法<br>3 种画幅<br>1856—1859<br>公有领域 · The Met</div>
</div></section>
</main>
<footer><span>GRID / 建筑档案 · 2026</span><span>图像：The Metropolitan Museum of Art, Open Access（公有领域）</span><span>演示内容</span></footer>
</div>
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
    print("grid:", len(build(a.out)), "chars")
