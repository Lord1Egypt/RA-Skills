#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""herbarium_page.py — 0.63 顶级美学实验:HERBARIUM / 植物档案。

奶油纸 + 墨绿 + 酒红 + 黄铜;真实公有领域植物图谱;
目录式密排:检索、筛选、图版、分类表、批注、色样、灯箱。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagekit import FONTS, css, write, LIGHTBOX, DIALOG  # noqa: E402

ROOT = os.path.dirname(HERE)
ASSET = os.path.join(ROOT, "docs", "demo", "assets", "botanical")

PLATES = [
    ("01", "珍珠梅（蒂罗尔）", "Spiraea aruncus", "1851–54", "1.jpg", "铜版设色", "花", "Tyrol"),
    ("02", "嘉兰（攀援百合）", "Gloriosa superba", "ca. 1810", "2.jpg", "水彩", "花", "印度"),
    ("03", "花束", "A Bouquet of Flowers", "ca. 1612", "3.jpg", "油画", "花", "佛兰德斯"),
    ("04", "百合图谱", "Botanical plate with spray of lilies", "ca. 1755", "4.jpg", "铜版", "图谱", "法国"),
    ("05", "欧石楠", "Erica fulgida", "1813", "5.jpg", "水彩", "花", "开普"),
]

TOK = {"paper": "#F4F0E6", "paper2": "#EAE3D2", "ink": "#1F2A22", "muted": "#5E6257",
       "olive": "#4A5A2E", "oxblood": "#7A2E2A", "brass": "#6F5320", "line": "#D5CCB8",
       "accent": "#7A2E2A", "serif": FONTS["serif"], "sans": FONTS["sans"], "mono": FONTS["mono"]}

