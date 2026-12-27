#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""evidence_desk.py — 0.63 复杂页面实验:循证前沿 / Evidence Desk。

高密度、多元素:侧栏导航、顶栏、KPI、折线/条形、研究表、状态徽标、图标、
数据艺术主图、时间线、相关阅读缩略图、术语、标签页、搜索过滤。
颜色:深绿侧栏 + 纸面 + 陶红品牌色 + 数据分类色(仅图表/徽标)。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dataviz as dv  # noqa: E402

PAPER = "#F4F0E8"
PAPER2 = "#EBE5D9"
INK = "#17201D"
MUTED = "#4F5B55"
LINE = "#CFC7B8"
SIDE = "#12231F"
SIDE2 = "#1B302A"
CREAM = "#EFE8DA"
ACCENT = "#A84632"
ACCENT_LIGHT = "#E28B72"
BLUE = "#2E5A88"
AMBER = "#8F5F1E"
GREEN = "#356B51"

ICONS = {
    "grid": '<path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z"/>',
    "flask": '<path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3M7 15h10"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20M4 19.5V5a2 2 0 0 1 2-2h14v18H6.5A2.5 2.5 0 0 0 4 19.5z"/>',
    "alert": '<path d="M12 3l10 18H2L12 3zM12 9v5M12 17v.01"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
    "filter": '<path d="M3 5h18M6 12h12M10 19h4"/>',
    "bell": '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 8-3 8h18s-3-1-3-8M13.7 21a2 2 0 0 1-3.4 0"/>',
    "down": '<path d="M12 3v14M6 11l6 6 6-6M4 21h16"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "check": '<path d="M20 6L9 17l-5-5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "ext": '<path d="M14 3h7v7M10 14L21 3M21 14v7H3V3h7"/>',
    "bookmark": '<path d="M6 3h12v18l-6-4-6 4V3z"/>',
}


def ico(name, cls=""):
    return (f'<svg class="ico {cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" '
            f'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICONS[name]}</svg>')


def thumb(kind):
    """相关阅读缩略图:几何小画,不是占位灰块。"""
    if kind == 0:
        return ('<svg viewBox="0 0 120 80" aria-hidden="true"><rect width="120" height="80" fill="#D9D2C3"/>'
                '<circle cx="82" cy="26" r="18" fill="#C4553D"/><path d="M0 62 L38 34 L62 54 L88 40 L120 60 L120 80 L0 80Z" fill="#2E5A88"/></svg>')
    if kind == 1:
        return ('<svg viewBox="0 0 120 80" aria-hidden="true"><rect width="120" height="80" fill="#E4DCCD"/>'
                '<path d="M12 20h96M12 34h72M12 48h84M12 62h54" stroke="#17201D" stroke-width="5"/>'
                '<rect x="76" y="56" width="32" height="16" fill="#B07A2A"/></svg>')
    return ('<svg viewBox="0 0 120 80" aria-hidden="true"><rect width="120" height="80" fill="#DCE3DA"/>'
            '<path d="M0 60 C20 20 40 70 60 30 C80 0 100 50 120 18 L120 80 L0 80Z" fill="#3F7A5E"/>'
            '<circle cx="26" cy="24" r="9" fill="#C4553D"/></svg>')


