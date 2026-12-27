#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nocturne_page.py — 0.63 顶级美学实验:NOCTURNE / 北斋 夜与花。

深靛蓝 + 骨白 + 柿红;真实公有领域作品;竖排巨标、横向图版带、
图版索引、双栏长文、灯箱、票务表单。无渐变/阴影/大圆角。
"""
import os

BG = "#0B1620"
PANEL = "#122536"
BONE = "#EDE4D3"
MUTED = "#94A8B5"
ACCENT = "#E0673F"
LINE = "#2A4052"
INK = "#08111A"
CREAM = "#F4EBDD"

WORKS = [
    ("01", "冬之海滨村", "Seaside Village in Winter", "1814", "seaside.jpg", "纸本墨绘", "33.0 × 22.5 cm"),
    ("02", "迦陵频伽", "Mystical Bird (Karyōbinga)", "1820–33", "bird.jpg", "绢本设色", "96.5 × 41.9 cm"),
    ("03", "花篮与竹帘", "Basket of Flowers with Bamboo Blind", "ca. 1799–1810", "hero.jpg", "纸本设色", "118.0 × 51.5 cm"),
    ("04", "静物：樱花、望远镜与香鱼", "Still Life with Cherry Blossoms", "ca. 1804–13", "stilllife.jpg", "纸本设色", "21.6 × 27.9 cm"),
    ("05", "北斋与门人画帖", "Album of Sketches", "19th century", "album.jpg", "纸本墨绘", "22.8 × 15.6 cm"),
]

CSS = f"""
*{{box-sizing:border-box;margin:0}}
html{{color-scheme:dark;scroll-padding-top:64px}}
body{{background:{BG};color:{BONE};font:400 15px/1.75 "PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif;
  font-synthesis:none;text-autospace:normal;font-kerning:normal;font-optical-sizing:auto;-webkit-font-smoothing:antialiased}}
