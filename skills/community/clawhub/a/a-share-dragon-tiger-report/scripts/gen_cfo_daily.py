#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CFO 版完整三件套生成器（v2.4）—— HTML（10 章）+ PDF + 数据驱动 PPTX。

与 `generate_daily.py` 的分工：
  * `generate_daily.py` 是两套排版样式的日更管线（classic 精简 7 章 / BII 双栏 14 页）；
  * 本脚本是 **CFO 版完整版**：按历史实战 `gen_cfo_report.py` 的 10 章骨架固化为数据驱动实现，
    不写死任何当日个股/文案——漏斗、管道、CFO 两只标的全部由数据现算；人工研判文案
    （定性 / 主线 / 盘前 / 预判 / 风险）走 data.json 的可选 `analysis` 段注入，缺项降级为占位提示。

10 章结构：封面 → 口径 → 执行摘要 → CFO 选股 → 四层漏斗 → 候选全景 → 信号表 →
α 账本 → 盘前检查 → 五条预判 → 三类风险 → 免责。

用法：
    python3 scripts/gen_cfo_daily.py --data strategy/sample_data.json --date 2026-11-11
    python3 scripts/gen_cfo_daily.py --data data.json --date 2026-11-11 --out dragon-tiger-20261111
    python3 scripts/gen_cfo_daily.py --no-pptx --data data.json   # 只要 HTML/PDF

`analysis` 段（可选，data.json 顶层）：
    "analysis": {
      "verdict": "CFO 定性一句话",
      "mainline": ["主线一 …", "主线二 …"],
      "preopen":  [{"item": "竞价观察", "action": "…"}, ...],
      "predictions": [{"claim": "…", "falsify": "…", "source": "…"}, ...],
      "risks": {"systematic": "…", "single": "…", "divergence": "…"}
    }
"""

from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import sys
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from strategy import calibers as C          # noqa: E402
from strategy import cfo_picks as CP        # noqa: E402
from strategy import formulas as F          # noqa: E402
from strategy import funnel as FN           # noqa: E402
from strategy import pipeline as PL         # noqa: E402
from strategy import playbook as PB         # noqa: E402

# 复用日更管线的装配、漏斗渲染、信号表渲染与 PDF 导出，避免两套实现漂移。
from scripts import generate_daily as GD    # noqa: E402

REPO = pathlib.Path(__file__).resolve().parent.parent

NAVY = "#002B5C"
GOLD = "#C5A572"
UP = "#C1272D"
DOWN = "#1E8449"
INK = "#12181F"
INK3 = "#6B7785"
LINE = "#DDE3EA"
BGSOFT = "#F6F8FA"
FONT = "PingFang SC"

KIND_CN = {"limit_up": "① 涨停/连板伏击", "breakout": "② 起涨点伏击"}


# ------------------------------------------------------------------ 装配
def _assemble(data: dict[str, Any]):
    inds, stocks = GD._build_inputs(data)
    fr = FN.run_funnel(inds, stocks)
    funnel_pass = [s.merged for s in fr.l3_pass] or data.get("candidates", [])
    ctx = data.get("context", {}) or {}
    equity = float(ctx.get("equity", C.CFO_EQUITY))
    stage = str(ctx.get("stage", "II")).upper()
    ice = F.is_ice_point(
        int(ctx.get("limit_up_count", 60)), float(ctx.get("broken_rate", 0.2)),
        float(ctx.get("index_pct", 0))) if ctx else False
    result = PL.run_pipeline(funnel_pass, equity=equity, stage=stage, ice_point=ice)
    # 存在 v7.1 引擎旁路结果时，按存活优先口径复核 CFO 配对（veto 剔除、存活入选）；
    # 无引擎标签数据时回退旧版纯交易面分组，保持向后兼容。
    alive_only = bool((data.get("v71") or {}).get("results"))
    cfo_report = CP.select_picks(
        funnel_pass, equity=C.CFO_EQUITY, per_name=C.CFO_PER_NAME, alive_only=alive_only)
    return inds, fr, funnel_pass, result, cfo_report


def _cand_price(c: dict[str, Any]) -> float:
    for k in ("price", "close", "zxj"):
        if c.get(k) is not None:
            try:
                return float(c[k])
            except (TypeError, ValueError):
                pass
    return 0.0


def _amt(v: Any) -> str:
    """成交额（元）→ 亿/万 可读格式。"""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return GD._esc(str(v)) if v else "—"
    if x >= 1e8:
        return f"{x / 1e8:.2f} 亿"
    if x >= 1e4:
        return f"{x / 1e4:.0f} 万"
    return f"{x:,.0f}"


# ------------------------------------------------------------------ HTML 片段
def _cfo_table(cfo: CP.CfoReport) -> str:
    head = (
        f"<p class='muted'>总资金 <b>{cfo.equity:,.0f}</b> 元 · 单只观察仓 ≤ <b>{cfo.per_name:,.0f}</b> 元 · "
        f"本期总仓位上限 <b>{C.CFO_TOTAL_CAP_PCT:.0%}</b>（≤{C.CFO_TOTAL_CAP_YUAN:,.0f} 元）· "
        f"环境档位 <b>{C.CFO_REGIME}</b>（新开仓冻结）· 目标位锚 <b>+{C.CFO_TARGET_PCT:.0%}</b>（观察位，非收益承诺）· "
        f"目标价 = 收盘 ×1.15，止损价 = 收盘 ×0.92，股数按 {C.CFO_LOT_SIZE} 股整手取整</p>"
    )
    if not cfo.picks:
        extra = "".join(f"<p class='callout'>{GD._esc(n)}</p>" for n in cfo.notes)
        return head + "<p class='callout'>今日无满足 CFO 伏击条件的过闸标的，不强行配对。</p>" + extra

    colgroup = ("<colgroup>" + "".join(
        f"<col style='width:{w}%'>" for w in
        (7, 7, 6, 6, 8, 7, 6, 6, 6, 8, 21, 22)) + "</colgroup>")
    parts = [head,
             "<table class='cfo-table'>" + colgroup +
             "<tr><th>类型</th><th>代码</th><th>名称</th><th>板块</th><th>收盘/涨幅</th>"
             "<th>入场区间</th><th>目标价</th><th>止损价</th><th>股数</th><th>名义(元)</th>"
             "<th>选股逻辑</th><th>风控</th></tr>"]
    for p in cfo.picks:
        risk = p.risk or "破止损价离场；单票亏损不超过 -8%"
        _w = [x for x in p.warnings if x not in risk]
        if _w:
            risk += "；" + "；".join(_w)
        engine_tag = ""
        if p.engine_score is not None:
            engine_tag = f"<br><span class='muted'>引擎 {p.engine_score:.2f} 分 · {GD._esc(p.engine_status)}</span>"
        parts.append(
            f"<tr><td>{KIND_CN.get(p.kind, p.kind)}</td><td>{GD._esc(p.code)}</td><td><b>{GD._esc(p.name)}</b></td>"
            f"<td>{GD._esc(p.sector)}</td><td>{p.close:.2f}（{p.pct:+.2f}%）</td>"
            f"<td>{p.entry_low} ~ {p.entry_high}</td>"
            f"<td class='ok'>{p.target:.2f}</td><td class='no'>{p.stop:.2f}</td>"
            f"<td>{p.shares or '—'}</td><td>{p.notional:,.2f}</td>"
            f"<td>{GD._esc(p.thesis) or '—'}{engine_tag}</td><td>{GD._esc(risk)}</td></tr>"
        )
    parts.append("</table>")
    for note in cfo.notes:
        parts.append(f"<p class='callout'>{GD._esc(note)}</p>")
    return "\n".join(parts)


def _cfo_cards(cfo: CP.CfoReport) -> str:
    cards = []
    for p in cfo.picks:
        tag = KIND_CN.get(p.kind, p.kind)
        risk = p.risk or "破止损价离场"
        _w = [x for x in p.warnings if x not in risk]
        if _w:
            risk += "；" + "；".join(_w)
        cards.append(f"""