def build(out=None):
    line = dv.line_chart([42, 58, 71, 86, 104, 128], ["2021", "2022", "2023", "2024", "2025", "2026"],
                         width=760, height=250, ink=INK, muted=MUTED, accent=ACCENT,
                         title="证据条目增长", desc="2021 42；2022 58；2023 71；2024 86；2025 104；2026 128。",
                         idp="desk-line")
    sparks = []
    for i, vals in enumerate(([42, 58, 71, 86, 104, 128], [8, 12, 15, 19, 22, 25],
                              [12, 14, 13, 16, 17, 18], [78, 82, 86, 88, 90, 92])):
        sparks.append(dv.sparkline(vals, width=120, height=34, ink=INK, accent=ACCENT,
                                   title=("研究条目" if i == 0 else "受试者" if i == 1 else "有效率" if i == 2 else "置信度"),
                                   idp=f"desk-sp{i}"))

    rows = [
        ("IL-6 阻断在重症川崎病", "III", "412", "冠脉 Z-score", "−0.42", "同行评议", "high", "2026-11"),
        ("JAK 抑制与疫苗应答", "II", "186", "抗体滴度", "+1.8×", "同行评议", "high", "2026-10"),
        ("CAR-T 治疗难治性 SLE", "I/II", "64", "SLEDAI-2K", "−7.4", "预印本", "mid", "2026-10"),
        ("补体 C5 抑制在 aHUS", "III", "298", "完全缓解", "+21%", "同行评议", "high", "2026-09"),
        ("低剂量 IL-2 诱导 Treg", "II", "120", "Treg/Teff", "+0.31", "预印本", "mid", "2026-09"),
        ("微生物组移植与 GVHD", "II", "88", "无进展生存", "+12%", "进行中", "low", "2026-08"),
        ("双抗治疗难治性 RA", "III", "640", "ACR50", "+18%", "同行评议", "high", "2026-08"),
    ]
    trs = "\n".join(
        f'<tr><td><b>{t}</b><span class="sub">NCT-2026-{i+101:03d}</span></td><td>{ph}</td>'
        f'<td class="num">{n}</td><td>{ep}</td><td class="num">{d}</td>'
        f'<td><span class="pill {cls}">{st}</span></td><td class="num">{dt}</td></tr>'
        for i, (t, ph, n, ep, d, st, cls, dt) in enumerate(rows)
    )
    trs_preview = "\n".join(trs.splitlines()[:4])

    html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="{PAPER},{PAPER2},{INK},{MUTED},{ACCENT},{ACCENT_LIGHT},{SIDE},{SIDE2},{CREAM},{BLUE},{AMBER},{GREEN},{LINE},345047,9FB3A8,B9CCC0,8FA79A,D9D2C3,E4DCCD,DCE3DA">
<title>循证前沿 — Evidence Desk 2026</title>
<style>
*{{box-sizing:border-box;margin:0}}
html{{color-scheme:light;scroll-padding-top:60px}}
body{{background:{PAPER};color:{INK};font:400 14px/1.65 "PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif;
  font-synthesis:none;text-autospace:normal;font-kerning:normal;-webkit-font-smoothing:antialiased}}