a{{color:inherit;text-underline-offset:.18em;text-decoration-thickness:1px}}
button,input,select{{font:inherit}}
img{{display:block;max-width:100%}}
.skip{{position:absolute;left:-999px;top:8px;background:{BONE};color:{BG};padding:8px 12px;z-index:50}}
.skip:focus{{left:12px}}
:focus-visible{{outline:2px solid {ACCENT};outline-offset:3px}}
.rail{{position:fixed;left:0;top:0;bottom:0;width:62px;border-right:1px solid {LINE};z-index:30;display:flex;flex-direction:column;align-items:center;justify-content:space-between;padding:18px 0;background:{BG}}}
.rail .v{{writing-mode:vertical-rl;text-orientation:upright;font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.24em;color:{MUTED};text-transform:uppercase}}
.rail .dot{{width:6px;height:6px;background:{ACCENT};border-radius:50%}}
.rail .num{{font:400 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.1em;color:{MUTED}}}
.page{{margin-left:62px}}
.top{{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:14px clamp(20px,4vw,56px);border-bottom:1px solid {LINE}}}
.top .l{{font:400 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.14em;color:{MUTED}}}
.top .l b{{color:{BONE};font-weight:500}}
.nav{{display:flex;gap:20px;font:400 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.1em;color:{MUTED}}}
.nav a{{text-decoration:none;border-bottom:1px solid transparent;padding-bottom:4px}}
.nav a:hover{{border-bottom-color:{ACCENT}}}
.btn{{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 16px;border:1px solid {BONE};background:transparent;color:{BONE};font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.08em;text-decoration:none;cursor:pointer}}
.btn:hover{{background:{BONE};color:{BG}}}
.btn.acc{{border-color:{ACCENT};background:{ACCENT};color:{BG}}}
.btn.acc:hover{{background:{BONE};border-color:{BONE};color:{BG}}}
.hero{{display:grid;grid-template-columns:1.45fr 1fr;min-height:84svh;border-bottom:1px solid {LINE}}}
.hero-img{{position:relative;overflow:hidden;background:{PANEL}}}
.hero-img img{{width:100%;height:100%;object-fit:cover;filter:brightness(.94)}}
.hero-img .credit{{position:absolute;left:12px;bottom:12px;background:{BG};padding:6px 8px;font:400 12px/1.5 "SF Mono",Consolas,monospace;color:{MUTED}}}
.hero-copy{{padding:clamp(28px,5vw,64px) clamp(20px,4vw,48px);border-left:1px solid {LINE};display:flex;flex-direction:column;justify-content:space-between;position:relative}}
.kicker{{font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.22em;text-transform:uppercase;color:{ACCENT}}}
.hero h1{{writing-mode:vertical-rl;text-orientation:upright;font:600 clamp(80px,9vw,140px)/1.12 "Songti SC","STSong",serif;letter-spacing:.03em;color:{BONE};margin:18px 0 0 auto;white-space:nowrap}}
.hero h1 span{{color:{ACCENT}}}
.en{{font:400 12px/1.6 "SF Mono",Consolas,monospace;letter-spacing:.2em;color:{MUTED};text-align:right;margin-top:12px}}
.hero .deck{{font-size:13px;line-height:1.9;color:{MUTED};max-inline-size:26em;margin-top:18px}}
.meta{{display:grid;grid-template-columns:1fr 1fr;gap:12px 18px;margin-top:18px;font:400 12px/1.6 "SF Mono",Consolas,monospace;color:{MUTED}}}
.meta b{{display:block;color:{BONE};font-weight:500}}
.seal{{position:absolute;right:clamp(18px,4vw,44px);bottom:clamp(18px,4vw,44px);width:64px;height:64px;border:1px solid {ACCENT};border-radius:50%;display:grid;place-items:center;text-align:center;font:500 12px/1.3 "Songti SC","STSong",serif;color:{ACCENT};transform:rotate(-6deg)}}
section{{border-bottom:1px solid {LINE};padding:clamp(42px,6vw,80px) clamp(20px,4vw,56px)}}
.shead{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);margin-bottom:clamp(20px,3vw,34px)}}
.shead h2{{grid-column:1/span 4;font:600 clamp(28px,3.6vw,44px)/1.15 "Songti SC","STSong",serif;color:{BONE}}}
.shead p{{grid-column:6/span 6;font-size:13px;line-height:1.85;color:{MUTED};max-inline-size:34em}}
.strip{{display:flex;gap:18px;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:12px}}
.plate{{flex:0 0 250px;scroll-snap-align:start;text-decoration:none}}
.plate img{{width:250px;height:320px;object-fit:cover;border:1px solid {LINE};transition:transform .5s ease}}
.plate:hover img{{transform:scale(1.012)}}
.plate .no{{font:500 12px/1 "SF Mono",Consolas,monospace;color:{ACCENT};letter-spacing:.12em;margin-top:8px}}
.plate b{{display:block;font:600 16px/1.35 "Songti SC","STSong",serif;color:{BONE};margin:4px 0 2px}}
.plate span{{font:400 12px/1.5 "SF Mono",Consolas,monospace;color:{MUTED}}}
.idx{{width:100%;border-collapse:collapse}}
.idx th{{font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.14em;text-transform:uppercase;color:{MUTED};text-align:left;padding:8px 6px;border-bottom:1px solid {BONE};white-space:nowrap}}
.idx td{{font-size:12px;line-height:1.6;color:{MUTED};padding:12px 6px;border-bottom:1px solid {LINE};vertical-align:top}}
.idx td.n{{font:500 12px/1.5 "SF Mono",Consolas,monospace;color:{ACCENT};width:48px}}
.idx td b{{display:block;font:600 15px/1.35 "Songti SC","STSong",serif;color:{BONE};font-weight:600}}
.idx tr:hover td{{background:{PANEL}}}
.idx .view{{color:{BONE};font:500 12px/1 "SF Mono",Consolas,monospace;text-decoration:none;border-bottom:1px solid {ACCENT};padding-bottom:3px;white-space:nowrap}}
.essay{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,28px)}}
.essay h2{{grid-column:1/span 3;font:600 clamp(26px,3.2vw,38px)/1.2 "Songti SC","STSong",serif;color:{BONE}}}
.essay .body{{grid-column:4/span 6;column-count:2;column-gap:26px;column-rule:1px solid {LINE};font-size:13px;line-height:1.95;color:{BONE}}}
.essay .body p+p{{margin-top:12px}}
.essay .body p:first-child::first-letter{{float:left;font:600 3.2em/1 "Songti SC","STSong",serif;color:{ACCENT};padding:4px 8px 0 0}}
.pull{{break-inside:avoid;margin:16px 0;padding:12px 0 0;border-top:2px solid {ACCENT};font:600 21px/1.45 "Songti SC","STSong",serif;color:{BONE}}}
.pull small{{display:block;margin-top:7px;font:400 12px/1.5 "SF Mono",Consolas,monospace;color:{MUTED};letter-spacing:.08em}}
.essay .side{{grid-column:10/span 3}}
.essay .side img{{width:100%;height:380px;object-fit:cover;border:1px solid {LINE}}}
.essay .side p{{font:400 12px/1.6 "SF Mono",Consolas,monospace;color:{MUTED};margin-top:8px}}
.visit{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,28px)}}
.visit .info{{grid-column:1/span 5}}
.visit .form{{grid-column:7/span 6;border-left:1px solid {LINE};padding-left:clamp(16px,3vw,32px)}}
.visit h3{{font:600 20px/1.3 "Songti SC","STSong",serif;color:{BONE};margin-bottom:12px}}
.visit p,.visit li{{font-size:12px;line-height:1.85;color:{MUTED}}}
.visit ul{{list-style:none;padding:0}}
.visit li{{display:flex;justify-content:space-between;gap:12px;border-bottom:1px solid {LINE};padding:7px 0}}
.visit li b{{color:{BONE};font-weight:500}}
.formgrid{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}}
.field{{display:flex;flex-direction:column;gap:5px}}
.field.full{{grid-column:1/-1}}
label{{font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.1em;color:{MUTED};text-transform:uppercase}}
input,select{{border:1px solid {LINE};background:{PANEL};padding:12px;min-height:40px;color:{BONE};font-size:13px;border-radius:0}}
input:focus,select:focus{{border-color:{ACCENT};outline:none}}
.formgrid .btn{{grid-column:1/-1;justify-self:start;margin-top:4px}}
footer{{padding:22px clamp(20px,4vw,56px);font:400 12px/1.7 "SF Mono",Consolas,monospace;color:{MUTED};display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}}
dialog{{border:1px solid {BONE};padding:0;background:{BG};max-width:min(92vw,1000px);width:100%}}
dialog img{{width:100%;height:auto;display:block}}
dialog .dcap{{padding:12px 12px;font:400 12px/1.6 "SF Mono",Consolas,monospace;color:{MUTED};display:flex;justify-content:space-between;gap:12px}}
dialog button{{border:1px solid {BONE};background:{BG};color:{BONE};padding:6px 12px;font:500 12px/1 "SF Mono",Consolas,monospace;cursor:pointer}}
::backdrop{{background:rgba(8,17,26,.8)}}
@media (max-width:900px){{
  .rail{{display:none}}
  .page{{margin-left:0}}
  .nav{{display:none}}
  .hero{{display:block}}
  .hero-img img{{height:52svh}}
  .hero-copy{{border-left:0;border-top:1px solid {LINE}}}
  .hero h1{{writing-mode:horizontal-tb;font-size:clamp(56px,16vw,96px);max-height:none;margin:14px 0 0}}
  .en{{text-align:left}}
  .shead h2,.shead p,.essay h2,.essay .body,.essay .side,.visit .info,.visit .form{{grid-column:1/-1}}
  .essay .body{{column-count:1}}
  .visit .form{{border-left:0;padding-left:0;border-top:1px solid {LINE};padding-top:18px}}
  .formgrid{{grid-template-columns:1fr}}
  .plate{{flex-basis:200px}}
  .plate img{{width:200px;height:260px}}
  .idx thead{{display:none}}
  .idx td{{display:block;border-bottom:0;padding:4px 0}}
  .idx tr{{display:block;border-bottom:1px solid {LINE};padding:8px 0}}
  .idx td.n{{width:auto}}
}}
@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}}}
"""


def build(out=None):
    plates = "\n".join(f'''<a class="plate" href="#" data-img="assets/hokusai/{f}" data-cap="{zh} · {en} · {date}">
<img src="assets/hokusai/{f}" alt="{zh} — {en}" width="250" height="320" loading="lazy"><span class="no">{no} / PLATE</span><b>{zh}</b><span>{en}<br>{date}</span></a>''' for no, zh, en, date, f, medium, dim in WORKS)
    rows = "\n".join(f'''<tr><td class="n">{no}</td><td><b>{zh}</b>{en}</td><td>{date}</td><td>{medium}</td><td>{dim}</td>
<td><a class="view" href="#" data-img="assets/hokusai/{f}" data-cap="{zh} · {en} · {date}">看大图 →</a></td></tr>''' for no, zh, en, date, f, medium, dim in WORKS)
    html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="{BG},{PANEL},{BONE},{MUTED},{ACCENT},{LINE},{INK},{CREAM}">
<title>NOCTURNE — 北斋：夜与花 / 纸间美术馆</title>
<style>{CSS}</style></head>
<body>
<a class="skip" href="#main">跳到主内容</a>
<aside class="rail" aria-label="展期信息"><span class="v">PAPER MUSEUM / NOCTURNE</span><span class="dot"></span><span class="num">01 / 26</span></aside>
<div class="page">
<header class="top">
  <span class="l"><b>纸间美术馆</b> / 特展 NOCTURNE</span>
  <nav class="nav" aria-label="主导航"><a href="#plates">图版</a><a href="#index">索引</a><a href="#essay">夜读</a><a href="#visit">参观</a></nav>
  <a class="btn acc" href="#visit">预约夜场</a>
</header>
<main id="main">
<section class="hero" style="padding:0">
  <div class="hero-img"><img src="assets/hokusai/seaside.jpg" alt="北斋《冬之海滨村》" width="1200" height="763">
    <span class="credit">Katsushika Hokusai, Seaside Village in Winter, 1814. The Met, Open Access.</span></div>
  <div class="hero-copy">
    <div><p class="kicker">Nocturne / 01 · 2026–27</p>
      <h1>夜与<span>花</span></h1><p class="en">HOKUSAI AFTER DARK</p>
      <p class="deck">把灯关掉，再看北斋。五幅公有领域原作，在深靛蓝里重新排一次：夜不是背景，是留白。</p>
      <div class="meta"><span><b>展期</b>2026.12.20—2027.03.15</span><span><b>夜场</b>周四 18:00—21:00</span>
        <span><b>地点</b>三层 · 西厅</span><span><b>作品</b>5 幅 / 公有领域</span></div>
    </div>
    <a class="btn" href="#plates">进入图版 ↓</a>
      </div>
</section>
<section id="plates"><div class="shead"><h2>图版</h2><p>横向看，像翻一本画帖。每一幅只给编号、名字、年代；点开可看大图。</p></div>
  <div class="strip">{plates}</div>
</section>
<section id="index"><div class="shead"><h2>索引</h2><p>五幅作品的著录信息。夜场灯光较低，建议先看索引，再进展厅。</p></div>
  <table class="idx"><thead><tr><th>No.</th><th>作品</th><th>年代</th><th>材质</th><th>尺寸</th><th></th></tr></thead><tbody>{rows}</tbody></table>
</section>
<section id="essay"><div class="essay">
  <h2>夜读</h2>
  <div class="body">
    <p>北斋画夜，不画黑。他画灯灭之后还剩下的东西：一条路、一只鸟、一朵花的边。深色只是让这些东西浮出来。</p>
    <p>这次把展厅调暗，把文字减到最少。每幅作品只留编号和名字；你先看，再读。读不懂也没关系，夜本来就不负责解释。</p>
    <div class="pull">「夜不是背景，<br>是留白。」<small>策展人 / 2026</small></div>
    <p>如果你只记一件事：看完之后，走到窗边，看一眼真正的夜色。那边的黑，比屏幕里的更深。</p>
  </div>
  <div class="side"><img src="assets/hokusai/bird.jpg" alt="北斋《迦陵频伽》" width="1014" height="1200" loading="lazy"><p>图 / 迦陵频伽，1820–33。鸟身人面，夜里也不睡。</p></div>
</div></section>
<section id="visit"><div class="visit">
  <div class="info"><h3>夜场</h3><ul>
    <li><span>周四</span><b>18:00—21:00</b></li><li><span>最后入场</span><b>20:30</b></li>
    <li><span>夜场票</span><b>¥120</b></li><li><span>会员</span><b>¥80</b></li></ul>
    <p style="margin-top:12px">夜场限 120 人；建议从西厅入口进，逆着常设展走。展厅内禁用闪光灯。</p></div>
  <div class="form"><h3>预约夜场</h3>
    <form class="formgrid" onsubmit="event.preventDefault();this.querySelector('.btn').textContent='已登记 ✓';">
      <div class="field"><label for="n">姓名</label><input id="n" autocomplete="name" required></div>
      <div class="field"><label for="e">邮箱</label><input id="e" type="email" autocomplete="email" required></div>
      <div class="field"><label for="d">日期</label><select id="d"><option>2026-12-24</option><option>2026-12-31</option><option>2027-01-07</option></select></div>
      <div class="field"><label for="p">人数</label><select id="p"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
      <div class="field full"><label for="m">备注</label><input id="m" placeholder="无障碍 / 团体 / 其他"></div>
      <button class="btn acc" type="submit">提交预约</button>
    </form>
  </div>
</div></section>
</main>
<footer><span>纸间美术馆 / NOCTURNE · 2026–27</span><span>图像：The Metropolitan Museum of Art, Open Access（公有领域）</span><span>演示内容</span></footer>
</div>
<dialog id="lb"><img id="li" alt="" width="1200" height="900"><div class="dcap"><span id="lc"></span><button onclick="document.getElementById('lb').close()">关闭</button></div></dialog>
<script>
const lb=document.getElementById('lb'), li=document.getElementById('li'), lc=document.getElementById('lc');
document.querySelectorAll('[data-img]').forEach(a=>a.addEventListener('click',e=>{{e.preventDefault();li.src=a.dataset.img;li.alt=a.dataset.cap;lc.textContent=a.dataset.cap;lb.showModal();}}));
lb.addEventListener('click',e=>{{if(e.target===lb) lb.close();}});
</script>
</body></html>'''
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
    print("nocturne:", len(h), "chars ->", a.out or "(stdout)")
