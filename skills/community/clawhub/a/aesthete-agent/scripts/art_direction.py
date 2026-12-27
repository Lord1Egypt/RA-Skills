#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""art_direction.py — 0.51 Paper & Ink 编辑方向生成器。

设计法则(来自 2026-12 三路研究,见 references/editorial-direction.md):
- 色:纸 90% + 墨/灰面 + 强调 ≤5%,强调彩度按面积封顶;无纯白/纯黑/阴影/大圆角。
- 字:serif display / sans text / mono meta 三角色;正文 17px/1.75,行长 34em。
- 版:12 列非对称(7:5),hairline,章节号,图注/引文/页码,furniture 完整。
- 材:纸感 tint + 墨色 + 1px 线;一处深色幕;零阴影,圆角 ≤2px。
"""
import math
import os
import sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _pf():
    import palette_forge as pf
    return pf


def _fit(L, C, H):
    pf = _pf()
    return pf.hex_from_oklch(L, pf.gamut_fit(L, C, H), H)


def paper_ink(hexes):
    """从任意色板派生 Paper & Ink 角色(OKLCH,中性带色相,强调按面积降彩)。"""
    pf = _pf()
    ls = [(h, pf.oklch_from_hex(h)) for h in hexes]
    light = max(ls, key=lambda x: x[1][0])
    dark = min(ls, key=lambda x: x[1][0])
    chrom = max(ls, key=lambda x: x[1][1])
    Lp, Cp, Hp = light[1]
    Ld, Cd, Hd = dark[1]
    La, Ca, Ha = chrom[1]
    paper = _fit(0.962, min(max(Cp * 0.35, 0.004), 0.014), Hp)
    paper2 = _fit(0.925, min(max(Cp * 0.45, 0.006), 0.018), Hp)
    ink = _fit(0.215, min(max(Cd * 0.35, 0.004), 0.016), Hd)
    ink2 = _fit(0.44, min(max(Cd * 0.35, 0.004), 0.014), Hd)
    ink3 = _fit(0.50, min(max(Cd * 0.30, 0.004), 0.012), Hd)
    accent = _fit(0.48, min(Ca, 0.16), Ha)
    for L in (0.48, 0.45, 0.42, 0.40, 0.38, 0.36):
        cand = _fit(L, min(Ca, 0.16), Ha)
        accent = cand
        if pf.contrast_ratio(cand, paper) >= 4.5:
            break
    dark_bg = _fit(0.16, min(max(Cd * 0.40, 0.006), 0.025), Hd)
    on_dark = _fit(0.93, min(max(Cp * 0.30, 0.004), 0.012), Hp)
    return {
        "paper": paper, "paper2": paper2, "ink": ink, "ink2": ink2,
        "ink3": ink3, "accent": accent, "dark": dark_bg, "on_dark": on_dark,
    }


def night_ink(hexes):
    """夜读配对(0.59):同一色板派生深底角色;结论幕反转为浅纸色。
    纸=深暖灰(L≈.185),墨=亮纸色;强调在深底上保持 ≥4.5:1。"""
    pf = _pf()
    ls = [(h, pf.oklch_from_hex(h)) for h in hexes]
    light = max(ls, key=lambda x: x[1][0])
    dark = min(ls, key=lambda x: x[1][0])
    chrom = max(ls, key=lambda x: x[1][1])
    Lp, Cp, Hp = light[1]
    Ld, Cd, Hd = dark[1]
    La, Ca, Ha = chrom[1]
    paper = _fit(0.185, min(max(Cd * 0.45, 0.006), 0.020), Hd)
    paper2 = _fit(0.225, min(max(Cd * 0.50, 0.008), 0.024), Hd)
    ink = _fit(0.940, min(max(Cp * 0.30, 0.004), 0.012), Hp)
    ink2 = _fit(0.800, min(max(Cp * 0.28, 0.004), 0.012), Hp)
    ink3 = _fit(0.640, min(max(Cp * 0.25, 0.004), 0.010), Hp)
    accent = _fit(0.74, min(Ca, 0.14), Ha)
    for L in (0.74, 0.72, 0.70, 0.68, 0.66, 0.64, 0.62):
        cand = _fit(L, min(Ca, 0.14), Ha)
        accent = cand
        if pf.contrast_ratio(cand, paper) >= 4.5:
            break
    # 反向幕:浅纸底 + 深墨字(夜读版的“结论幕”)
    act_bg = _fit(0.930, min(max(Cp * 0.35, 0.004), 0.014), Hp)
    act_fg = _fit(0.190, min(max(Cd * 0.40, 0.006), 0.018), Hd)
    return {
        "paper": paper, "paper2": paper2, "ink": ink, "ink2": ink2,
        "ink3": ink3, "accent": accent, "dark": act_bg, "on_dark": act_fg,
    }


def apply_mode(html, mode, direction):
    """显式模式页:color-scheme 与 data-mode 同时落地(不做自动跟随)。"""
    if mode != "dark":
        return html
    html = html.replace("color-scheme:light", "color-scheme:dark", 1)
    return html.replace("<body", '<body data-mode="dark"', 1)


PRINT_CSS = Template(r"""
@page{size:A4;margin:16mm 14mm 18mm}
@media print{
  html{color-scheme:light}
  body{background:#FEFDFB!important;color:#$ink!important;font-size:12px;line-height:1.55}
  .wrap{max-width:none;padding:0}
  .skip,.skip-link,.nav,header nav,.btn{display:none!important}
  header{border-bottom:1px solid #$ink;padding:0 0 8px}
  .brand small{color:#$ink2!important}
  .hero{padding:14mm 0 8mm}
  .section,.dark,.inverse,.method,.cta,.quote{padding:9mm 0}
  .dark,.inverse{break-inside:avoid;background:transparent!important;color:#$ink!important;
    border-top:1px solid #$ink;border-bottom:1px solid #$ink}
  .dark *,.inverse *{color:#$ink!important;background:transparent!important}
  .dark .step,.dark .principle{border-color:#$ink!important}
  .ledger{background:transparent!important;border-color:#$ink!important}
  .hero-copy{grid-column:1/span 7!important}
  .hero-aside{grid-column:9/span 4!important;margin-top:0!important}
  .hero-ledger{grid-column:9/span 4!important}
  .shead{break-after:avoid}
  .shead h2{grid-column:1/span 4!important}
  .shead p{grid-column:6/span 5!important}
  .finding .no{grid-column:1/span 1!important}
  .finding h3{grid-column:2/span 4!important}
  .finding p{grid-column:6/span 5!important}
  .finding .val{grid-column:11/span 2!important;text-align:right!important}
  .method h2{grid-column:1/span 3!important}
  .method .notes{grid-column:5/span 8!important}
  .cta h2{grid-column:1/span 6!important}
  .cta p{grid-column:1/span 5!important}
  .cta .act{grid-column:9/span 4!important;text-align:right!important}
  .work .no{grid-column:1/span 1!important}
  .work a{grid-column:2/span 4!important}
  .work p{grid-column:6/span 4!important}
  .work .price{grid-column:10/span 3!important;text-align:right!important}
  .steps,.facts,.cap-grid,.principles{grid-template-columns:repeat(3,1fr)!important}
  .step,.fact,.cap,.principle{border-right:1px solid #$ink!important;border-bottom:0!important;padding:0 12px!important}
  .step:last-child,.fact:last-child,.cap:last-child,.principle:last-child{border-right:0!important}
  .project>*{grid-row:1!important}
  .project.a .idx{grid-column:1/span 1!important}
  .project.a .title{grid-column:2/span 6!important}
  .project.a .meta{grid-column:9/span 4!important}
  .project.b .title{grid-column:1/span 6!important}
  .project.b .idx{grid-column:7/span 1!important;text-align:center!important}
  .project.b .meta{grid-column:8/span 5!important}
  .feature .no{grid-column:1/span 1!important}
  .feature h3{grid-column:2/span 4!important}
  .feature p{grid-column:6/span 5!important}
  .feature .state{grid-column:11/span 2!important;text-align:right!important;margin-top:0!important}
  .price h3{grid-column:1/span 3!important}
  .price p{grid-column:4/span 5!important}
  .price b{grid-column:9/span 2!important;text-align:right!important}
  .price a{grid-column:11/span 2!important;text-align:right!important;justify-self:end!important}
  .foot .a{grid-column:1/span 5!important}
  .foot .b{grid-column:7/span 3!important}
  .foot .c{grid-column:10/span 3!important;text-align:right!important}
  .multiples{grid-template-columns:1fr 1fr!important}
  h1{font-size:2.8em;line-height:1.2}
  h2{font-size:1.8em}
  h3{font-size:1.3em}
  p,li{orphans:3;widows:3}
  figure,table,tr,.work,.step,.finding,.project,.mcell,.principle{break-inside:avoid}
  thead{display:table-header-group}
  a{color:inherit!important;text-decoration:none}
  a[href^="http"]::after{content:" (" attr(href) ")";font-size:12px;color:#$ink2}
  .viz-svg{max-width:100%!important;break-inside:avoid}
  svg,.bar-fill{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .mcell{border-color:#$ink2!important}
  footer{border-top:1px solid #$ink;padding-top:8mm}
  .folio,.caption{color:#$ink2!important}
  .folio{display:none!important}
}
""")


def print_css(c):
    """打印版式:永远用明色角色(夜读页打印到白纸也是深字)。"""
    return PRINT_CSS.substitute(**c)


MOBILE_CSS = """
.viz-m{display:none}
@media (max-width:600px){
  .wrap{padding:0 20px}
  .nav{gap:16px}
  .nav a{display:inline-flex;align-items:center;min-height:44px;padding:0}
  .brand{display:inline-flex;flex-direction:column;justify-content:center;min-height:44px}
  .hero-link,.talk a,.go{display:inline-flex;align-items:center;min-height:44px;padding-top:0;padding-bottom:0}
  .btn{display:inline-flex;align-items:center;min-height:44px;padding-top:0;padding-bottom:0}
  .hero{padding:40px 0 24px}
  .section{padding:40px 0}
  .shead{gap:8px;margin-bottom:24px}
  .shead h2{font-size:28px}
  .shead p{font-size:14px}
  h1{font-size:clamp(34px,10.5vw,44px);line-height:1.15}
  .finding{grid-template-columns:auto 1fr auto;gap:6px 10px}
  .finding .no{grid-column:1!important;grid-row:1}
  .finding h3{grid-column:2!important;grid-row:1}
  .finding .val{grid-column:3!important;grid-row:1;font-size:22px;min-width:max-content;text-align:right}
  .finding p{grid-column:2/4!important;grid-row:2}
  .work{grid-template-columns:auto 1fr auto;gap:6px 10px}
  .work .no{grid-column:1!important;grid-row:1}
  .work a{grid-column:2!important;grid-row:1}
  .work .price{grid-column:3!important;grid-row:1;white-space:nowrap;font-size:14px}
  .work p{grid-column:2/4!important;grid-row:2}
  .spec table{table-layout:fixed;width:100%}
  .spec th,.spec td{white-space:normal;word-break:break-word}
  .spec th{width:6.5em}
  .table-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
  table{min-width:0}
  .bar-row{grid-template-columns:4.4em 1fr 3.6em;gap:10px}
  .caption{max-inline-size:none}
  .cta .act{text-align:left;margin-top:12px}
  .viz-d{display:none!important}
  .viz-m{display:block}
}
"""


def mobile_css():
    return MOBILE_CSS


CSS = Template(r"""
*{box-sizing:border-box;margin:0}
html{color-scheme:light;scroll-behavior:smooth}
body{background:#$paper;color:#$ink2;--measure:34em;--line-strong:var(--line-strong);--line:var(--line);--line-soft:var(--line-soft);--line-faint:var(--line-faint);--line-dark:var(--line-dark);--line-dark-soft:var(--line-dark-soft);font:400 17px/1.75 $sans;
  font-synthesis:none;text-autospace:normal;font-kerning:normal;font-optical-sizing:auto;font-variant-numeric:oldstyle-nums proportional-nums;text-wrap:pretty;-webkit-font-smoothing:antialiased}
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
.hero{padding:clamp(64px,10vw,128px) 0 clamp(56px,8vw,96px)}
.grid{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,24px)}
.hero-copy{grid-column:1/span 7}
.hero-aside{grid-column:9/span 4;align-self:end}
.kicker{font:500 12px/1 $mono;letter-spacing:.18em;text-transform:uppercase;color:#$accent}
h1{font:600 clamp(40px,5.6vw,72px)/1.1 $serif;letter-spacing:.01em;color:#$ink;
  margin:20px 0 24px;max-inline-size:10em;text-wrap:balance}
.deck{font-size:17px;line-height:1.75;max-inline-size:30em;color:#$ink2;text-wrap:pretty}
.hero-link{display:inline-block;margin-top:30px;font:500 13px/1 $mono;letter-spacing:.08em;
  color:#$ink;border-bottom:1px solid #$accent;padding-bottom:5px;text-decoration:none}
.ledger{border:1px solid var(--line-strong);background:#$paper2;padding:24px;border-radius:2px}
.ledger .lab{font:500 12px/1 $mono;letter-spacing:.14em;color:#$ink3;text-transform:uppercase}
.ledger .big{font:600 64px/1 $serif;color:#$ink;margin:14px 0 18px;font-variant-numeric:tabular-nums}
.spec{display:grid;grid-template-columns:auto 1fr;gap:8px 16px;font-size:12px;line-height:1.5;color:#$ink2}
.spec b{font-weight:500;color:#$ink3;font-family:$mono;font-size:12px;letter-spacing:.06em;text-transform:uppercase}
.section{border-top:1px solid var(--line);padding:clamp(56px,8vw,96px) 0}
.shead{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,24px);margin-bottom:36px}
.shead h2{grid-column:1/span 4;font:600 clamp(28px,3.4vw,40px)/1.2 $serif;color:#$ink;letter-spacing:.01em}
.shead p{grid-column:6/span 5;font-size:15px;line-height:1.7;color:#$ink2;max-inline-size:34em}
.works{border-top:1px solid var(--line)}
.work{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,1.6vw,24px);
  padding:18px 0;border-bottom:1px solid var(--line-soft);align-items:baseline}
.work .no{grid-column:1/span 1;font:400 12px/1.4 $mono;color:#$ink3}
.work a{grid-column:2/span 4;text-decoration:none}
.work h3{font:500 19px/1.3 $serif;color:#$ink}
.work p{grid-column:6/span 4;font-size:13px;line-height:1.6;color:#$ink2}
.work .price{grid-column:10/span 3;text-align:right;font:500 15px/1.4 $serif;color:#$ink;
  font-variant-numeric:tabular-nums lining-nums}
.work a:hover h3{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
.dark{background:#$dark;color:#$on_dark;border-top:0}
.dark .shead h2{color:#$on_dark}
.dark .shead p{color:color-mix(in oklab,#$on_dark 72%,transparent)}
.dark .line{border-color:var(--line-dark)}
.steps{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--line-dark)}
.step{padding:28px 28px 0;border-right:1px solid var(--line-dark-soft)}
.step:last-child{border-right:0}
.step .no{font:400 12px/1 $mono;letter-spacing:.1em;color:color-mix(in oklab,#$on_dark 55%,transparent)}
.step h3{font:500 22px/1.3 $serif;color:#$on_dark;margin:14px 0 10px}
.step p{font-size:13px;line-height:1.7;color:color-mix(in oklab,#$on_dark 72%,transparent);max-inline-size:26em}
.quote{padding:clamp(72px,10vw,120px) 0}
.quote blockquote{font:500 clamp(28px,3.6vw,44px)/1.45 $serif;color:#$ink;max-inline-size:23em;letter-spacing:.005em}
.quote cite{display:block;margin-top:22px;font:400 12px/1.5 $mono;letter-spacing:.08em;color:#$ink3;font-style:normal}
.cta{padding:clamp(56px,8vw,96px) 0;border-top:1px solid var(--line)}
.cta .grid{align-items:end}
.cta h2{grid-column:1/span 6;font:600 clamp(30px,4vw,48px)/1.2 $serif;color:#$ink}
.cta p{grid-column:1/span 5;margin-top:14px;font-size:13px;line-height:1.7;color:#$ink2}
.cta .act{grid-column:9/span 4;text-align:right}
.btn{display:inline-block;background:#$accent;color:#$paper;text-decoration:none;
  font:500 13px/1 $sans;letter-spacing:.06em;padding:14px 22px;border-radius:2px;transition:opacity 150ms ease}
.btn:hover{opacity:.9}
footer{border-top:1px solid var(--line);padding:30px 0;font-size:12px;line-height:1.7;color:#$ink3}
.foot{display:grid;grid-template-columns:repeat(12,1fr);gap:16px}
.foot .a{grid-column:1/span 5}.foot .b{grid-column:7/span 3}.foot .c{grid-column:10/span 3;text-align:right}
@media (max-width:900px){
  .hero-copy,.hero-aside,.shead h2,.shead p,.cta h2,.cta p,.cta .act{grid-column:1/-1}
  .hero-aside{margin-top:36px}
  .work .no{grid-column:1/span 1}.work a{grid-column:2/span 11}
  .work p{grid-column:2/span 8}.work .price{grid-column:10/span 3;text-align:right}
  .steps{grid-template-columns:1fr}
  .step{border-right:0;border-bottom:1px solid var(--line-dark-soft);padding:24px 0}
  .foot .a,.foot .b,.foot .c{grid-column:1/-1;text-align:left}
}
@supports (hanging-punctuation:first){h1,h2{hanging-punctuation:first last}}
@supports (text-spacing-trim:space-all){body{text-spacing-trim:space-all}}
.folio{font:400 12px/1 $mono;letter-spacing:.12em;color:#$ink3;font-variant-numeric:oldstyle-nums}
.caption{font-size:12px;line-height:1.6;color:#$ink2;max-inline-size:26em}

@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}}
""")


HTML = Template(r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="$meta">
<title>$brand — $tagline</title>
<style>$css</style>
</head>
<body>
<a class="skip" href="#main">跳到主内容</a>
<header><div class="wrap hbar">
  <a class="brand" href="#main">$brand<small>$brand_en — $tagline</small></a>
  <nav class="nav" aria-label="主导航">
    <a href="#works">作品</a><a href="#method">方法</a><a href="#contact">预约</a>
  </nav>
</div></header>

<main id="main">
<section class="hero"><div class="wrap grid">
  <div class="hero-copy">
    <p class="kicker">$kicker</p>
    <h1>$headline</h1>
    <p class="deck">$deck</p>
    <a class="hero-link" href="#works">看作品与档期</a>
  </div>
  <aside class="hero-aside">
    <div class="ledger">
      <p class="lab">Material ledger / 01</p>
      <p class="big">$big_num</p>
      <div class="spec">
        <b>树种</b><span>$spec_wood</span>
        <b>含水率</b><span>$spec_moisture</span>
        <b>工艺</b><span>$spec_craft</span>
        <b>交期</b><span>$spec_lead</span>
      </div>
    </div>
  </aside>
</div></section>

<section class="section" id="works"><div class="wrap">
  <div class="shead">
    <h2>精选作品</h2>
    <p>每批只做六件。木料来源、含水率与手检次数写在随附卡上，可查证。</p>
  </div>
  <div class="works">$works</div>
</div></section>

<section class="section dark" id="method"><div class="wrap">
  <div class="shead">
    <h2>方法三步</h2>
    <p class="line">为什么快不了：每一道都留了返工的时间。慢，是材料的要求，不是姿态。</p>
  </div>
  <div class="steps">
    <div class="step"><p class="no">01 / 选料</p><h3>选料</h3><p>老料只取已知产地；含水率超过 12% 不开料。每块板先放两周，等它自己稳定。</p></div>
    <div class="step"><p class="no">02 / 开料</p><h3>开料</h3><p>按纹理下刀；裂纹做可修榫，不拿腻子掩盖。尺寸留 3mm，给木头留呼吸。</p></div>
    <div class="step"><p class="no">03 / 收尾</p><h3>收尾</h3><p>三道手检后上木蜡油；批次编号刻在底面。两年内可回厂重磨一次。</p></div>
  </div>
</div></section>

<section class="quote"><div class="wrap">
  <blockquote>「去年十月定的那张餐桌，用了半年，包浆比 showroom 里哪张都好看。」</blockquote>
  <cite>林女士 — 2026 年回访</cite>
</div></section>

<section class="cta" id="contact"><div class="wrap grid">
  <h2>工坊档期，<br>现在开约。</h2>
  <p>留下用途与尺寸，48 小时内回电；不合适也会给出更省的做法。</p>
  <div class="act"><a class="btn" href="mailto:studio@nightpine.example">预约工坊</a></div>
</div></section>
</main>

<footer><div class="wrap foot">
  <div class="a">$brand · $brand_en<br>$address</div>
  <div class="b">周三至周日 11:00–19:00<br>$phone</div>
  <div class="c">© 2026 $brand<br>字体：思源宋体 / 思源黑体<br><span class="folio">01 / 03</span></div>
</div></footer>
</body>
</html>
""")


def build(hexes, out=None, brand="夜松工作室", brand_en="NIGHTPINE", mode="light"):
    c = night_ink(hexes) if mode == "dark" else paper_ink(hexes)
    works = [
        ("01", "胡桃砧板", "整木取形，边缘留 2mm 手倒角；日常可用，可进洗碗机上层。", "¥128 起 · 14 天"),
        ("02", "整木托盘", "一块板挖成，不拼缝；底面刻批次与木料产地。", "¥260 起 · 21 天"),
        ("03", "老榆餐桌", "老榆门板改做，保留原有风化边；榫卯可拆装。", "¥3,600 起 · 42 天"),
        ("04", "茶盘六件", "竹木合料，当日发货；每件单独手检。", "¥388 起 · 7 天"),
        ("05", "刻字礼盒", "抽拉式，内衬羊毛毡；刻字按笔画手工排。", "¥520 起 · 21 天"),
        ("06", "大板茶台", "原木自然边，独板；含上门安装与一年养护。", "¥4,800 起 · 56 天"),
    ]
    works_html = "\n".join(
        '<div class="work"><span class="no">%s</span><a href="#contact"><h3>%s</h3></a>'
        '<p>%s</p><span class="price">%s</span></div>' % w for w in works)
    css = CSS.substitute(
        paper=c["paper"], paper2=c["paper2"], ink=c["ink"], ink2=c["ink2"],
        ink3=c["ink3"], accent=c["accent"], dark=c["dark"], on_dark=c["on_dark"],
        serif='"Songti SC","Noto Serif CJK SC","Noto Serif SC","Source Han Serif SC","STSong","SimSun","LXGW WenKai","AR PL UKai CN",Georgia,serif',
        sans='"PingFang SC","Noto Sans CJK SC","Noto Sans SC","Microsoft YaHei","Source Han Sans SC","Segoe UI",sans-serif',
        mono='"SF Mono","JetBrains Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace') + print_css(paper_ink(hexes) if mode == "dark" else c) + mobile_css()
    meta = ",".join((c["paper"], c["paper2"], c["ink"], c["ink2"], c["ink3"],
                     c["accent"], c["dark"], c["on_dark"]))
    html = HTML.substitute(
        css=css, meta=meta, brand=brand, brand_en=brand_en,
        tagline="深松木作 · 三代手作", kicker="NIGHTPINE — 器物与生活 / VOL.04 2026",
        headline="一块好木板，<br>要经得起十年。",
        deck="老料取形，三道手检，木蜡油收面。批次与木料来源写进随附卡，可查证。",
        big_num="10<span style='font-size:.35em'>年</span>",
        spec_wood="北美黑胡桃", spec_moisture="8–10%", spec_craft="榫卯 · 手工打磨",
        spec_lead="14–42 天", works=works_html,
        address="杭州 · 东信和创园 12 幢一层", phone="studio@nightpine.example")
    html = apply_mode(html, mode, "editorial")
    if out:
        d = os.path.dirname(os.path.abspath(out))
        if d:
            os.makedirs(d, exist_ok=True)
        open(out, "w", encoding="utf-8", newline="\n").write(html)
    return html


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--palette", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--brand", default="夜松工作室")
    a = ap.parse_args()
    hx = [h.strip().upper().lstrip("#") for h in a.palette.split(",") if h.strip()]
    html = build(hx, a.out, a.brand)
    print("art_direction: %d chars%s" % (len(html), (" -> " + a.out) if a.out else ""))