a{{color:inherit;text-underline-offset:.16em;text-decoration-thickness:1px}}
b,strong{{font-weight:600}}
button,input{{font:inherit}}
.skip{{position:absolute;left:-999px;top:8px;background:{PAPER};color:{INK};padding:8px 12px;z-index:30}}
.skip:focus{{left:12px}}
:focus-visible{{outline:2px solid {ACCENT};outline-offset:2px}}
.ico{{width:18px;height:18px;display:inline-block;vertical-align:-3px;flex:none}}
.shell{{display:grid;grid-template-columns:216px minmax(0,1fr);min-height:100vh}}
.side{{background:{SIDE};color:{CREAM};padding:20px 14px;display:flex;flex-direction:column;gap:18px;position:sticky;top:0;height:100vh;height:100svh}}
.brand{{display:flex;align-items:center;gap:9px;font:600 16px/1.2 "Songti SC","STSong",serif;letter-spacing:.04em}}
.mark{{width:24px;height:24px;border:1px solid {ACCENT};border-radius:50%;display:grid;place-items:center;font:600 12px/1 "SF Mono",monospace;color:{ACCENT_LIGHT}}}
.brand small{{display:block;font:400 12px/1.4 "SF Mono",monospace;letter-spacing:.12em;color:#9FB3A8}}
.issue{{border:1px solid #345047;padding:12px;font:400 12px/1.6 "SF Mono",monospace;letter-spacing:.06em;color:#B9CCC0}}
.issue b{{color:{CREAM};font-weight:500}}
.nav{{display:flex;flex-direction:column;gap:2px}}
.nav a{{display:flex;align-items:center;gap:9px;padding:9px 8px;text-decoration:none;color:#B9CCC0;font-size:13px;border-left:2px solid transparent}}
.nav a:hover,.nav a.on{{background:{SIDE2};color:{CREAM};border-left-color:{ACCENT_LIGHT}}}
.nav .ct{{margin-left:auto;font:400 12px/1 "SF Mono",monospace;color:#8FA79A}}
.side-foot{{margin-top:auto;font:400 12px/1.6 "SF Mono",monospace;color:#8FA79A}}
.main{{min-width:0;display:grid;grid-template-columns:minmax(0,1fr) 304px;grid-template-rows:auto 1fr;gap:0 22px;padding:0 22px 24px}}
.top{{grid-column:1/-1;display:flex;align-items:center;gap:12px;padding:14px 0;border-bottom:1px solid {LINE}}}
.search{{display:flex;align-items:center;gap:8px;border:1px solid {LINE};background:{PAPER2};padding:7px 12px;flex:1;max-width:420px}}
.search input{{border:0;background:transparent;outline:none;width:100%;font-size:13px;color:{INK}}}
.btn{{display:inline-flex;align-items:center;gap:6px;border:1px solid {LINE};background:transparent;padding:7px 12px;font-size:12px;cursor:pointer;min-height:36px;color:{INK}}}
.btn:hover{{border-color:{INK}}}
.btn.acc{{background:{ACCENT};border-color:{ACCENT};color:{PAPER}}}
.who{{margin-left:auto;display:flex;align-items:center;gap:8px;font-size:12px;color:{MUTED}}}
.avatar{{width:28px;height:28px;border-radius:50%;background:{SIDE2};color:{CREAM};display:grid;place-items:center;font:500 12px/1 "SF Mono",monospace}}
.content{{min-width:0;padding-top:20px}}
.rail{{border-left:1px solid {LINE};padding:20px 0 0 18px;min-width:0}}
.kicker{{font:500 12px/1 "SF Mono",monospace;letter-spacing:.16em;text-transform:uppercase;color:{ACCENT}}}
h1{{font:600 clamp(30px,3.4vw,48px)/1.12 "Songti SC","STSong",serif;letter-spacing:.01em;margin:12px 0 12px;text-wrap:balance}}
.deck{{font-size:14px;line-height:1.8;color:{MUTED};max-inline-size:34em}}
.byline{{display:flex;gap:14px;flex-wrap:wrap;margin-top:14px;font:400 12px/1.5 "SF Mono",monospace;color:{MUTED}}}
.badge{{display:inline-flex;align-items:center;gap:5px;border:1px solid {GREEN};color:{GREEN};padding:3px 7px;font:500 12px/1 "SF Mono",monospace;letter-spacing:.06em}}
.hero{{margin:18px 0 0;border:1px solid {LINE};background:{PAPER2}}}
.hero svg{{display:block;width:100%;height:auto}}
.hero figcaption{{padding:8px 12px;font:400 12px/1.6 "SF Mono",monospace;color:{MUTED};border-top:1px solid {LINE}}}
.kpis{{display:grid;grid-template-columns:1.25fr 1fr 1fr 1fr;gap:12px;margin:18px 0 0}}
.kpi{{border:1px solid {LINE};padding:12px;background:{PAPER};min-width:0}}
.kpi .l{{font:400 12px/1.4 "SF Mono",monospace;letter-spacing:.08em;color:{MUTED};text-transform:uppercase}}
.kpi .v{{font:600 30px/1.05 "Songti SC","STSong",serif;color:{INK};margin:7px 0 2px;font-variant-numeric:tabular-nums}}
.kpi .d{{font:400 12px/1.4 "SF Mono",monospace;color:{GREEN}}}
.kpi .d.neg{{color:{ACCENT}}}
.kpi svg{{width:100%;height:auto;display:block;margin-top:6px}}
.tabs{{display:flex;gap:0;border-bottom:1px solid {INK};margin:22px 0 0}}
.tab{{border:0;background:transparent;padding:9px 14px;font:500 12px/1 "SF Mono",monospace;letter-spacing:.06em;color:{MUTED};cursor:pointer;border-bottom:2px solid transparent}}
.tab[aria-selected="true"]{{color:{INK};border-bottom-color:{ACCENT}}}
.panel{{padding-top:14px}}
.panel[hidden]{{display:none}}
.panel-head{{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:8px}}
.panel-head h2{{font:600 22px/1.3 "Songti SC","STSong",serif}}
.panel-head span{{font:400 12px/1 "SF Mono",monospace;color:{MUTED}}}
.chart{{border:1px solid {LINE};background:{PAPER};padding:12px}}
.chart svg{{display:block;width:100%;height:auto}}
.chart figcaption{{font:400 12px/1.6 "SF Mono",monospace;color:{MUTED};margin-top:6px}}
.split{{display:grid;grid-template-columns:1.35fr .65fr;gap:14px;margin-top:14px}}
.bars{{border:1px solid {LINE};padding:12px;background:{PAPER}}}
.bars h3{{font:600 15px/1.4 "Songti SC","STSong",serif;margin-bottom:12px}}
.bar{{display:grid;grid-template-columns:4.5em 1fr 2.6em;gap:8px;align-items:center;font:400 12px/1 "SF Mono",monospace;color:{MUTED};margin:7px 0}}
.track{{height:8px;background:{PAPER2};border:1px solid {LINE}}}
.fill{{display:block;height:100%;background:{BLUE}}}
.fill.a{{background:{ACCENT}}}.fill.g{{background:{GREEN}}}.fill.m{{background:{AMBER}}}
.bar b{{text-align:right;color:{INK};font-weight:500}}
table{{width:100%;border-collapse:collapse;margin-top:6px}}
th{{font:500 12px/1 "SF Mono",monospace;letter-spacing:.08em;color:{MUTED};text-align:left;padding:8px 6px;border-bottom:1px solid {INK};white-space:nowrap}}
td{{font-size:12px;line-height:1.5;padding:9px 6px;border-bottom:1px solid {LINE};vertical-align:top}}
td.num{{text-align:right;font-variant-numeric:tabular-nums}}
td .sub{{display:block;font:400 12px/1.4 "SF Mono",monospace;color:{MUTED};margin-top:2px}}
.pill{{display:inline-block;padding:3px 6px;font:500 12px/1 "SF Mono",monospace;border:1px solid}}
.pill.high{{color:{GREEN};border-color:{GREEN}}}
.pill.mid{{color:{AMBER};border-color:{AMBER}}}
.pill.low{{color:{BLUE};border-color:{BLUE}}}
.rail h3{{font:600 13px/1.3 "SF Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:{INK};margin:0 0 12px}}
.rail section{{padding:0 0 16px;margin-bottom:16px;border-bottom:1px solid {LINE}}}
.finding{{display:flex;gap:8px;font-size:12px;line-height:1.65;color:{MUTED};margin:8px 0}}
.finding .n{{font:500 12px/1.5 "SF Mono",monospace;color:{ACCENT};flex:none}}
.tl{{border-left:1px solid {LINE};padding-left:12px;margin-left:2px}}
.tl div{{position:relative;margin-bottom:12px;font-size:12px;line-height:1.6;color:{MUTED}}}
.tl div::before{{content:"";position:absolute;left:-16px;top:5px;width:5px;height:5px;background:{ACCENT};border-radius:50%}}
.tl b{{display:block;font:500 12px/1.4 "SF Mono",monospace;color:{INK}}}
.rel{{display:flex;gap:9px;margin:12px 0;text-decoration:none}}
.rel svg{{width:56px;height:38px;flex:none;border:1px solid {LINE}}}
.rel span{{font-size:12px;line-height:1.5;color:{INK}}}
.rel small{{display:block;font:400 12px/1.4 "SF Mono",monospace;color:{MUTED};margin-top:2px}}
.term{{font-size:12px;line-height:1.6;color:{MUTED};margin:7px 0}}
.term b{{color:{INK};font-weight:500}}
.method{{margin-top:18px;border-top:1px solid {INK};padding-top:12px;font-size:12px;line-height:1.8;color:{MUTED}}}
.method b{{color:{INK};font-weight:500}}
footer{{grid-column:1/-1;border-top:1px solid {LINE};padding:14px 0;font:400 12px/1.6 "SF Mono",monospace;color:{MUTED};display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}}
@media (max-width:1100px){{
  .shell{{grid-template-columns:1fr}}
  .side{{position:static;height:auto;flex-direction:row;flex-wrap:wrap;align-items:center;padding:12px 16px}}
  .issue,.side-foot{{display:none}}
  .nav{{flex-direction:row;flex-wrap:wrap}}
  .nav a,.btn,.tab{{min-height:44px;display:inline-flex;align-items:center}}
  .main{{grid-template-columns:1fr;padding:0 16px 20px}}
  .rail{{border-left:0;border-top:1px solid {LINE};padding:18px 0 0}}
  .kpis{{grid-template-columns:1fr 1fr}}
  .split{{grid-template-columns:1fr}}
}}
@media (max-width:620px){{
  .search{{max-width:none}}
  .top{{flex-wrap:wrap}}
  .who{{margin-left:0}}
  h1{{font-size:30px}}
  .kpis{{grid-template-columns:1fr}}
  .tabs{{overflow-x:auto}}
  table{{min-width:620px}}
  .tablewrap{{overflow-x:auto}}
}}
</style></head>
<body>
<a class="skip" href="#main">跳到主内容</a>
<div class="shell">
<aside class="side">
  <div class="brand"><span class="mark">ED</span><span>循证前沿<small>EVIDENCE DESK</small></span></div>
  <div class="issue"><b>2026 年度盘点</b><br>第 12 期 / 12 月<br>128 项研究 · 24,860 人</div>
  <nav class="nav" aria-label="主导航">
    <a class="on" href="#main">{ico("grid")}总览<span class="ct">12</span></a>
    <a href="#trials">{ico("flask")}研究库<span class="ct">128</span></a>
    <a href="#cohorts">{ico("users")}队列<span class="ct">9</span></a>
    <a href="#guides">{ico("book")}指南<span class="ct">21</span></a>
    <a href="#alerts">{ico("alert")}预警<span class="ct">3</span></a>
  </nav>
  <div class="side-foot">数据截至 2026-12-12<br>仅用于研究情报，不构成诊疗建议</div>
</aside>
<div class="main">
  <div class="top">
    <label class="search">{ico("search")}<input id="q" type="search" placeholder="搜索研究、靶点、作者…" aria-label="搜索研究"></label>
    <button class="btn">{ico("filter")}筛选</button>
    <button class="btn">{ico("down")}导出</button>
    <span class="who"><span class="avatar">DS</span>Doctor Q · 编辑台</span>
  </div>
  <main class="content" id="main">
    <p class="kicker">Annual review / 2026</p>
    <h1>免疫学年度盘点：<br>从“有效”走向“可复现”。</h1>
    <p class="deck">128 项研究、24,860 名受试者、7 个治疗领域。我们按证据等级、样本量与终点一致性重排，而不是按热度。</p>
    <div class="byline"><span class="badge">{ico("check")}同行评议 86%</span><span>更新 2026-12-12 09:40</span><span>阅读 18 分钟</span><span>引用 42</span></div>
    <figure class="hero">
      <svg viewBox="0 0 900 250" role="img" aria-labelledby="h-t h-d">
        <title id="h-t">证据地图 — 2026</title><desc id="h-d">128 个研究节点按领域与证据等级分布在时间轴上，颜色表示等级。</desc>
        <rect width="900" height="250" fill="{PAPER2}"/>
        <g stroke="{LINE}" stroke-width="1"><path d="M0 62h900M0 124h900M0 186h900"/></g>
        <g fill="{BLUE}" opacity=".9">
          <circle cx="62" cy="70" r="7"/><circle cx="110" cy="96" r="5"/><circle cx="156" cy="58" r="6"/><circle cx="210" cy="112" r="8"/><circle cx="268" cy="84" r="5"/><circle cx="322" cy="132" r="7"/><circle cx="380" cy="72" r="6"/><circle cx="438" cy="118" r="9"/><circle cx="496" cy="94" r="5"/><circle cx="552" cy="142" r="7"/><circle cx="610" cy="80" r="6"/><circle cx="668" cy="126" r="8"/><circle cx="724" cy="66" r="5"/><circle cx="782" cy="108" r="7"/><circle cx="840" cy="88" r="6"/>
        </g>
        <g fill="{ACCENT}"><circle cx="210" cy="112" r="12" opacity=".22"/><circle cx="438" cy="118" r="14" opacity=".22"/><circle cx="668" cy="126" r="12" opacity=".22"/></g>
        <path d="M0 168 C120 156 200 172 300 150 C420 124 520 146 620 118 C720 92 820 108 900 84" fill="none" stroke="{ACCENT}" stroke-width="2"/>
        <g fill="{INK}" font-family="SF Mono,Consolas,monospace" font-size="12" letter-spacing="2"><text x="20" y="22">EVIDENCE MAP / 128 STUDIES</text><text x="20" y="238">2021 — 2026</text><text x="760" y="238">SOURCE / DESK</text></g>
      </svg>
      <figcaption>图 01 — 证据地图。每个点是一项研究；横轴为时间，纵轴为证据等级；三个大点为本期重点。</figcaption>
    </figure>
    <div class="kpis">
      <div class="kpi"><p class="l">研究条目</p><p class="v">128</p><p class="d">+24 / 较去年</p>{sparks[0]}</div>
      <div class="kpi"><p class="l">受试者</p><p class="v">24,860</p><p class="d">+3,420</p>{sparks[1]}</div>
      <div class="kpi"><p class="l">有效率</p><p class="v">18.4%</p><p class="d">+2.1pp</p>{sparks[2]}</div>
      <div class="kpi"><p class="l">证据置信度</p><p class="v">92%</p><p class="d">+4pp</p>{sparks[3]}</div>
    </div>
    <div class="tabs" role="tablist" aria-label="视图">
      <button class="tab" role="tab" aria-selected="true" data-panel="p-overview">概览</button>
      <button class="tab" role="tab" aria-selected="false" data-panel="p-trials">研究表</button>
      <button class="tab" role="tab" aria-selected="false" data-panel="p-method">方法</button>
    </div>
    <div class="panel" id="p-overview">
      <div class="panel-head"><h2>证据增长</h2><span>2021—2026 / 条目</span></div>
      <figure class="chart">{line}<figcaption>图 02 — 证据条目增长；2026 为当前快照，非预测。</figcaption></figure>
      <div class="split">
        <div class="bars">
          <h3>按证据等级</h3>
          <div class="bar"><span>III 期</span><span class="track"><span class="fill a" style="width:82%"></span></span><b>42</b></div>
          <div class="bar"><span>II 期</span><span class="track"><span class="fill" style="width:64%"></span></span><b>33</b></div>
          <div class="bar"><span>I 期</span><span class="track"><span class="fill g" style="width:48%"></span></span><b>25</b></div>
          <div class="bar"><span>真实世界</span><span class="track"><span class="fill m" style="width:55%"></span></span><b>28</b></div>
        </div>
        <div class="bars">
          <h3>本期重点</h3>
          <p style="font-size:12px;line-height:1.7;color:{MUTED}">三项研究改变了临床问题的提法：重症川崎病的 IL-6 阻断、CAR-T 在 SLE 的剂量窗口、补体抑制在 aHUS 的停药策略。</p>
          <p style="margin-top:12px"><a href="#trials" style="font:500 12px/1 SF Mono,monospace;color:{ACCENT};text-decoration:none;border-bottom:1px solid {ACCENT};padding-bottom:3px">看研究表 →</a></p>
        </div>
      </div>
      <div class="panel-head" style="margin-top:18px"><h2 style="font-size:18px">研究快览</h2><span>4 / 128 · 按证据等级</span></div>
      <div class="tablewrap"><table>
        <thead><tr><th>研究</th><th>期别</th><th class="num">样本</th><th>主要终点</th><th class="num">效应</th><th>状态</th><th class="num">更新</th></tr></thead>
        <tbody>{trs_preview}</tbody>
      </table></div>
    </div>
    <div class="panel" id="p-trials" hidden>
      <div class="panel-head"><h2>研究表</h2><span>7 / 128 · 按证据等级</span></div>
      <div class="tablewrap"><table id="trials">
        <thead><tr><th>研究</th><th>期别</th><th class="num">样本</th><th>主要终点</th><th class="num">效应</th><th>状态</th><th class="num">更新</th></tr></thead>
        <tbody>{trs}</tbody>
      </table></div>
    </div>
    <div class="panel" id="p-method" hidden>
      <div class="panel-head"><h2>方法</h2><span>口径 / 限制</span></div>
      <p class="deck">样本为 2021—2026 公开注册与同行评议研究；证据等级按研究设计、样本量与终点一致性重排；效应量为各研究主要终点的标准化差值，不可跨终点直接比较。</p>
      <p class="deck" style="margin-top:12px">限制：未纳入未注册研究；部分预印本未经同行评议；样本量与效应量不能替代临床决策。</p>
    </div>
    <div class="method"><b>方法注</b> 数据来自公开注册库与期刊摘要；状态分为同行评议、预印本、进行中；效应量仅用于本页排序，不构成诊疗建议。最后更新 2026-12-12。</div>
  </main>
  <aside class="rail">
    <section><h3>关键结论</h3>
      <div class="finding"><span class="n">01</span><span>重症川崎病：IL-6 阻断把冠脉 Z-score 拉回 0.42，但发热窗口仍是关键。</span></div>
      <div class="finding"><span class="n">02</span><span>CAR-T 在 SLE 的有效剂量窗口比预期窄；低剂量组复发率更高。</span></div>
      <div class="finding"><span class="n">03</span><span>补体抑制在 aHUS 的停药策略，比“终身维持”更值得研究。</span></div>
    </section>
    <section><h3>时间线</h3><div class="tl">
      <div><b>2026-12-12</b>年度盘点发布，128 项研究入库。</div>
      <div><b>2026-11-28</b>IL-6 阻断 III 期结果更新。</div>
      <div><b>2026-10-16</b>CAR-T 剂量窗口预印本上线。</div>
      <div><b>2026-09-04</b>补体停药策略共识发布。</div>
    </div></section>
    <section><h3>相关阅读</h3>
      <a class="rel" href="#main">{thumb(0)}<span>重症川崎病的冠脉结局<small>综述 / 12 分钟</small></span></a>
      <a class="rel" href="#main">{thumb(1)}<span>CAR-T 剂量窗口<small>预印本 / 8 分钟</small></span></a>
      <a class="rel" href="#main">{thumb(2)}<span>补体抑制停药策略<small>共识 / 10 分钟</small></span></a>
    </section>
    <section><h3>术语</h3>
      <p class="term"><b>Z-score</b> 冠脉内径相对体表面积的标准化评分。</p>
      <p class="term"><b>SLEDAI-2K</b> SLE 疾病活动度评分。</p>
      <p class="term"><b>ACR50</b> 美国风湿病学会 50% 改善标准。</p>
    </section>
  </aside>
  <footer><span>循证前沿 · Evidence Desk / 2026 年度盘点</span><span>数据仅用于研究情报</span><span>第 12 期 · 2026-12-12</span></footer>
</div>
</div>
<script>
const tabs=[...document.querySelectorAll('.tab')];
tabs.forEach(t=>t.addEventListener('click',()=>{{
  tabs.forEach(x=>x.setAttribute('aria-selected',x===t?'true':'false'));
  document.querySelectorAll('.panel').forEach(p=>p.hidden=true);
  const el=document.getElementById(t.dataset.panel); if(el) el.hidden=false;
}}));
const q=document.getElementById('q');
if(q){{
  const rows=[...document.querySelectorAll('#trials tbody tr')];
  q.addEventListener('input',()=>{{
    const v=q.value.trim().toLowerCase();
    rows.forEach(r=>{{r.hidden=!!v && !r.textContent.toLowerCase().includes(v);}});
  }});
}}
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
    print("evidence desk:", len(h), "chars ->", a.out or "(stdout)")
