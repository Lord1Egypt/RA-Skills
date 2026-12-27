#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""art_directions_more.py — 0.52 Paper & Ink 第二/三方向:GALLERY / PRODUCT。

共用 Paper & Ink 角色(art_direction.paper_ink):纸/墨/强调≤5%、serif/sans/mono、
hairline、无阴影、圆角≤2、一处深色幕。方向和内容各自不同:
- GALLERY:事务所专著——巨型宣言、项目索引 7:5/5:7 交替、年份梯、能力三栏。
- PRODUCT:产品账本——5:7 hero、指标 ledger、feature 行、规格表、价格行。

0.55 排印工艺:micro-typography 与 editorial 对齐——正文 oldstyle 数字 + text-wrap:pretty,
数据/价格列 tabular lining,巨标 balance,font-optical-sizing:auto,
hanging-punctuation 与 text-spacing-trim 走 @supports(见 references/typography-craft.md)。
"""
import os
import sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from art_direction import paper_ink, night_ink, apply_mode, print_css, mobile_css  # noqa: E402

COMMON = Template(r"""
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
.kicker{font:500 12px/1 $mono;letter-spacing:.18em;text-transform:uppercase;color:#$accent}
.section{border-top:1px solid var(--line);padding:clamp(56px,8vw,96px) 0}
.shead{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,24px);margin-bottom:36px}
.shead h2{grid-column:1/span 4;font:600 clamp(28px,3.4vw,40px)/1.2 $serif;color:#$ink;letter-spacing:.01em}
.shead p{grid-column:6/span 5;font-size:14px;line-height:1.7;color:#$ink2;max-inline-size:34em}
.inverse{background:#$dark;color:#$on_dark;padding:clamp(72px,10vw,128px) 0}
.inverse .k{font:500 12px/1 $mono;letter-spacing:.18em;color:color-mix(in oklab,#$on_dark 55%,transparent);text-transform:uppercase}
.inverse .stmt{font:600 clamp(32px,4.4vw,52px)/1.3 $serif;color:#$on_dark;max-inline-size:20em;margin-top:18px;text-wrap:balance}
footer{border-top:1px solid var(--line);padding:30px 0;font-size:12px;line-height:1.7;color:#$ink3}
.foot{display:grid;grid-template-columns:repeat(12,1fr);gap:16px}
.foot .a{grid-column:1/span 5}.foot .b{grid-column:7/span 3}.foot .c{grid-column:10/span 3;text-align:right}
@media (max-width:900px){
  .shead h2,.shead p{grid-column:1/-1}
  .foot .a,.foot .b,.foot .c{grid-column:1/-1;text-align:left}
}
@supports (hanging-punctuation:first){h1,h2{hanging-punctuation:first last}}
@supports (text-spacing-trim:space-all){body{text-spacing-trim:space-all}}
.folio{font:400 12px/1 $mono;letter-spacing:.12em;color:#$ink3;font-variant-numeric:oldstyle-nums}
.caption{font-size:12px;line-height:1.6;color:#$ink2;max-inline-size:26em}

@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}}
""")

GALLERY = Template(r"""
.hero{padding:clamp(56px,9vw,112px) 0 clamp(40px,6vw,64px)}
.manifesto{font:600 clamp(48px,8.4vw,112px)/1.03 $serif;color:#$ink;letter-spacing:.01em;max-inline-size:11em;margin-top:22px;text-wrap:balance}
.hero-meta{display:flex;gap:28px;flex-wrap:wrap;margin-top:36px;font:400 12px/1 $mono;letter-spacing:.1em;color:#$ink3}
.projects{border-bottom:1px solid var(--line)}
.project{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,1.6vw,24px);
  padding:30px 0;border-top:1px solid var(--line);align-items:end}
.project>*{grid-row:1}
.project .idx{font:400 12px/1.4 $mono;color:#$ink3}
.project .title{font:600 clamp(26px,3vw,38px)/1.2 $serif;color:#$ink;letter-spacing:.01em}
.project .meta{font:400 12px/1.5 $mono;color:#$ink3;letter-spacing:.04em}
.project .meta b{display:block;font:500 13px/1.5 $sans;color:#$ink2;letter-spacing:0;margin-top:6px}
.project .year{display:block;font:500 16px/1 $serif;color:#$ink;margin-bottom:8px;font-variant-numeric:tabular-nums lining-nums}
.project.a .idx{grid-column:1/span 1}.project.a .title{grid-column:2/span 6}.project.a .meta{grid-column:9/span 4}
.project.b .title{grid-column:1/span 6}.project.b .idx{grid-column:7/span 1;text-align:center}.project.b .meta{grid-column:8/span 5}
.facts{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--line-dark);margin-top:52px}
.fact{padding:22px 24px 0;border-right:1px solid var(--line-dark-soft)}
.fact:last-child{border-right:0}
.fact b{display:block;font:600 clamp(30px,3.6vw,44px)/1.1 $serif;color:#$on_dark;font-variant-numeric:tabular-nums lining-nums}
.fact span{display:block;margin-top:8px;font:400 12px/1.5 $mono;letter-spacing:.08em;color:color-mix(in oklab,#$on_dark 60%,transparent)}
.caps{padding:clamp(56px,8vw,96px) 0}
.cap-grid{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--line)}
.cap{padding:24px 24px 0;border-right:1px solid var(--line-soft)}
.cap:last-child{border-right:0}
.cap h3{font:600 24px/1.3 $serif;color:#$ink;margin-bottom:10px}
.cap p{font-size:13.5px;line-height:1.7;color:#$ink2;max-inline-size:26em}
.talk{padding:clamp(64px,9vw,112px) 0;border-top:1px solid var(--line)}
.talk h2{font:600 clamp(34px,5vw,64px)/1.15 $serif;color:#$ink;max-inline-size:12em;text-wrap:balance}
.talk p{margin-top:16px;font-size:14px;color:#$ink2;max-inline-size:32em}
.talk a{display:inline-block;margin-top:26px;font:500 13px/1 $mono;letter-spacing:.08em;color:#$ink;border-bottom:1px solid #$accent;padding-bottom:5px;text-decoration:none}
@media (max-width:900px){
  .project>*{grid-row:auto}
  .project.a .idx,.project.a .title,.project.a .meta,
  .project.b .idx,.project.b .title,.project.b .meta{grid-column:1/-1}
  .project.b .idx{text-align:left}
  .facts,.cap-grid{grid-template-columns:1fr}
  .fact,.cap{border-right:0;border-bottom:1px solid var(--line-dark-soft);padding:20px 0}
  .cap{border-bottom-color:var(--line-soft)}
}
""")

GALLERY_HTML = Template(r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="$meta">
<title>$brand — 设计事务所</title>
<style>$css</style></head>
<body data-direction="gallery">
<a class="skip" href="#main">跳到主内容</a>
<header><div class="wrap hbar">
  <a class="brand" href="#main">$brand<small>$brand_en — 品牌 · 编辑 · 数字</small></a>
  <nav class="nav" aria-label="主导航"><a href="#work">项目</a><a href="#caps">能力</a><a href="#talk">联系</a></nav>
</div></header>
<main id="main">
<section class="hero"><div class="wrap">
  <p class="kicker">$brand_en — EST. 2016 / HANGZHOU</p>
  <h1 class="manifesto">设计是材料的<br>第二层。</h1>
  <div class="hero-meta"><span>品牌识别</span><span>编辑设计</span><span>数字产品</span><span>12 人 / 8 年</span></div>
</div></section>

<section class="section" id="work"><div class="wrap">
  <div class="shead"><h2>项目索引</h2><p>2016—2026，按年份倒序。每个项目写清交付物与时间，不写形容词。</p></div>
  <div class="projects">$projects</div>
</div></section>

<section class="inverse"><div class="wrap">
  <p class="k">Selected / 2025 — 空白书店</p>
  <p class="stmt">「导视不是加一块牌子，而是让书自己说话。」</p>
  <div class="facts">
    <div class="fact"><b>1,200㎡</b><span>空间导视</span></div>
    <div class="fact"><b>3 个月</b><span>调研到落地</span></div>
    <div class="fact"><b>0 块</b><span>多余背板</span></div>
  </div>
</div></section>

<section class="caps" id="caps"><div class="wrap">
  <h2 style="font:600 clamp(28px,3.4vw,40px)/1.2 $serif;color:#$ink;margin-bottom:28px">能力</h2>
  <div class="cap-grid">
    <div class="cap"><h3>品牌识别</h3><p>命名、字标、色彩与版式系统；交付可落地的规范，不是概念板。</p></div>
    <div class="cap"><h3>编辑设计</h3><p>年报、刊物、展览图录；从网格、字阶到纸张与装订。</p></div>
    <div class="cap"><h3>数字产品</h3><p>网站与产品界面；设计令牌、组件库与验收闸一起交付。</p></div>
  </div>
</div></section>

<section class="talk" id="talk"><div class="wrap">
  <h2>有项目要谈？<br>写清用途与时间。</h2>
  <p>我们在杭州，接受长期合作与单项目委托；2027 春季档期开放中。</p>
  <a href="mailto:studio@mosstype.example">studio@mosstype.example</a>
</div></section>
</main>
<footer><div class="wrap foot">
  <div class="a">$brand · $brand_en<br>杭州 · 东信和创园 12 幢</div>
  <div class="b">周一至周五 10:00–18:00<br>+86 571 0000 0000</div>
  <div class="c">© 2026 $brand<br>字体：思源宋体 / 思源黑体<br><span class="folio">01 / 03</span></div>
</div></footer>
</body></html>""")

PRODUCT = Template(r"""
.hero{padding:clamp(56px,9vw,112px) 0 clamp(40px,6vw,64px)}
.hero-grid{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(20px,3vw,40px);align-items:end}
.hero-copy{grid-column:1/span 7}
.hero-ledger{grid-column:9/span 4}
h1{font:600 clamp(40px,5.4vw,68px)/1.08 $serif;color:#$ink;letter-spacing:.01em;margin:20px 0 22px;max-inline-size:10em;text-wrap:balance}
.deck{font-size:17px;line-height:1.75;color:#$ink2;max-inline-size:30em;text-wrap:pretty}
.links{display:flex;gap:24px;margin-top:28px;font:500 13px/1 $mono;letter-spacing:.06em}
.links a{text-decoration:none;border-bottom:1px solid #$accent;padding-bottom:5px;color:#$ink}
.ledger{border:1px solid var(--line-strong);background:#$paper2;padding:24px;border-radius:2px}
.ledger .lab{font:500 12px/1 $mono;letter-spacing:.14em;color:#$ink3;text-transform:uppercase}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:18px 0 22px}
.metric b{display:block;font:600 34px/1 $serif;color:#$ink;font-variant-numeric:tabular-nums lining-nums}
.metric span{display:block;margin-top:6px;font:400 12px/1.4 $mono;color:#$ink3}
.gates{display:grid;grid-template-columns:auto 1fr;gap:8px 16px;font-size:12px;color:#$ink2}
.gates b{font:500 12px/1.5 $mono;color:#$ink3}
.features{border-top:1px solid var(--line)}
.feature{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,1.6vw,24px);
  padding:22px 0;border-bottom:1px solid var(--line-soft);align-items:baseline}
.feature .no{grid-column:1/span 1;font:400 12px/1.4 $mono;color:#$ink3}
.feature h3{grid-column:2/span 4;font:600 20px/1.3 $serif;color:#$ink}
.feature p{grid-column:6/span 5;font-size:13.5px;line-height:1.7;color:#$ink2}
.feature .state{grid-column:11/span 2;text-align:right;font:400 12px/1.4 $mono;color:#$ink3}
.spec{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2vw,24px);padding:0}
.spec h2{grid-column:1/span 3;font:600 28px/1.2 $serif;color:#$ink}
.spec table{grid-column:5/span 8;width:100%;border-collapse:collapse}
.spec th{font:500 12px/1 $mono;letter-spacing:.1em;color:#$ink3;text-align:left;padding:10px 0;border-bottom:1px solid color-mix(in oklab,#$ink 22%,transparent)}
.spec td{font-size:14px;line-height:1.6;color:#$ink2;padding:12px 0;border-bottom:1px solid var(--line-faint);font-variant-numeric:tabular-nums lining-nums}
.principles{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--line-dark);margin-top:48px}
.principle{padding:22px 24px 0;border-right:1px solid var(--line-dark-soft)}
.principle:last-child{border-right:0}
.principle h3{font:600 22px/1.3 $serif;color:#$on_dark;margin-bottom:10px}
.principle p{font-size:13px;line-height:1.7;color:color-mix(in oklab,#$on_dark 70%,transparent)}
.pricing{border-top:1px solid var(--line)}
.price{display:grid;grid-template-columns:repeat(12,1fr);gap:16px;padding:20px 0;border-bottom:1px solid var(--line-soft);align-items:baseline}
.price h3{grid-column:1/span 3;font:600 20px/1.3 $serif;color:#$ink}
.price p{grid-column:4/span 5;font-size:13px;color:#$ink2}
.price b{grid-column:9/span 2;text-align:right;font:600 20px/1.3 $serif;color:#$ink;font-variant-numeric:tabular-nums lining-nums}
.price a{grid-column:11/span 2;text-align:right;font:500 12px/1 $mono;letter-spacing:.06em;color:#$accent;text-decoration:none;border-bottom:1px solid #$accent;padding-bottom:4px;justify-self:end}
@media (max-width:900px){
  .hero-copy,.hero-ledger,.spec h2,.spec table{grid-column:1/-1}
  .feature .no{grid-column:1/span 1}.feature h3{grid-column:2/span 11}.feature p{grid-column:2/span 9}.feature .state{grid-column:2/span 11;text-align:left;margin-top:4px}
  .principles{grid-template-columns:1fr}
  .principle{border-right:0;border-bottom:1px solid var(--line-dark-soft);padding:20px 0}
  .price h3,.price p,.price b,.price a{grid-column:1/-1;text-align:left;justify-self:start}
}
""")

PRODUCT_HTML = Template(r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="$meta">
<title>Aesthete — 把配色做成可验收的工艺</title>
<style>$css</style></head>
<body data-direction="product">
<a class="skip" href="#main">跳到主内容</a>
<header><div class="wrap hbar">
  <a class="brand" href="#main">Aesthete<small>美学引擎 — v0.52 / 纯 stdlib</small></a>
  <nav class="nav" aria-label="主导航"><a href="#features">能力</a><a href="#spec">规格</a><a href="#pricing">价格</a></nav>
</div></header>
<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div class="hero-copy">
    <p class="kicker">Frontend aesthetics, proof-tested</p>
    <h1>把配色做成<br>可验收的工艺。</h1>
    <p class="deck">119 板实证库、四道机械闸、Paper &amp; Ink 方向；默认设置就是最佳状态，不靠反复调参。</p>
    <div class="links"><a href="#features">看能力</a><a href="#pricing">装为 skill</a></div>
  </div>
  <aside class="hero-ledger">
    <p class="lab">Engine ledger / 2026</p>
    <div class="metrics">
      <div class="metric"><b>119</b><span>实证色板</span></div>
      <div class="metric"><b>41</b><span>命令</span></div>
      <div class="metric"><b>0</b><span>联网依赖</span></div>
    </div>
    <div class="gates"><b>对比度</b><span>WCAG 2.2 / APCA 副标</span><b>色盲</b><span>三型模拟</span><b>版式</b><span>字号/行长/动效</span></div>
  </aside>
</div></section>

<section class="section" id="features"><div class="wrap">
  <div class="shead"><h2>四个机制</h2><p>不是提示词模板，是可复算的闸门与可交付的令牌。</p></div>
  <div class="features">
    <div class="feature"><span class="no">01</span><h3>机械闸</h3><p>对比度、色盲、slop、字号、渐变、动效一次跑完；退出码就是裁决。</p><span class="state">PASS/FAIL</span></div>
    <div class="feature"><span class="no">02</span><h3>令牌</h3><p>CSS + JSON + DTCG 2025.10；纸/墨/强调按面积派生，组件层禁裸值。</p><span class="state">DTCG</span></div>
    <div class="feature"><span class="no">03</span><h3>方向</h3><p>Editorial / Gallery / Product 三套默认版式；defaults are the product。</p><span class="state">3 modes</span></div>
    <div class="feature"><span class="no">04</span><h3>审计</h3><p>Aesthetic OS 一条命令给 0–100 分、维度拆解与修复计划；可接 MCP。</p><span class="state">JSON</span></div>
  </div>
</div></section>

<section class="section" id="spec"><div class="wrap spec">
  <h2>规格</h2>
  <table>
    <thead><tr><th>项目</th><th>值</th></tr></thead>
    <tbody>
      <tr><td>运行环境</td><td>Python 3.10+ / 纯标准库</td></tr>
      <tr><td>输出</td><td>HTML · CSS · JSON · DTCG 2025.10</td></tr>
      <tr><td>联网</td><td>不需要；全部本地</td></tr>
      <tr><td>审计</td><td>lint_page + aesthetic_os + MCP</td></tr>
    </tbody>
  </table>
</div></section>

<section class="inverse"><div class="wrap">
  <p class="k">Principle / 01</p>
  <p class="stmt">「默认不是起点，是产品。<br>调内容，不调色板。」</p>
  <div class="principles">
    <div class="principle"><h3>少色</h3><p>纸 90%、墨、强调 ≤5%。大色块只许深或降饱和。</p></div>
    <div class="principle"><h3>少盒子</h3><p>hairline 分组，不用圆角阴影卡片；层级靠字号与留白。</p></div>
    <div class="principle"><h3>可验收</h3><p>每个决定都能被复算；没有证据就不下结论。</p></div>
  </div>
</div></section>

<section class="section" id="pricing"><div class="wrap">
  <div class="shead"><h2>价格</h2><p>按团队规模；源码可审计，无遥测。</p></div>
  <div class="pricing">
    <div class="price"><h3>个人</h3><p>全部命令与三套方向；本地运行。</p><b>¥0</b><a href="mailto:hi@aesthete.example">开始</a></div>
    <div class="price"><h3>团队</h3><p>团队规范、共享令牌与评审流程。</p><b>¥49/月</b><a href="mailto:hi@aesthete.example">联系</a></div>
    <div class="price"><h3>企业</h3><p>私有部署、定制闸门与培训。</p><b>联系</b><a href="mailto:hi@aesthete.example">洽谈</a></div>
  </div>
</div></section>
</main>
<footer><div class="wrap foot">
  <div class="a">Aesthete · 美学引擎<br>杭州 · 东信和创园</div>
  <div class="b">文档 / 变更 / 状态<br>hi@aesthete.example</div>
  <div class="c">© 2026 Aesthete<br>字体：思源宋体 / 思源黑体<br><span class="folio">01 / 03</span></div>
</div></footer>
</body></html>""")


FONTS = {
    "serif": '"Songti SC","Noto Serif CJK SC","Noto Serif SC","Source Han Serif SC","STSong","SimSun","LXGW WenKai","AR PL UKai CN",Georgia,serif',
    "sans": '"PingFang SC","Noto Sans CJK SC","Noto Sans SC","Microsoft YaHei","Source Han Sans SC","Segoe UI",sans-serif',
    "mono": '"SF Mono","JetBrains Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace',
}


def _css(c, tpl):
    d = dict(c)
    d.update(FONTS)
    return COMMON.substitute(**d) + tpl.substitute(**d)


def _meta(c):
    return ",".join((c["paper"], c["paper2"], c["ink"], c["ink2"], c["ink3"],
                     c["accent"], c["dark"], c["on_dark"]))


def _write(out, html):
    if out:
        d = os.path.dirname(os.path.abspath(out))
        if d:
            os.makedirs(d, exist_ok=True)
        open(out, "w", encoding="utf-8", newline="\n").write(html)
    return html


def build_gallery(hexes, out=None, brand="青苔设计事务所", brand_en="MOSSTYPE", mode="light"):
    c = night_ink(hexes) if mode == "dark" else paper_ink(hexes)
    projects = [
        ("01", "山止川行", "品牌识别 / 包装 / 网站", "为一家木作工坊重写命名、字标与包装；三个月交付。", "2026", "a"),
        ("02", "空白书店", "空间导视 / 编辑物", "1,200㎡ 书店的导视系统与季度选书刊；零多余背板。", "2025", "b"),
        ("03", "慢岛茶事", "包装 / 电商", "三种茶做成一套可叠放的纸盒；单盒成本降 18%。", "2024", "a"),
        ("04", "西岸美术馆", "年度报告 / 展览视觉", "240 页年度报告，两种纸；印量 3,000 册。", "2023", "b"),
        ("05", "纸间", "杂志改版", "双月刊的网格、字阶与封面系统；连续出版 12 期。", "2022", "a"),
        ("06", "木言", "家具目录", "用一张跨页讲清一把椅子的 12 道工序。", "2021", "b"),
    ]
    rows = "\n".join(
        '<div class="project %s"><span class="idx">%s</span><h3 class="title">%s</h3>'
        '<div class="meta"><span class="year">%s</span>%s<b>%s</b></div></div>'
        % (cls, no, title, year, kind, desc) for no, title, kind, desc, year, cls in projects)
    css = _css(c, GALLERY) + print_css(paper_ink(hexes) if mode == "dark" else c) + mobile_css()
    d = dict(c)
    d.update(FONTS)
    d.update(css=css, meta=_meta(c), brand=brand, brand_en=brand_en, projects=rows)
    return _write(out, apply_mode(GALLERY_HTML.substitute(**d), mode, "gallery"))


def build_product(hexes, out=None, mode="light"):
    c = night_ink(hexes) if mode == "dark" else paper_ink(hexes)
    css = _css(c, PRODUCT) + print_css(paper_ink(hexes) if mode == "dark" else c) + mobile_css()
    d = dict(c)
    d.update(FONTS)
    d.update(css=css, meta=_meta(c))
    return _write(out, apply_mode(PRODUCT_HTML.substitute(**d), mode, "product"))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--direction", choices=["gallery", "product"], required=True)
    ap.add_argument("--palette", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--mode", choices=["light", "dark"], default="light")
    a = ap.parse_args()
    hx = [h.strip().upper().lstrip("#") for h in a.palette.split(",") if h.strip()]
    if a.direction == "gallery":
        build_gallery(hx, a.out, mode=a.mode)
    else:
        build_product(hx, a.out, mode=a.mode)
    print("art_directions_more:", a.direction, "->", a.out or "(stdout)")