<div class="pick-card">
  <h3>{GD._esc(p.name)} <span class="tag">{tag}</span></h3>
  <p><b>收盘：{p.close:.2f} 元（{p.pct:+.2f}%）</b>｜{GD._esc(p.sector) or '板块待补'}｜成交 {_amt(p.amount)}｜技术信号 {GD._esc(p.tech_signal) or '—'}</p>
  <p><b>选股逻辑：</b>{GD._esc(p.thesis) or '待补充（需结合板块领涨/放量与形态）'}
  {('<br><span class="muted">引擎旁路：' + f'{p.engine_score:.2f} 分 · {GD._esc(p.engine_status)}' + '</span>') if p.engine_score is not None else ''}</p>
  <p><b>观察仓 ≤{cfo.per_name:,.0f} 元（约 {p.shares:,} 股 · 名义 {p.notional:,.2f} 元）｜入场 {p.entry_low} ~ {p.entry_high}｜
  目标位 {p.target:.2f}（+{C.CFO_TARGET_PCT:.0%}，观察位非承诺）｜止损 {p.stop:.2f}（-{C.CFO_STOP_PCT:.0%}）</b></p>
  <p class="muted"><b>风控：</b>{GD._esc(risk)}</p>
</div>""")
    return "\n".join(cards)


def _cand_panorama(data: dict, rows: list) -> str:
    by_code = {r.code: r for r in rows}
    parts = ["<table><tr><th>代码</th><th>名称</th><th>行业</th><th class='num'>收盘</th>"
             "<th class='num'>分位</th><th class='num'>额比</th><th class='num'>分</th><th>信号</th></tr>"]
    for c in data.get("candidates", []):
        sig = by_code.get(c["code"])
        score = f"{sig.score:.1f}" if sig else "—"
        action = sig.action if sig else "—"
        parts.append(
            f"<tr><td>{GD._esc(c['code'])}</td><td><b>{GD._esc(c['name'])}</b></td><td>{GD._esc(c.get('sector',''))}</td>"
            f"<td class='num'>{_cand_price(c):.2f}</td>"
            f"<td class='num'>{float(c.get('rank', 0) or 0):.1f}%</td>"
            f"<td class='num'>{float(c.get('vr', 0) or 0):.2f}×</td>"
            f"<td class='num'>{score}</td><td>{action}</td></tr>"
        )
    parts.append("</table>")
    return "\n".join(parts)


def _preopen(analysis: dict) -> str:
    items = analysis.get("preopen")
    parts = ["<table><tr><th>#</th><th>检查项</th><th>做法</th></tr>"]
    if items:
        for i, it in enumerate(items[:6], 1):
            parts.append(f"<tr><td>{i}</td><td>{GD._esc(it.get('item',''))}</td><td>{GD._esc(it.get('action',''))}</td></tr>")
    else:
        parts.append("<tr><td colspan='3' class='muted'>盘前 6 项检查待按当日盘面补充；默认关注：竞价强度、板块确认、外围、连板梯队、仓位纪律、T+1 纪律。</td></tr>")
    parts.append("</table>")
    return "\n".join(parts)


def _predictions(analysis: dict) -> str:
    items = analysis.get("predictions") or []
    parts = []
    if not items:
        return "<div class='callout'>次日可证伪预判待按当日盘面撰写（契约：5 条硬性数量，每条须有 claim + falsify）。示例占位，不构成判断。</div>"
    for i, it in enumerate(items[:5], 1):
        claim = GD._esc(it.get("claim", ""))
        falsify = GD._esc(it.get("falsify", ""))
        source = GD._esc(it.get("source", ""))
        parts.append(
            f"<div class='finding'><div class='fn'>{i}</div><div class='ft'>"
            f"<b>{claim}</b><br><span class='muted'>证伪：{falsify}｜来源：{source}</span></div></div>"
        )
    return "\n".join(parts)


def _risks(analysis: dict) -> str:
    r = analysis.get("risks", {}) or {}
    sys_r = r.get("systematic") or "系统性风险待补充。"
    single = r.get("single") or "主线单点风险待补充。"
    divergence = r.get("divergence") or "链条分歧待补充。"
    return (
        f"<div class='callout warn'><span class='ct'>系统性</span>{GD._esc(sys_r)}</div>"
        f"<div class='callout warn'><span class='ct'>主线单点</span>{GD._esc(single)}</div>"
        f"<div class='callout warn'><span class='ct'>链条分歧</span>{GD._esc(divergence)}</div>"
    )


MIG_CN = {"new": "新×1.2", "old": "旧×0.8", "neutral": "中性×1.0"}


def _v71_section(v71: dict) -> str:
    """v7.1 五组 22 因子引擎 · 只读旁路章节。

    纪律：本层无剔除权、无打分权、无仓位上调权、不生成 BUY；引擎分值仅参考列，
    不替代四层漏斗/五维共振打分。缺 v71 段时返回空串，向后兼容。
    """
    if not v71:
        return ""
    regime = v71.get("regime", {}) or {}
    sw = v71.get("switchDay", {}) or {}
    summ = v71.get("summary", {}) or {}
    results = v71.get("results", []) or []
    pre = v71.get("preTrigger", []) or []
    dq = v71.get("dataQuality", []) or []
    cross = v71.get("cfoCrossCheck", []) or []

    parts = [
        "<div class='callout warn'><b>v7.1 引擎只读旁路</b>："
        + GD._esc(v71.get("discipline", "无剔除权、无打分权、无仓位上调权、不生成 BUY。"))
        + "<br><span class='muted'>" + GD._esc(v71.get("source", "")) + "</span></div>"
    ]

    # 环境仪表盘 KPI
    parts.append("<div class='kpis'>")
    parts.append(
        f"<div class='kpi down'><div class='k'>vetoRate（F20 双轨制）</div>"
        f"<div class='v'>{GD._esc(regime.get('vetoRate') or '—')}</div>"
        f"<div class='s'>触发≥3 项占比 {summ.get('vetoCount', '—')}/{len(results)}</div></div>")
    parts.append(
        f"<div class='kpi down'><div class='k'>regime / W 开关</div>"
        f"<div class='v'>{GD._esc(regime.get('tier') or '—')} / {GD._esc(regime.get('wSwitch') or '—')}</div>"
        f"<div class='s'>{GD._esc(regime.get('vetoPolicy') or '—')}</div></div>")
    parts.append(
        f"<div class='kpi warn'><div class='k'>切换日判定</div>"
        f"<div class='v'>{'✓' if sw.get('isMigrationDay') else '—'}</div>"
        f"<div class='s'>{GD._esc(sw.get('maturity') or '—')}</div></div>")
    parts.append(
        f"<div class='kpi gold'><div class='k'>预触发监控名单</div>"
        f"<div class='v'>{len(pre)} 只</div><div class='s'>三灯批量·2/3 亮即入榜</div></div>")
    parts.append("</div>")

    # 切换日判定条
    c1 = "✓" if sw.get("c1") else "—"
    c2 = "✓" if sw.get("c2") else "—"
    c3 = "✓" if sw.get("c3") else "—"
    parts.append(
        f"<div class='callout'><b>主线资金大切换（切换日模型链）：</b>"
        f"C1 宽度坍缩 {c1} ∧ C2 主线断裂 {c2} ∧ C3 背离抄底 {c3}；"
        f"旧主线 TOP3 净流出 <b>{sw.get('oldTop3Yi', '—')} 亿</b> = 新方向 TOP5（{sw.get('newTop5Yi', '—')} 亿）的 "
        f"<b>{sw.get('ratio', '—')}×</b>。{GD._esc(sw.get('maturityNote', ''))}</div>")
    if regime.get("bayesNote"):
        parts.append(f"<p class='muted'>贝叶斯共现降级：{GD._esc(regime['bayesNote'])}</p>")
    if regime.get("hysteresisNote"):
        parts.append(f"<p class='muted'>迟滞带：{GD._esc(regime['hysteresisNote'])}</p>")

    # 观察榜参考列
    parts.append("<h3>v7.1 候选池重估观察榜（五组打分 · 只读参考列）</h3>")
    parts.append("<table><tr><th>#</th><th>代码</th><th>名称</th><th class='num'>总分</th>"
                 "<th class='num'>A资金</th><th class='num'>B技术</th><th class='num'>C龙头</th>"
                 "<th class='num'>D估值</th><th class='num'>E叙事</th><th>迁移</th><th class='num'>三灯</th>"
                 "<th class='num'>F19</th><th class='num'>F20</th><th>判定</th></tr>")
    for i, r in enumerate(results, 1):
        g = r.get("groups", {}) or {}
        mig = MIG_CN.get(r.get("mig"), r.get("mig") or "—")
        veto_txt = "<span class='no'>⛔ veto 禁入</span>" if r.get("veto") else "<span class='ok'>存活·WATCH</span>"
        parts.append(
            f"<tr><td class='num'>{i}</td><td>{GD._esc(r.get('code') or '')}</td>"
            f"<td><b>{GD._esc(r.get('name') or '')}</b></td>"
            f"<td class='num'>{r.get('total', '—')}</td>"
            f"<td class='num'>{g.get('A', '—')}</td><td class='num'>{g.get('B', '—')}</td>"
            f"<td class='num'>{g.get('C', '—')}</td><td class='num'>{g.get('D', '—')}</td>"
            f"<td class='num'>{g.get('E', '—')}</td><td>{GD._esc(mig)}</td>"
            f"<td class='num'>{r.get('lightCount', '—')}</td>"
            f"<td class='num'>{r.get('f19', '—')}</td><td class='num'>{r.get('f20', '—')}</td>"
            f"<td>{veto_txt}</td></tr>")
    parts.append("</table>")
    if summ.get("top3"):
        parts.append("<p class='muted'>未 veto 三强（引擎排序，非 BUY）："
                     + "；".join(GD._esc(t) for t in summ["top3"])
                     + f"｜平均总分 {summ.get('avgTotal', '—')}。</p>")

    # 预触发三灯名单
    if pre:
        parts.append("<h3>预触发监控名单（三灯批量）</h3>")
        parts.append("<table><tr><th>名称</th><th class='num'>灯数</th><th class='num'>RSI6</th>"
                     "<th class='num'>KDJ-J</th><th class='num'>换手%</th><th class='num'>量比</th>"
                     "<th class='num'>F19</th><th>退化/缺失口径</th></tr>")
        for w in pre:
            miss = "、".join(w.get("missing", []) or []) or "—"
            parts.append(
                f"<tr><td><b>{GD._esc(w.get('name') or '')}</b></td>"
                f"<td class='num'>{w.get('lightCount', '—')}/3</td>"
                f"<td class='num'>{w.get('rsi6', '—')}</td><td class='num'>{w.get('J', '—')}</td>"
                f"<td class='num'>{w.get('turnover', '—')}</td><td class='num'>{w.get('volRatio', '—')}</td>"
                f"<td class='num'>{w.get('F19', '—')}</td><td class='muted'>{GD._esc(miss)}</td></tr>")
        parts.append("</table>")

    # CFO 标的引擎侧交叉验证（风险提问，不推翻 CFO 观察仓）
    if cross:
        parts.append("<h3>CFO 标的 · 引擎侧交叉验证（风险提问）</h3>")
        parts.append("<table><tr><th>代码</th><th>名称</th><th>引擎状态</th><th>三灯</th><th>旁路提示</th></tr>")
        for c in cross:
            parts.append(
                f"<tr><td>{GD._esc(c.get('code') or '')}</td><td><b>{GD._esc(c.get('name') or '')}</b></td>"
                f"<td>{GD._esc(c.get('engineStatus') or '—')}</td><td class='num'>{GD._esc(str(c.get('lights') or '—'))}</td>"
                f"<td class='muted'>{GD._esc(c.get('note') or '')}</td></tr>")
        parts.append("</table>")

    # 数据质量与时效台账
    if dq:
        parts.append("<h3>数据质量与时效台账</h3>")
        parts.append("<table><tr><th>项目</th><th>状态</th><th>影响与处置</th></tr>")
        for q in dq:
            parts.append(
                f"<tr><td>{GD._esc(q.get('item') or '')}</td><td>{GD._esc(q.get('status') or '')}</td>"
                f"<td class='muted'>{GD._esc(q.get('note') or '')}</td></tr>")
        parts.append("</table>")

    return "\n".join(parts)


def _summary_kpis(inds: list, fr: Any, result: dict, cfo: CP.CfoReport) -> str:
    l1 = sum(1 for i in inds if i.rank is not None and i.rank <= C.RANK_LOW_THRESHOLD)
    buy = sum(1 for r in result["rows"] if r.action == "BUY")
    return f"""