EXTRA = """
html{color-scheme:light}
body{background:@PAPER@;color:@INK@;font:400 14px/1.7 @SANS@}
.skip{background:@INK@;color:@PAPER@}
header{position:sticky;top:0;z-index:20;background:@PAPER@;border-bottom:1px solid @LINE@}
.hbar{display:flex;align-items:center;gap:14px;padding:12px clamp(18px,3.5vw,48px)}
.brand{display:flex;align-items:baseline;gap:12px;min-height:44px;font:600 18px/1 @SERIF@;letter-spacing:.06em;text-decoration:none}
.brand small{font:400 12px/1 @MONO@;letter-spacing:.16em;color:@MUTED@}
.search{display:flex;align-items:center;gap:8px;border:1px solid @LINE@;background:@PAPER2@;padding:7px 12px;flex:1;max-width:360px}
.search input{border:0;background:transparent;outline:none;width:100%;font-size:13px;color:@INK@}
.chips{display:flex;gap:6px;margin-left:auto}
.chip{border:1px solid @LINE@;background:transparent;padding:6px 12px;font:500 12px/1 @MONO@;letter-spacing:.06em;color:@MUTED@;cursor:pointer;min-height:34px}
.chip[aria-pressed="true"]{background:@OLIVE@;border-color:@OLIVE@;color:@PAPER@}
.hero{display:grid;grid-template-columns:1.35fr 1fr;border-bottom:1px solid @INK@}
.hero-art{position:relative;background:@PAPER2@;overflow:hidden}
.hero-art img{width:100%;height:100%;object-fit:cover;min-height:56svh}
.hero-art .no{position:absolute;left:12px;top:12px;background:@PAPER@;padding:4px 7px;font:500 12px/1 @MONO@;color:@OXBLOOD@}
.hero-copy{padding:clamp(24px,4vw,52px);border-left:1px solid @LINE@;display:flex;flex-direction:column;justify-content:space-between}
.kicker{font:500 12px/1 @MONO@;letter-spacing:.2em;text-transform:uppercase;color:@OXBLOOD@}
h1{font:600 clamp(38px,5vw,68px)/1.05 @SERIF@;letter-spacing:.01em;margin:12px 0 14px;text-wrap:balance}
.deck{font-size:13px;line-height:1.9;color:@MUTED@;max-inline-size:30em}
.tax{margin-top:18px;border-top:1px solid @LINE@}
.tax div{display:flex;justify-content:space-between;gap:12px;padding:7px 0;border-bottom:1px solid @LINE@;font:400 12px/1.5 @MONO@;color:@MUTED@}
.tax b{color:@INK@;font-weight:500}
.count{font:600 clamp(48px,7vw,96px)/1 @SERIF@;color:@OLIVE@;margin-top:16px}
.count small{display:block;font:400 12px/1.5 @MONO@;letter-spacing:.1em;color:@MUTED@;margin-top:6px}
section{border-bottom:1px solid @LINE@;padding:clamp(40px,5.5vw,72px) clamp(18px,3.5vw,48px)}
.shead{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);margin-bottom:clamp(20px,3vw,32px)}
.shead h2{grid-column:1/span 4;font:600 clamp(26px,3.4vw,42px)/1.15 @SERIF@}
.shead p{grid-column:6/span 6;font-size:13px;line-height:1.85;color:@MUTED@;max-inline-size:34em}
.specs{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,22px);align-items:start}
.spec{text-decoration:none;position:relative}
.spec img{width:100%;height:100%;object-fit:cover;border:1px solid @LINE@}
.spec .no{position:absolute;left:8px;top:8px;background:@PAPER@;padding:3px 6px;font:500 12px/1 @MONO@;color:@OXBLOOD@}
.spec figcaption{padding:8px 0 0;font:400 12px/1.6 @MONO@;color:@MUTED@}
.spec figcaption b{display:block;font:600 16px/1.4 @SERIF@;color:@INK@;margin-bottom:2px}
.spec figcaption i{font-style:italic;color:@OLIVE@}
.s1{grid-column:1/span 5}.s1 img{height:420px}
.s2{grid-column:6/span 4}.s2 img{height:300px}
.s3{grid-column:10/span 3}.s3 img{height:300px}
.s4{grid-column:1/span 6;margin-top:14px}.s4 img{height:360px}
.s5{grid-column:7/span 6;margin-top:14px}.s5 img{height:360px}
.notes{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,28px)}
.notes h2{grid-column:1/span 3;font:600 clamp(26px,3.2vw,38px)/1.2 @SERIF@}
.notes .body{grid-column:4/span 5;font-size:13px;line-height:1.95}
.notes .body p+p{margin-top:12px}
.notes .list{grid-column:10/span 3}
.note{display:flex;gap:9px;font-size:12px;line-height:1.7;color:@MUTED@;padding:8px 0;border-bottom:1px solid @LINE@}
.note .n{font:500 12px/1.6 @MONO@;color:@OXBLOOD@;flex:none}
.swatches{display:flex;gap:12px;flex-wrap:wrap;margin-top:14px}
.sw{display:flex;align-items:center;gap:8px;font:400 12px/1.4 @MONO@;color:@MUTED@}
.sw i{width:26px;height:26px;border:1px solid @LINE@;display:block}
table{width:100%;border-collapse:collapse}
th{font:500 12px/1 @MONO@;letter-spacing:.12em;text-transform:uppercase;color:@MUTED@;text-align:left;padding:8px 6px;border-bottom:1px solid @INK@}
td{font-size:12px;line-height:1.6;padding:9px 6px;border-bottom:1px solid @LINE@;color:@MUTED@}
td b{color:@INK@;font-weight:500}
td.num{text-align:right;font-variant-numeric:tabular-nums}
footer{padding:22px clamp(18px,3.5vw,48px);font:400 12px/1.7 @MONO@;color:@MUTED@;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
@media (max-width:900px){
  .chips{display:none}
  .hbar{flex-wrap:wrap;gap:10px}
  .search{flex:1 0 100%;max-width:none;order:3;padding:0 12px}
  .search input{min-height:44px}
  .hero{display:block}
  .hero-copy{border-left:0;border-top:1px solid @LINE@}
  .shead h2,.shead p,.notes h2,.notes .body,.notes .list{grid-column:1/-1}
  .specs{display:flex;flex-direction:column}
  .s1,.s2,.s3,.s4,.s5{grid-column:1/-1;margin-top:0}
  .s1 img,.s2 img,.s3 img,.s4 img,.s5 img{height:300px}
}
"""


def build(out=None):
    specs = "\n".join(
        f'''<figure class="spec s{i+1}" data-cat="{cat}" data-text="{zh} {en} {date} {medium} {origin}">
<a href="#" data-img="assets/botanical/{f}" data-cap="{zh} · {en} · {date} · {medium}">
<img src="assets/botanical/{f}" alt="{zh} — {en}" width="1000" height="1400" loading="lazy"><span class="no">{no}</span></a>
<figcaption><b>{zh}</b><i>{en}</i><br>{date} · {medium} · {origin}</figcaption></figure>'''
        for i, (no, zh, en, date, f, medium, cat, origin) in enumerate(PLATES))
    rows = "\n".join(
        f'<tr><td class="num">{no}</td><td><b>{zh}</b> {en}</td><td>{date}</td><td>{medium}</td><td>{origin}</td></tr>'
        for no, zh, en, date, f, medium, cat, origin in PLATES)
    sw = "".join(f'<span class="sw"><i style="background:{c}"></i>{n} {c}</span>'
                 for n, c in (("纸", "#F4F0E6"), ("墨绿", "#4A5A2E"), ("酒红", "#7A2E2A"), ("黄铜", "#6F5320"), ("墨", "#1F2A22")))
    html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="F4F0E6,EAE3D2,1F2A22,5E6257,4A5A2E,7A2E2A,6F5320,D5CCB8">
