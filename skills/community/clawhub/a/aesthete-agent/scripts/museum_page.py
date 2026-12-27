#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""museum_page.py — 0.63 复杂页面实验:纸间美术馆 / 北斋展。

真实图像驱动:5 幅大都会博物馆开放版权作品(公有领域),
主视觉、作品墙、策展文章、章节、参观信息、票务表单、活动、灯箱。
纸/墨/朱红/靛青;无渐变/阴影/大圆角。
"""
import os

PAPER = "#F1E8D8"
PAPER2 = "#E7DBC7"
INK = "#1C1A17"
MUTED = "#635A4E"
ACCENT = "#963426"
INDIGO = "#2F4858"
LINE = "#D0C2AC"
CREAM = "#F7F0E2"

WORKS = [
    ("01", "Basket of Flowers with Bamboo Blind", "花篮与竹帘", "ca. 1799–1810", "hero.jpg",
     "纸本设色", "The Met, Open Access"),
    ("02", "Mystical Bird (Karyōbinga)", "迦陵频伽", "1820–33", "bird.jpg",
     "绢本设色", "The Met, Open Access"),
    ("03", "Seaside Village in Winter", "冬之海滨村", "1814", "seaside.jpg",
     "纸本墨绘", "The Met, Open Access"),
    ("04", "Still Life: Cherry Blossoms, Telescope, Sweet Fish", "静物：樱花、望远镜与香鱼", "ca. 1804–13", "stilllife.jpg",
     "纸本设色", "The Met, Open Access"),
    ("05", "Album of Sketches by Hokusai and His Disciples", "北斋与门人画帖", "19th century", "album.jpg",
     "纸本墨绘", "The Met, Open Access"),
]

CSS = f"""
*{{box-sizing:border-box;margin:0}}
html{{color-scheme:light;scroll-padding-top:72px}}
body{{background:{PAPER};color:{INK};font:400 15px/1.75 "PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif;
  font-synthesis:none;text-autospace:normal;font-kerning:normal;font-optical-sizing:auto;-webkit-font-smoothing:antialiased}}
a{{color:inherit;text-underline-offset:.18em;text-decoration-thickness:1px}}
button,input,select{{font:inherit}}
img{{display:block;max-width:100%}}
.skip{{position:absolute;left:-999px;top:8px;background:{PAPER};color:{INK};padding:8px 12px;z-index:40}}
.skip:focus{{left:12px}}
:focus-visible{{outline:2px solid {ACCENT};outline-offset:3px}}
.wrap{{max-width:1280px;margin:0 auto;padding:0 clamp(20px,4vw,56px)}}
header{{position:sticky;top:0;z-index:20;background:{PAPER};border-bottom:1px solid {LINE}}}
.hbar{{display:flex;align-items:center;justify-content:space-between;gap:18px;padding:13px 0}}
.brand{{display:flex;align-items:baseline;gap:12px;min-height:44px;font:600 20px/1 "Songti SC","STSong",serif;letter-spacing:.06em;text-decoration:none}}
.brand small{{font:400 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.16em;color:{MUTED}}}
.nav{{display:flex;gap:22px;font:400 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.08em;color:{MUTED}}}
.nav a{{text-decoration:none;border-bottom:1px solid transparent;padding-bottom:4px}}
.nav a:hover{{border-bottom-color:{ACCENT}}}
.btn{{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 16px;border:1px solid {INK};
  background:transparent;color:{INK};font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.06em;text-decoration:none;cursor:pointer}}