<div class="kpis">
  <div class="kpi"><div class="k">候选行业</div><div class="v">{len(inds)}</div><div class="n">个 SW1</div></div>
  <div class="kpi gold"><div class="k">L1 入池</div><div class="v">{l1}</div><div class="n">/{len(inds)}</div></div>
  <div class="kpi down"><div class="k">L2 通过</div><div class="v">{len(fr.l2_pass)}</div><div class="n">只</div></div>
  <div class="kpi up"><div class="k">BUY 信号</div><div class="v">{buy}</div><div class="n">只</div></div>
  <div class="kpi gold"><div class="k">CFO 观察仓</div><div class="v">{len(cfo.picks)}</div><div class="n">只记录跟踪</div></div>
</div>"""


def render_html(data: dict, date: str, out_path: pathlib.Path) -> None:
    inds, fr, funnel_pass, result, cfo = _assemble(data)
    analysis = data.get("analysis", {}) or {}
    ctx = data.get("context", {}) or {}
    v71 = data.get("v71") or {}
    ledger = result["ledger"]

    verdict = analysis.get("verdict") or CP.render_summary(cfo)
    mainline = analysis.get("mainline") or []
    mainline_html = "".join(f"<li>{GD._esc(m)}</li>" for m in mainline) or \
        "<li class='muted'>主线判断待按当日盘面补充。</li>"

    caliber_html = "<pre>" + C.describe().replace("<", "&lt;").replace(">", "&gt;") + "</pre>"
    funnel_html = GD._render_funnel_section(fr, inds)
    signal_html = GD._render_signal_rows(result["rows"])
    panorama_html = _cand_panorama(data, result["rows"])
    v71_html = _v71_section(v71)
    cfo_table = _cfo_table(cfo)
    cfo_cards = _cfo_cards(cfo)
    preopen_html = _preopen(analysis)
    pred_html = _predictions(analysis)
    risk_html = _risks(analysis)

    sens = fr.sensitivity
    disclaimer = PB.playbook()["disclaimer"]

    html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8">
<title>涨停板龙虎榜深度研判报告-{date}</title><style>
@page{{size:A4 portrait;margin:14mm 12mm;}}
:root{{--navy:{NAVY};--gold:{GOLD};--up:{UP};--down:{DOWN};--ink:{INK};--ink3:{INK3};--line:{LINE};--bgsoft:{BGSOFT};}}
*{{box-sizing:border-box;margin:0;padding:0;}}
body{{font-family:"{FONT}","Microsoft YaHei",sans-serif;color:var(--ink);font-size:13px;line-height:1.72;max-width:1000px;margin:0 auto;padding:0 36px 48px;}}
.cover{{background:linear-gradient(150deg,#001A3A,#002B5C 45%,#0A3D6E);color:#fff;padding:56px 44px 48px;margin:0 -36px 40px;}}
.cover h1{{font-size:36px;margin-bottom:8px;}}.cover h1 em{{font-style:normal;color:var(--gold);}}
.cover-sub{{font-size:15px;color:rgba(255,255,255,.82);margin-bottom:24px;}}
.cover-rule{{width:74px;height:3px;background:var(--gold);margin-bottom:24px;}}
.cover-meta{{display:flex;gap:40px;flex-wrap:wrap;border-top:1px solid rgba(255,255,255,.18);padding-top:18px;}}
.cover-meta .k{{font-size:10.5px;color:rgba(255,255,255,.55);}}.cover-meta .v{{font-size:14px;font-weight:600;}}
.cover-verdict{{margin-top:24px;padding:14px 18px;background:rgba(197,165,114,.12);border-left:3px solid var(--gold);font-size:13.5px;line-height:1.78;}}
.chapter{{margin-top:36px;}}.ch-head{{display:flex;align-items:flex-end;gap:14px;border-bottom:2px solid var(--navy);padding-bottom:8px;margin-bottom:18px;}}
.ch-no{{font-size:28px;font-weight:700;color:var(--gold);}}.ch-title{{font-size:20px;font-weight:700;color:var(--navy);}}
h3{{color:var(--navy);margin:18px 0 10px;font-size:15px;}}
table{{border-collapse:collapse;width:100%;margin:10px 0;font-size:12px;}}
th,td{{border:1px solid var(--line);padding:6px 8px;text-align:left;}}
.cfo-table{{table-layout:fixed;}}
.cfo-table td,.cfo-table th{{word-break:break-word;line-height:1.5;vertical-align:top;}}
th{{background:var(--navy);color:#fff;}}.num{{text-align:right;}}tr:nth-child(even){{background:var(--bgsoft);}}
.ok{{color:var(--down);font-weight:600;}}.no{{color:var(--up);font-weight:600;}}
.callout{{background:var(--bgsoft);border-left:4px solid var(--gold);padding:10px 14px;margin:12px 0;}}
.callout.warn{{background:#FDF3F3;border-left-color:var(--up);}}
.callout.buy{{background:#F0FAF3;border-left-color:var(--down);}}
.muted{{color:var(--ink3);font-size:12px;}}
.kpis{{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin:14px 0;}}
.kpi{{background:var(--bgsoft);border-radius:6px;padding:12px;text-align:center;}}
.kpi .k{{font-size:10.5px;color:var(--ink3);}}.kpi .v{{font-size:22px;font-weight:700;color:var(--navy);margin:4px 0;}}
.kpi .n{{font-size:11px;color:var(--ink3);}}.kpi.gold .v{{color:var(--gold);}}.kpi.up .v{{color:var(--up);}}.kpi.down .v{{color:var(--down);}}
.finding{{display:flex;gap:12px;margin:10px 0;padding:10px;background:var(--bgsoft);border-radius:6px;}}
.finding .fn{{flex-shrink:0;width:28px;height:28px;background:var(--navy);color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;}}
.finding.g .fn{{background:var(--gold);}}
.page-break{{page-break-before:always;}}
.pick-card{{border:2px solid var(--gold);border-radius:8px;padding:16px;margin:14px 0;background:#FFFEF8;}}
.pick-card h3{{margin-top:0;color:var(--navy);}}
.pick-card .tag{{display:inline-block;background:var(--gold);color:#fff;padding:2px 10px;border-radius:12px;font-size:11px;margin-left:8px;}}
@media print{{
  body{{max-width:none;margin:0;}}
  *{{-webkit-print-color-adjust:exact;print-color-adjust:exact;}}
  h2,.chapter{{break-after:avoid;page-break-after:avoid;}}
  table,.callout,.pick-card{{break-inside:avoid;page-break-inside:avoid;}}
  thead{{display:table-header-group;}}
}}
</style></head><body>

<div class="cover">
<div class="cover-eyebrow">DAILY REPORT · A-SHARE DRAGON-TIGER · CFO EDITION</div>
<h1>A股涨停板<em>龙虎榜</em>深度研判报告</h1>
<div class="cover-sub">四层漏斗 + CFO 伏击层 · Skill {C.PACKAGE_VERSION} · 框架 {C.FRAMEWORK_DISPLAY} · {cfo.equity:,.0f} 元资金 · 目标位锚 +{C.CFO_TARGET_PCT:.0%}（观察位）</div>
<div class="cover-rule"></div>
<div class="cover-meta">
<div><span class="k">REPORT DATE</span><br><span class="v">{date}</span></div>
<div><span class="k">CAPITAL</span><br><span class="v">{cfo.equity:,.0f} 元</span></div>
<div><span class="k">TARGET ANCHOR</span><br><span class="v">+{C.CFO_TARGET_PCT:.0%}（观察位）</span></div>
<div><span class="k">CALIBER</span><br><span class="v">{C.CALIBER_VERSION}</span></div>
<div><span class="k">SKILL</span><br><span class="v">{C.PACKAGE_VERSION}</span></div>
</div>
<div style="margin-top:14px;font-size:11.5px;color:rgba(255,255,255,.62);line-height:1.7;">四层只读旁路：{C.STACK_LABEL}</div>
<div class="cover-verdict"><b>CFO 定性：</b>{GD._esc(verdict)}</div>
</div>

<div class="chapter">
<div class="ch-head"><div class="ch-no">00</div><div class="ch-title">本报告口径<small>Caliber v2</small></div></div>
{caliber_html}
<div class="callout">敏感度：50% 相对线 → <b>{sens['rule_50pct_relative']} 只</b>过会；任何减速即排除 →
<b>{sens['rule_any_deceleration']} 只</b>；±{abs(sens['rule_50pct_relative']-sens['rule_any_deceleration'])} 只。</div>
</div>

<div class="chapter page-break">
<div class="ch-head"><div class="ch-no">01</div><div class="ch-title">执行摘要<small>Executive Summary</small></div></div>
{_summary_kpis(inds, fr, result, cfo)}
<h3>主线</h3><ul>{mainline_html}</ul>
</div>

<div class="chapter page-break">
<div class="ch-head"><div class="ch-no">02</div><div class="ch-title">CFO 选股 · 单只观察仓 ≤{cfo.per_name:,.0f} 元<small>CFO Picks · {C.CFO_REGIME} 收紧口径</small></div></div>
{cfo_table}
{cfo_cards}
<div class="callout buy"><b>仓位汇总（{C.CFO_REGIME} 收紧口径）：</b>本期入池 <b>{len(cfo.picks)}</b> 只，合计名义 <b>¥{sum(p.notional for p in cfo.picks):,.2f}</b>
（≤ 总上限 ¥{C.CFO_TOTAL_CAP_YUAN:,.0f}，{C.CFO_TOTAL_CAP_PCT:.0%}），单只 ≤ ¥{cfo.per_name:,.0f}；+{C.CFO_TARGET_PCT:.0%} 为技术目标位锚（观察位，非收益承诺）。
单只止损 -{C.CFO_STOP_PCT:.0%}，单笔最大亏损 ≤ ¥{C.CFO_MAX_LOSS_YUAN:,.0f}（-{C.CFO_MAX_LOSS_PCT:.0%}）；W1 新开仓冻结，不追高、不补仓，总回撤超 -6% 强制减半。
口径敏感度：本轮总仓位上限 15%→{C.CFO_TOTAL_CAP_PCT:.0%}、单只额度 7,500→{cfo.per_name:,.0f}、单笔最大亏损 5%→{C.CFO_MAX_LOSS_PCT:.0%}，与上一版金额口径不可直接可比；六条口径 v2.3 与 -{C.CFO_STOP_PCT:.0%} 止损纪律不变。</div>
</div>

<div class="chapter page-break">
<div class="ch-head"><div class="ch-no">03</div><div class="ch-title">四层漏斗<small>Funnel</small></div></div>
{funnel_html}
</div>

<div class="chapter">
<div class="ch-head"><div class="ch-no">04</div><div class="ch-title">候选股全景<small>Candidates</small></div></div>
{panorama_html}
</div>

<div class="chapter page-break">
<div class="ch-head"><div class="ch-no">05</div><div class="ch-title">评分管道信号表<small>Pipeline</small></div></div>
{signal_html}
</div>

<div class="chapter">
<div class="ch-head"><div class="ch-no">05·v7.1</div><div class="ch-title">v7.1 引擎旁路观察榜<small>Read-only Bypass</small></div></div>
{v71_html}
</div>

<div class="chapter">
<div class="ch-head"><div class="ch-no">06</div><div class="ch-title">α 账本<small>Alpha Ledger</small></div></div>
<div class="kpis">
  <div class="kpi"><div class="k">阶段</div><div class="v">{ledger['stage']}</div></div>
  <div class="kpi gold"><div class="k">α_max</div><div class="v">{ledger['alpha_budget']:.0%}</div></div>
  <div class="kpi up"><div class="k">已用</div><div class="v">{ledger['used_pct']:.1%}</div></div>
  <div class="kpi"><div class="k">持仓</div><div class="v">{ledger['positions']}</div></div>
  <div class="kpi gold"><div class="k">目标位锚</div><div class="v">+{C.CFO_TARGET_PCT:.0%}</div></div>
</div>
</div>

<div class="chapter page-break">
<div class="ch-head"><div class="ch-no">07</div><div class="ch-title">盘前 6 项检查<small>Pre-Open</small></div></div>
{preopen_html}
</div>

<div class="chapter">
<div class="ch-head"><div class="ch-no">08</div><div class="ch-title">五条预判<small>Predictions</small></div></div>
{pred_html}
</div>

<div class="chapter page-break">
<div class="ch-head"><div class="ch-no">09</div><div class="ch-title">三类风险<small>Risks</small></div></div>
{risk_html}
</div>

<div class="chapter page-break">
<div class="ch-head"><div class="ch-no">10</div><div class="ch-title">免责声明<small>Disclaimer</small></div></div>
<div class="callout" style="font-size:14px;line-height:1.9;">
<b>{GD._esc(disclaimer)}</b><br><br>
<b>不构成投资建议，市场有风险，投资需谨慎。</b><br><br>
本报告仅供教育研究，不构成投资建议。数据来源 westock（腾讯自选股），可能存在延迟或误差。
资金配置方案基于技术面与板块逻辑推演，不保证收益。投资者应独立决策并咨询持牌顾问。<br><br>
口径 {C.CALIBER_VERSION}｜Skill {C.PACKAGE_VERSION}｜框架 {C.FRAMEWORK_DISPLAY}｜生成时间 {dt.datetime.now().strftime("%Y-%m-%d %H:%M")}｜
Wang Dongjie 王东杰 资深复合型战略财务专家 · 上市公司资本运作操盘手 · 集团化财务管控与风险治理高级工程师<br>
📧 Wdj_@163.com · 📱 13952453499
</div>
</div>

</body></html>"""

    out_path.write_text(html, encoding="utf-8")
    print(f"[1] HTML: {out_path.name} ({out_path.stat().st_size/1024:.1f} KB)")