<title>HERBARIUM — 植物档案 / 纸间</title>
<style>{css(TOK, EXTRA)}</style></head>
<body>
<a class="skip" href="#main">跳到主内容</a>
<header><div class="hbar">
  <a class="brand" href="#main">HERBARIUM<small>植物档案 · 1851–1924</small></a>
  <label class="search"><input id="q" type="search" placeholder="搜索学名、产地、材质…" aria-label="搜索图版"></label>
  <div class="chips" role="group" aria-label="筛选">
    <button class="chip" aria-pressed="true" data-cat="all">全部</button>
    <button class="chip" aria-pressed="false" data-cat="花">花</button>
    <button class="chip" aria-pressed="false" data-cat="图谱">图谱</button>
  </div>
</div></header>
<main id="main">
<section class="hero" style="padding:0">
  <div class="hero-art"><img src="assets/botanical/2.jpg" alt="嘉兰（攀援百合）" width="1082" height="1400"><span class="no">PLATE 02 / 05</span></div>
  <div class="hero-copy">
    <div><p class="kicker">Herbarium / 采集 1851–1924</p>
      <h1>把一株植物，<br>读成一页。</h1>
      <p class="deck">五幅公有领域植物图谱。我们不按年代排，按“怎么看一株植物”排：先看花，再看果，最后看图谱本身。</p>
      <div class="tax"><div><span>学名</span><b>Gloriosa superba</b></div><div><span>科</span><b>Colchicaceae</b></div>
        <div><span>产地</span><b>印度 / 栽培</b></div><div><span>年代</span><b>ca. 1810</b></div><div><span>材质</span><b>水彩</b></div></div>
    </div>
    <p class="count">05<small>PLATES / 公有领域</small></p>
  </div>
</section>
<section id="plates"><div class="shead"><h2>图版</h2><p>点开看大图；右上角可按“花 / 图谱”筛选，搜索框按学名与产地过滤。</p></div>
  <div class="specs" id="specs">{specs}</div>
</section>
<section><div class="notes">
  <h2>批注</h2>
  <div class="body">
    <p>植物图谱的厉害之处，不在画得像，在画得“可用”。它把一株植物拆成可对照的部分：花、茎、叶、果，每一部分都标注清楚。</p>
    <p>所以我们把页面也拆成同样的结构：图版、编号、学名、年代、材质、产地。读者先找，再看，最后读。</p>
  </div>
  <div class="list">
    <div class="note"><span class="n">01</span><span>花：看颜色面积，红色只给花药。</span></div>
    <div class="note"><span class="n">02</span><span>叶：看边缘，锯齿与全缘要分清。</span></div>
    <div class="note"><span class="n">03</span><span>图谱：看留白，植物四周的空是给标注的。</span></div>
    <div class="note"><span class="n">04</span><span>编号：每幅都有编号，方便引用与复查。</span></div>
  </div>
</div></section>
<section><div class="shead"><h2>著录</h2><p>五幅图谱的完整著录信息；顺序与图版一致。</p></div>
  <table><thead><tr><th>No.</th><th>作品</th><th>年代</th><th>材质</th><th>产地</th></tr></thead><tbody>{rows}</tbody></table>
  <div class="swatches">{sw}</div>
</section>
</main>
<footer><span>HERBARIUM / 植物档案 · 纸间</span><span>图像：The Metropolitan Museum of Art, Open Access（公有领域）</span><span>演示内容</span></footer>
{DIALOG}
<script>{LIGHTBOX}
const chips=[...document.querySelectorAll('.chip')], specs=[...document.querySelectorAll('.spec')], q=document.getElementById('q');
let cat='all';
function apply(){{
  const v=(q.value||'').trim().toLowerCase();
  specs.forEach(s=>{{
    const ok=(cat==='all'||s.dataset.cat===cat)&&(!v||s.dataset.text.toLowerCase().includes(v));
    s.hidden=!ok;
  }});
}}
chips.forEach(c=>c.addEventListener('click',()=>{{
  chips.forEach(x=>x.setAttribute('aria-pressed',x===c?'true':'false'));
  cat=c.dataset.cat; apply();
}}));
q.addEventListener('input',apply);
</script>
</body></html>'''
    if out:
        write(out, html)
    return html


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    h=build(a.out)
    print("herbarium:", len(h), "chars")