.btn:hover{{background:{INK};color:{PAPER}}}
.btn.acc{{background:{ACCENT};border-color:{ACCENT};color:{CREAM}}}
.btn.acc:hover{{background:{INK};border-color:{INK};color:{PAPER}}}
.hero{{display:grid;grid-template-columns:repeat(12,1fr);border-bottom:1px solid {INK};min-height:78svh}}
.hero-art{{grid-column:1/span 7;position:relative;background:{PAPER2};overflow:hidden}}
.hero-art img{{width:100%;height:100%;object-fit:cover;min-height:52svh}}
.hero-art .cap{{position:absolute;left:12px;bottom:12px;background:{PAPER};padding:6px 9px;font:400 12px/1.5 "SF Mono",Consolas,monospace;color:{MUTED}}}
.hero-copy{{grid-column:8/span 5;padding:clamp(28px,5vw,64px) 0 clamp(28px,5vw,56px) clamp(20px,3vw,42px);display:flex;flex-direction:column;justify-content:center}}
.kicker{{font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.18em;text-transform:uppercase;color:{ACCENT}}}
h1{{font:600 clamp(40px,5.4vw,76px)/1.03 "Songti SC","STSong",serif;letter-spacing:.01em;margin:14px 0 14px;text-wrap:balance}}
.deck{{font-size:13px;line-height:1.85;color:{MUTED};max-inline-size:30em}}
.meta{{display:grid;grid-template-columns:1fr 1fr;gap:8px 16px;margin:22px 0;font:400 12px/1.6 "SF Mono",Consolas,monospace;color:{MUTED}}}
.meta b{{display:block;color:{INK};font-weight:500}}
.actions{{display:flex;gap:12px;flex-wrap:wrap;margin-top:4px}}
.strip{{display:grid;grid-template-columns:repeat(4,1fr);border-bottom:1px solid {INK}}}
.strip div{{padding:12px 16px;border-right:1px solid {LINE};font:400 12px/1.6 "SF Mono",Consolas,monospace;color:{MUTED}}}
.strip div:last-child{{border-right:0}}
.strip b{{display:block;color:{INK};font:600 22px/1.2 "Songti SC","STSong",serif;margin-bottom:2px;font-variant-numeric:tabular-nums}}
section{{border-bottom:1px solid {LINE};padding:clamp(44px,6vw,80px) 0}}
.shead{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);margin-bottom:clamp(22px,3vw,36px)}}
.shead h2{{grid-column:1/span 4;font:600 clamp(28px,3.6vw,44px)/1.15 "Songti SC","STSong",serif}}
.shead p{{grid-column:6/span 6;font-size:13px;line-height:1.8;color:{MUTED};max-inline-size:34em}}
.works{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,22px);align-items:end}}
.work{{position:relative;text-decoration:none}}
.work img{{width:100%;height:100%;object-fit:cover;border:1px solid {LINE};transition:transform .5s ease}}
.work:hover img{{transform:scale(1.015)}}
.work .no{{position:absolute;left:8px;top:8px;background:{PAPER};padding:3px 6px;font:500 12px/1 "SF Mono",Consolas,monospace;color:{ACCENT}}}
.work figcaption{{padding:8px 0 0;font:400 12px/1.6 "SF Mono",Consolas,monospace;color:{MUTED}}}
.work figcaption b{{display:block;font:600 15px/1.4 "Songti SC","STSong",serif;color:{INK};margin-bottom:2px}}
.w1{{grid-column:1/span 7;grid-row:1/span 2}}
.w1 img{{height:520px;object-fit:cover}}
.w2{{grid-column:8/span 5}}
.w2 img{{height:250px;object-fit:cover}}
.w3{{grid-column:8/span 5}}
.w3 img{{height:250px;object-fit:cover}}
.w4{{grid-column:1/span 6;margin-top:16px}}
.w4 img{{height:320px;object-fit:cover}}
.w5{{grid-column:7/span 6;margin-top:16px}}
.w5 img{{height:320px;object-fit:cover}}
.essay{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,28px)}}
.essay h2{{grid-column:1/span 3;font:600 clamp(26px,3.2vw,38px)/1.2 "Songti SC","STSong",serif}}
.essay .body{{grid-column:4/span 6;column-count:2;column-gap:26px;column-rule:1px solid {LINE};font-size:13px;line-height:1.9;color:{INK}}}
.essay .body p+p{{margin-top:12px}}
.essay .body p:first-child::first-letter{{float:left;font:600 3.2em/1 "Songti SC","STSong",serif;color:{ACCENT};padding:4px 8px 0 0}}
.pull{{break-inside:avoid;margin:16px 0;padding:12px 0 0;border-top:2px solid {ACCENT};font:600 20px/1.4 "Songti SC","STSong",serif;color:{INK}}}
.pull small{{display:block;margin-top:7px;font:400 12px/1.5 "SF Mono",Consolas,monospace;letter-spacing:.08em;color:{MUTED}}}
.essay .side{{grid-column:10/span 3}}
.essay .side img{{border:1px solid {LINE};height:420px;width:100%;object-fit:cover}}
.essay .side p{{font:400 12px/1.6 "SF Mono",Consolas,monospace;color:{MUTED};margin-top:8px}}
.chapters{{display:flex;flex-direction:column;gap:0}}
.chapter{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);padding:20px 0;border-top:1px solid {LINE};align-items:center}}
.chapter .n{{grid-column:1/span 1;font:600 30px/1 "Songti SC","STSong",serif;color:{ACCENT}}}
.chapter h3{{grid-column:2/span 3;font:600 24px/1.25 "Songti SC","STSong",serif}}
.chapter p{{grid-column:6/span 4;font-size:13px;line-height:1.8;color:{MUTED}}}
.chapter img{{grid-column:10/span 3;width:100%;height:180px;object-fit:cover;border:1px solid {LINE}}}
.visit{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,28px)}}
.visit .hours{{grid-column:1/span 4}}
.visit .tickets{{grid-column:5/span 4}}
.visit .map{{grid-column:9/span 4}}
.visit h3{{font:600 20px/1.3 "Songti SC","STSong",serif;margin-bottom:8px}}
.visit p,.visit li{{font-size:12px;line-height:1.8;color:{MUTED}}}
.visit ul{{list-style:none;padding:0}}
.visit li{{display:flex;justify-content:space-between;gap:12px;border-bottom:1px solid {LINE};padding:6px 0}}
.visit li b{{color:{INK};font-weight:500}}
.map svg{{width:100%;height:auto;border:1px solid {LINE};background:{PAPER2}}}
.events{{display:flex;flex-direction:column}}
.event{{display:grid;grid-template-columns:120px 1fr auto;gap:16px;align-items:center;padding:14px 0;border-top:1px solid {LINE}}}
.event .date{{font:500 12px/1.5 "SF Mono",Consolas,monospace;color:{ACCENT}}}
.event h3{{font:600 18px/1.3 "Songti SC","STSong",serif}}
.event p{{font-size:12px;color:{MUTED}}}
.event .tag{{font:400 12px/1 "SF Mono",Consolas,monospace;border:1px solid {LINE};padding:4px 6px;color:{MUTED}}}
.booking{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,28px);align-items:start}}
.booking h2{{grid-column:1/span 4;font:600 clamp(28px,3.6vw,44px)/1.15 "Songti SC","STSong",serif}}
.form{{grid-column:6/span 7;display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.field{{display:flex;flex-direction:column;gap:5px}}
.field.full{{grid-column:1/-1}}
label{{font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.08em;color:{MUTED};text-transform:uppercase}}
input,select{{border:1px solid {LINE};background:{CREAM};padding:12px;min-height:40px;color:{INK};font-size:13px;border-radius:0}}
input:focus,select:focus{{border-color:{ACCENT};outline:none}}
.form .btn{{grid-column:1/-1;justify-self:start;margin-top:4px}}
footer{{padding:24px 0;font:400 12px/1.7 "SF Mono",Consolas,monospace;color:{MUTED};display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}}
dialog{{border:1px solid {INK};padding:0;background:{PAPER};max-width:min(92vw,1000px);width:100%}}
dialog img{{width:100%;height:auto;display:block}}
dialog .dcap{{padding:12px 12px;font:400 12px/1.6 "SF Mono",Consolas,monospace;color:{MUTED};display:flex;justify-content:space-between;gap:12px}}
dialog button{{border:1px solid {INK};background:{PAPER};padding:6px 12px;font:500 12px/1 "SF Mono",Consolas,monospace;cursor:pointer}}
::backdrop{{background:rgba(28,26,23,.72)}}
@media (max-width:900px){{
  .nav{{display:none}}
  .hero{{display:block}}
  .hero-art img{{min-height:46svh}}
  .hero-copy{{padding:24px 0 28px}}
  .strip{{grid-template-columns:1fr 1fr}}
  .strip div{{border-bottom:1px solid {LINE}}}
  .shead h2,.shead p,.essay h2,.essay .body,.essay .side,.chapter .n,.chapter h3,.chapter p,.chapter img,
  .visit .hours,.visit .tickets,.visit .map,.booking h2,.form{{grid-column:1/-1}}
  .works{{display:flex;flex-direction:column}}
  .w1,.w2,.w3,.w4,.w5{{grid-column:1/-1;grid-row:auto;margin-top:0}}
  .w1 img,.w2 img,.w3 img,.w4 img,.w5 img{{height:240px}}
  .essay .body{{column-count:1}}
  .chapter{{display:grid;grid-template-columns:auto 1fr;gap:8px 12px}}
  .chapter img{{grid-column:1/-1;margin-top:8px}}
  .event{{grid-template-columns:90px 1fr;gap:8px 12px}}
  .event .tag{{grid-column:2/3;justify-self:start}}
  .form{{grid-template-columns:1fr}}
}}
@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{transition:none!important;animation:none!important}}}}
"""


def build(out=None):
    works = []
    for no, en, zh, date, f, medium, credit in WORKS:
        works.append(f'''<figure class="work w{int(no)}"><a href="#" data-img="assets/hokusai/{f}" data-cap="{zh} · {en} · {date} · {credit}">
<img src="assets/hokusai/{f}" alt="{zh} — {en}" width="1200" height="900" loading="lazy"><span class="no">{no}</span></a>
<figcaption><b>{zh}</b>{en}<br>{date} · {medium} · {credit}</figcaption></figure>''')
    works = "\n".join(works)
    html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="{PAPER},{PAPER2},{INK},{MUTED},{ACCENT},{INDIGO},{LINE},{CREAM}">
<title>北斋：花鸟与风景 — 纸间美术馆</title>
<style>{CSS}</style></head>
<body>
<a class="skip" href="#main">跳到主内容</a>
<header><div class="wrap hbar">
  <a class="brand" href="#main">纸间美术馆<small>PAPER MUSEUM</small></a>
  <nav class="nav" aria-label="主导航"><a href="#works">作品</a><a href="#essay">策展</a><a href="#visit">参观</a><a href="#events">活动</a></nav>
  <a class="btn acc" href="#booking">预约参观</a>
</div></header>
<main id="main">
<section class="hero" style="padding:0">
  <div class="hero-art"><img src="assets/hokusai/hero.jpg" alt="北斋《花篮与竹帘》" width="1800" height="1200">
    <span class="cap">Katsushika Hokusai, Basket of Flowers with Bamboo Blind, ca. 1799–1810. The Met, Open Access.</span></div>
  <div class="hero-copy">
    <p class="kicker">Special exhibition / 2026–27</p>
    <h1>北斋：<br>花鸟与风景。</h1>
    <p class="deck">五幅大都会博物馆开放版权作品，从花篮、迦陵频伽到冬之海滨。看一位画家如何把“看”变成秩序。</p>
    <div class="meta"><span><b>展期</b>2026.12.20—2027.03.15</span><span><b>地点</b>三层 · 特展厅</span>
      <span><b>作品</b>5 幅 / 公有领域</span><span><b>时长</b>约 45 分钟</span></div>
    <div class="actions"><a class="btn acc" href="#booking">预约参观</a><a class="btn" href="#works">先看作品</a></div>
  </div>
</section>
<div class="wrap"><div class="strip">
  <div><b>05</b>原作 / 公有领域</div><div><b>03</b>章节 / 花 · 鸟 · 景</div>
  <div><b>45′</b>建议参观时长</div><div><b>免费</b>会员与 12 岁以下</div>
</div></div>
<section id="works"><div class="wrap">
  <div class="shead"><h2>精选作品</h2><p>五幅作品，五种看法：花是秩序，鸟是动势，风景是留白。点开可看大图。</p></div>
  <div class="works">{works}</div>
</div></section>
<section id="essay"><div class="wrap essay">
  <h2>策展手记</h2>
  <div class="body">
    <p>北斋的画里，花不是装饰，鸟也不是点缀。它们各自占一个位置，彼此让出呼吸。你看一朵花，先看到的是它的边，再看到它周围的空。</p>
    <p>这次我们只选五幅，不按年代，按“看”的顺序：先看花，再看鸟，最后看风景。花教你对齐，鸟教你动势，风景教你在空处停住。</p>
    <div class="pull">「留白不是没有画，<br>是让画有地方呼吸。」<small>策展人 / 2026</small></div>
    <p>展厅里的文字很少。每幅作品只给名称、年代和一句看的方法。其余交给你自己。</p>
  </div>
  <div class="side"><img src="assets/hokusai/bird.jpg" alt="北斋《迦陵频伽》局部" width="1014" height="1200">
    <p>图 / 迦陵频伽（Karyōbinga），1820–33。鸟身人面，既是鸟，也是人。</p></div>
</div></section>
<section><div class="wrap">
  <div class="shead"><h2>展览结构</h2><p>三个章节，不是三个房间；是一条从“看花”走到“看空”的路线。</p></div>
  <div class="chapters">
    <div class="chapter"><span class="n">01</span><h3>花与器</h3><p>花篮、竹帘、静物。看物与物之间留出的距离；颜色不超过三种，重点只有一个。</p><img src="assets/hokusai/stilllife.jpg" alt="北斋静物" width="1200" height="915" loading="lazy"></div>
    <div class="chapter"><span class="n">02</span><h3>鸟与势</h3><p>迦陵频伽与鸡。看动势从哪里起，在哪里收；一笔的方向决定整幅画的呼吸。</p><img src="assets/hokusai/bird.jpg" alt="北斋迦陵频伽" width="1014" height="1200" loading="lazy"></div>
    <div class="chapter"><span class="n">03</span><h3>景与空</h3><p>冬之海滨、画帖。看大面积的空如何托住一个小小的人或屋；空不是缺，是让。</p><img src="assets/hokusai/seaside.jpg" alt="北斋冬之海滨村" width="1200" height="763" loading="lazy"></div>
  </div>
</div></section>
<section id="visit"><div class="wrap">
  <div class="shead"><h2>参观</h2><p>周三至周日 10:00—18:00；周四延长至 21:00。建议从三层特展厅开始，逆向走一遍。</p></div>
  <div class="visit">
    <div class="hours"><h3>开放时间</h3><ul>
      <li><span>周三—周日</span><b>10:00—18:00</b></li><li><span>周四</span><b>10:00—21:00</b></li>
      <li><span>周一、周二</span><b>闭馆</b></li><li><span>最后入场</span><b>闭馆前 30 分钟</b></li></ul>
      <p style="margin-top:8px">无障碍：电梯直达三层；轮椅可租借；语音导览免费。</p></div>
    <div class="tickets"><h3>票务</h3><ul>
      <li><span>成人</span><b>¥80</b></li><li><span>学生 / 65+</span><b>¥50</b></li>
      <li><span>会员 / 12 岁以下</span><b>免费</b></li><li><span>团体（10 人+）</span><b>¥60 / 人</b></li></ul>
      <p style="margin-top:8px">门票含常设展；特展入口在三层西侧。</p></div>
    <div class="map"><h3>三层平面</h3>
      <svg viewBox="0 0 320 220" role="img" aria-labelledby="m-t m-d"><title id="m-t">三层平面图</title><desc id="m-d">特展厅位于西侧，入口在东侧，电梯与洗手间在北侧。</desc>
        <rect x="8" y="8" width="304" height="204" fill="{PAPER2}" stroke="{LINE}"/>
        <rect x="24" y="72" width="150" height="104" fill="{ACCENT}" opacity=".16" stroke="{ACCENT}"/>
        <text x="36" y="96" font-family="SF Mono,monospace" font-size="12" fill="{INK}">特展厅 / SPECIAL</text>
        <text x="36" y="116" font-family="SF Mono,monospace" font-size="12" fill="{MUTED}">花 · 鸟 · 景</text>
        <rect x="210" y="72" width="78" height="56" fill="none" stroke="{LINE}"/><text x="222" y="94" font-size="12" font-family="SF Mono,monospace" fill="{MUTED}">入口</text>
        <rect x="210" y="150" width="78" height="34" fill="none" stroke="{LINE}"/><text x="222" y="170" font-size="12" font-family="SF Mono,monospace" fill="{MUTED}">电梯</text>
        <path d="M188 124 H210" stroke="{ACCENT}" stroke-width="2"/><path d="M204 119 l6 5 -6 5" fill="none" stroke="{ACCENT}" stroke-width="2"/>
      </svg></div>
  </div>
</div></section>
<section id="events"><div class="wrap">
  <div class="shead"><h2>活动</h2><p>三场与展览同频的活动；每场 20 人，会员优先。</p></div>
  <div class="events">
    <div class="event"><span class="date">2027.01.09<br>14:00</span><div><h3>看花：从花篮到留白</h3><p>策展人导览 + 现场速写；自带铅笔。</p></div><span class="tag">导览 / 20 人</span></div>
    <div class="event"><span class="date">2027.01.23<br>19:00</span><div><h3>鸟的动势：一笔的方向</h3><p>书法与绘画的共用笔法；从迦陵频伽讲到鸡。</p></div><span class="tag">工作坊 / 20 人</span></div>
    <div class="event"><span class="date">2027.02.06<br>10:30</span><div><h3>风景里的空</h3><p>带一件自己的小物，放进一幅“空”的构图里。</p></div><span class="tag">亲子 / 20 人</span></div>
  </div>
</div></section>
<section id="booking"><div class="wrap booking">
  <h2>预约<br>参观。</h2>
  <form class="form" onsubmit="event.preventDefault();this.querySelector('.btn').textContent='已登记 ✓';">
    <div class="field"><label for="name">姓名</label><input id="name" name="name" autocomplete="name" required></div>
    <div class="field"><label for="email">邮箱</label><input id="email" name="email" type="email" autocomplete="email" required></div>
    <div class="field"><label for="date">日期</label><select id="date" name="date"><option>2026-12-20</option><option>2026-12-24</option><option>2026-12-31</option></select></div>
    <div class="field"><label for="num">人数</label><select id="num" name="num"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
    <div class="field full"><label for="note">备注</label><input id="note" name="note" placeholder="无障碍需求 / 团体 / 其他"></div>
    <button class="btn acc" type="submit">提交预约</button>
  </form>
</div></section>
</main>
<footer><div class="wrap" style="display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap">
  <span>纸间美术馆 / PAPER MUSEUM · 2026–27</span>
  <span>图像：The Metropolitan Museum of Art, Open Access（公有领域）</span>
  <span>展览信息为演示内容</span></div></footer>
<dialog id="lb"><img id="lb-img" alt="" width="1200" height="900"><div class="dcap"><span id="lb-cap"></span><button onclick="document.getElementById('lb').close()">关闭</button></div></dialog>
<script>
const lb=document.getElementById('lb'), li=document.getElementById('lb-img'), lc=document.getElementById('lb-cap');
document.querySelectorAll('[data-img]').forEach(a=>a.addEventListener('click',e=>{{
  e.preventDefault(); li.src=a.dataset.img; li.alt=a.dataset.cap; lc.textContent=a.dataset.cap; lb.showModal();
}}));
lb.addEventListener('click',e=>{{ if(e.target===lb) lb.close(); }});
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
    print("museum:", len(h), "chars ->", a.out or "(stdout)")