# ------------------------------------------------------------------ PPTX（数据驱动）
def render_pptx(data: dict, date: str, out_dir: pathlib.Path) -> pathlib.Path:
    """数据驱动 PPTX：封面 / 摘要 / 漏斗 / 候选信号 / α账本 / CFO 两只 / 风险 / 免责。"""
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN

    inds, fr, funnel_pass, result, cfo = _assemble(data)
    analysis = data.get("analysis", {}) or {}
    v71 = data.get("v71") or {}
    ledger = result["ledger"]
    NAVY_C = RGBColor.from_string("002B5C")
    GOLD_C = RGBColor.from_string("C5A572")
    UP_C = RGBColor.from_string("C1272D")
    DOWN_C = RGBColor.from_string("1E8449")
    INK_C = RGBColor.from_string("12181F")
    INK3_C = RGBColor.from_string("6B7785")
    WHITE = RGBColor.from_string("FFFFFF")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    def slide():
        return prs.slides.add_slide(prs.slide_layouts[6])

    def tb(s, l, t, w, h):
        return s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h)).text_frame

    def put(tf, text, size=14, bold=False, color=INK_C, first=False, align=PP_ALIGN.LEFT):
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        p.text = str(text)
        p.font.size = Pt(size); p.font.bold = bold
        p.font.color.rgb = color; p.font.name = FONT; p.alignment = align

    # 1 封面
    s = slide(); s.background.fill.solid(); s.background.fill.fore_color.rgb = NAVY_C
    tf = tb(s, 1, 2, 11.5, 3)
    put(tf, "A股涨停板龙虎榜深度研判报告", 40, True, GOLD_C, first=True)
    put(tf, f"CFO 版 · {date} · Skill {C.PACKAGE_VERSION} · 框架 {C.FRAMEWORK_DISPLAY} · {cfo.equity:,.0f} 元资金 · 目标位锚 +{C.CFO_TARGET_PCT:.0%}（观察位）", 18, False, WHITE)
    put(tf, "四层漏斗 L1→L2→L2.5→L3 + CFO 伏击层", 14, False, GOLD_C)

    # 2 摘要
    s = slide(); tf = tb(s, 0.8, 0.5, 11.5, 6.5)
    put(tf, "01 执行摘要", 24, True, NAVY_C, first=True)
    l1 = sum(1 for i in inds if i.rank is not None and i.rank <= C.RANK_LOW_THRESHOLD)
    buy = sum(1 for r in result["rows"] if r.action == "BUY")
    put(tf, f"• 候选行业：{len(inds)} 个；L1 入池 {l1}/{len(inds)}", 14)
    put(tf, f"• L2 通过 {len(fr.l2_pass)} 只｜L2.5 剔除 {len(fr.l2_5_removed)} 只｜L3 否决 {len(fr.l3_vetoed)} 只", 14)
    put(tf, f"• 评分信号：{buy} BUY / {len(result['rows']) - buy} WATCH·AVOID", 14)
    put(tf, f"• α 预算：{ledger['used_pct']:.0%} 已用，持仓 {ledger['positions']} 笔", 14)
    put(tf, f"• CFO 观察仓：{len(cfo.picks)} 只，单只 ≤ {cfo.per_name:,.0f} 元（{C.CFO_REGIME} 收紧；②起涨点无存活标的留空）", 14, True, NAVY_C)
    for m in (analysis.get("mainline") or [])[:4]:
        put(tf, f"• 主线：{m}", 13, color=UP_C)

    # 3 漏斗
    s = slide(); tf = tb(s, 0.8, 0.5, 11.5, 6.5)
    put(tf, "02 四层漏斗", 24, True, NAVY_C, first=True)
    for ind in inds:
        ok = ind.rank is not None and ind.rank <= C.RANK_LOW_THRESHOLD
        rank_txt = f"{ind.rank:5.1f}%" if ind.rank is not None else "  —  "
        vr_txt = f"{ind.vr:.2f}×" if ind.vr is not None else "—"
        put(tf, f"  L1 {ind.name:8s} 分位 {rank_txt} 额比 {vr_txt}  {'✅入池' if ok else '❌未入池'}",
            12, color=DOWN_C if ok else INK3_C)
    put(tf, f"  L2 个股：{len(fr.l2_pass)} 只入池", 13, color=UP_C)
    put(tf, f"  L2.5：{len(fr.l2_5_removed)} 只剔除｜L3：{len(fr.l3_vetoed)} 只否决", 13)
    put(tf, f"  最终通过：{len(fr.l3_pass)} 只", 14, True, DOWN_C)

    # 4 候选信号
    s = slide(); tf = tb(s, 0.8, 0.5, 11.5, 6.5)
    put(tf, "03 候选股信号", 24, True, NAVY_C, first=True)
    for r in result["rows"][:12]:
        col = DOWN_C if r.action == "BUY" else INK3_C
        put(tf, f"{r.code:10s} {r.name:8s} {r.score:5.1f} 分 {r.action}", 11, color=col)

    # 4b v7.1 旁路摘要（只读）
    if v71:
        s = slide(); tf = tb(s, 0.8, 0.5, 11.5, 6.5)
        rg = v71.get("regime", {}) or {}
        sw = v71.get("switchDay", {}) or {}
        sm = v71.get("summary", {}) or {}
        put(tf, "03·v7.1 引擎旁路摘要（只读）", 24, True, NAVY_C, first=True)
        put(tf, f"• 环境：{rg.get('tier', '—')} / {rg.get('wSwitch', '—')}｜vetoRate {rg.get('vetoRate', '—')}｜{rg.get('vetoPolicy', '—')}", 14, color=UP_C)
        put(tf, f"• 切换日：C1∧C2∧C3 {'✓' if sw.get('isMigrationDay') else '—'}｜{sw.get('maturity', '—')}｜"
                f"旧 TOP3 {sw.get('oldTop3Yi', '—')} 亿 → 新 TOP5 {sw.get('newTop5Yi', '—')} 亿（{sw.get('ratio', '—')}×）", 13)
        if sm.get("top3"):
            put(tf, "• 未 veto 三强（WATCH，非 BUY）：" + "；".join(sm["top3"]), 13, color=DOWN_C)
        for c in v71.get("cfoCrossCheck", []):
            put(tf, f"• {c.get('name', '')}：{c.get('engineStatus', '—')}（{c.get('lights', '—')}）", 12, color=INK3_C)
        put(tf, "纪律：v7.1 只读旁路，无剔除权/打分权/仓位上调权，不生成 BUY；引擎分值仅参考列。", 11, color=INK3_C)

    # 5 α账本
    s = slide(); tf = tb(s, 0.8, 0.5, 11.5, 6.5)
    put(tf, "04 α 账本", 24, True, NAVY_C, first=True)
    put(tf, f"阶段：{ledger['stage']}", 16)
    put(tf, f"α_max：{ledger['alpha_budget']:.0%}", 16)
    put(tf, f"已用：{ledger['used_pct']:.1%}", 16, color=UP_C)
    put(tf, f"剩余：{ledger['remaining']:,.0f} 元", 16)
    put(tf, f"持仓：{ledger['positions']} 笔", 16)

    # 6 CFO 两只
    s = slide(); tf = tb(s, 0.8, 0.5, 11.5, 6.5)
    put(tf, f"05 CFO 观察仓 · 单只 ≤{cfo.per_name:,.0f} 元（{C.CFO_REGIME} 收紧）", 24, True, NAVY_C, first=True)
    if not cfo.picks:
        put(tf, "今日无满足 CFO 伏击条件的过闸标的，不强行配对。", 14, color=INK3_C)
    for p in cfo.picks:
        tag = "伏击涨停板/连板" if p.kind == "limit_up" else "伏击起涨点"
        put(tf, f"{GD._esc(p.name)} {GD._esc(p.code)}（{tag}）", 18, True, UP_C)
        put(tf, f"  收盘 {p.close:.2f}（{p.pct:+.2f}%）｜{GD._esc(p.sector) or '板块待补'}", 13)
        put(tf, f"  入场 {p.entry_low} ~ {p.entry_high}｜目标 {p.target:.2f}（+{C.CFO_TARGET_PCT:.0%}）｜止损 {p.stop:.2f}（-{C.CFO_STOP_PCT:.0%}）",
            13, color=DOWN_C)
        put(tf, f"  观察仓 ≤{cfo.per_name:,.0f} 元（约 {p.shares:,} 股 · 名义 {p.notional:,.2f} 元）", 13, bold=True)
        if p.engine_score is not None:
            put(tf, f"  引擎旁路：{p.engine_score:.2f} 分 · {p.engine_status}", 11, color=INK3_C)
        if p.warnings:
            put(tf, "  ⚠ " + "；".join(p.warnings), 11, color=UP_C)
        put(tf, "", 8)
    put(tf, f"合计名义 ¥{sum(p.notional for p in cfo.picks):,.2f}（≤总上限 {C.CFO_TOTAL_CAP_YUAN:,.0f}）｜目标位锚 +{C.CFO_TARGET_PCT:.0%}（观察位）｜单只止损 -{C.CFO_STOP_PCT:.0%}｜单笔最大亏损 ≤{C.CFO_MAX_LOSS_YUAN:,.0f}", 13, True, GOLD_C)

    # 7 风险
    s = slide(); tf = tb(s, 0.8, 0.5, 11.5, 6.5)
    put(tf, "06 风险提示", 24, True, NAVY_C, first=True)
    r = analysis.get("risks", {}) or {}
    put(tf, "⚠ 系统性：" + (r.get("systematic") or "待补充"), 14, color=UP_C)
    put(tf, "⚠ 主线单点：" + (r.get("single") or "待补充"), 14, color=UP_C)
    put(tf, "⚠ 链条分歧：" + (r.get("divergence") or "待补充"), 14, color=UP_C)

    # 8 免责
    _disclaimer = PB.playbook()["disclaimer"]
    s = slide(); s.background.fill.solid(); s.background.fill.fore_color.rgb = NAVY_C
    tf = tb(s, 1, 2.2, 11.5, 3.4)
    put(tf, "不构成投资建议，市场有风险，投资需谨慎", 28, True, GOLD_C, first=True, align=PP_ALIGN.CENTER)
    put(tf, _disclaimer, 11, False, WHITE, align=PP_ALIGN.CENTER)
    put(tf, f"口径 {C.CALIBER_VERSION} · Skill {C.PACKAGE_VERSION} · 框架 {C.FRAMEWORK_DISPLAY} · westock · {date} · Wang Dongjie 王东杰", 14, False, WHITE, align=PP_ALIGN.CENTER)
    put(tf, "📧 Wdj_@163.com · 📱 13952453499", 12, False, GOLD_C, align=PP_ALIGN.CENTER)

    base = f"涨停板龙虎榜深度研判报告-{date.replace('-', '')}"
    pptx_path = out_dir / f"{base}.pptx"
    prs.save(str(pptx_path))
    print(f"[3] PPTX: {pptx_path.name} ({pptx_path.stat().st_size/1024:.1f} KB, {len(prs.slides)} 页)")
    return pptx_path


def main() -> int:
    ap = argparse.ArgumentParser(description="CFO 版完整三件套：10 章 HTML + PDF + 数据驱动 PPTX")
    ap.add_argument("--data", default=str(REPO / "strategy" / "sample_data.json"))
    ap.add_argument("--date", default=dt.date.today().strftime("%Y-%m-%d"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-pdf", action="store_true", help="跳过 PDF 导出（冒烟用）")
    ap.add_argument("--no-pptx", action="store_true", help="跳过 PPTX（无 python-pptx 时）")
    args = ap.parse_args()

    date_compact = args.date.replace("-", "")
    out_dir = pathlib.Path(args.out) if args.out else REPO / "out" / f"dragon-tiger-{date_compact}"
    out_dir = out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    data_path = pathlib.Path(args.data).expanduser().resolve()
    data = GD.load_data(data_path)

    print("=" * 60)
    print(f" CFO 版完整三件套 · {args.date} · Skill {C.PACKAGE_VERSION} · 口径 {C.CALIBER_VERSION}")
    print("=" * 60)

    base = f"涨停板龙虎榜深度研判报告-{date_compact}"
    html_path = out_dir / f"{base}.html"
    render_html(data, args.date, html_path)

    produced = [html_path]
    if not args.no_pdf:
        pdf_path = out_dir / f"{base}.pdf"
        GD.render_pdf(html_path, pdf_path)
        produced.append(pdf_path)
    if not args.no_pptx:
        try:
            produced.append(render_pptx(data, args.date, out_dir))
        except Exception as e:
            print(f"[!] PPTX 生成失败（已跳过，不影响 HTML/PDF）: {type(e).__name__}: {e}", file=sys.stderr)

    print("\n" + "=" * 60)
    print(f" 已生成于: {out_dir}")
    for f in produced:
        if f.exists():
            print(f"  · {f.name} ({f.stat().st_size/1024:.1f} KB)")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
