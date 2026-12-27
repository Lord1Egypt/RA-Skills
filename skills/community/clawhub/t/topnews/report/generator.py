# -*- coding: utf-8 -*-
"""简报生成器：时段感知的标题、板块、市场定性与分风格操作建议。"""
from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Dict, List, Optional

from analysis import analyze as analyze_items
from analysis.sentiment import SENTIMENT_THRESHOLD, label, sentiment_icon
from collectors.base import NewsItem
from trade_calendar import is_trading_day

PERIOD_INFO = {
    "pre_market": {"name": "盘前", "time": "05:00-09:30", "focus": "开盘预测、隔夜消息消化"},
    "intraday": {"name": "盘中", "time": "09:30-11:30 / 13:00-15:00", "focus": "实时舆情、盘中动态"},
    "midday": {"name": "午盘", "time": "11:30-13:00", "focus": "上午复盘、下午前瞻"},
    "after_market": {"name": "盘后", "time": "15:00-次日05:00", "focus": "次日预判、龙虎榜"},
    "weekend": {"name": "周末", "time": "周六周日（自动识别）", "focus": "下周策略制定"},
    "holiday": {"name": "节假日复盘", "time": "法定节假日自动识别 / 可手动指定", "focus": "节前持仓管理、节后首日观察"},
}

# 各维度在综合评分中的权重（v10：新增 A 股实盘涨跌分布维度）
WEIGHTS = {"news": 0.30, "market": 0.30, "funds": 0.20, "us": 0.10, "futures": 0.10}

# 市场定性阈值直接引用统一常量（与新闻条目共用 ±0.15 一套口径）
VERDICT_THRESHOLD = SENTIMENT_THRESHOLD
_VERDICT_ICON = {"偏多": "🔴", "偏空": "🟢", "震荡": "⚪"}

SEPARATOR = "═" * 44
SUB_SEPARATOR = "─" * 44


def detect_period(now: Optional[datetime] = None) -> str:
    """按当前时间自动选择分析时段（A 股交易时间：09:30-11:30、13:00-15:00）。

    边界约定：
    - 09:25 集合竞价结束至 09:30 开盘前仍归「盘前」（消化竞价结果），不再误判为盘中；
    - 13:00-15:00 为下午交易时段，归「盘中」，不再掉入「盘后」；
    - 15:00 之后才进入「盘后」。
    """
    now = now or datetime.now()
    if now.weekday() >= 5:
        return "weekend"  # 周末含调休上班日，A股均休市
    if not is_trading_day(now):
        return "holiday"  # 法定节假日工作日休市
    hm = now.hour * 100 + now.minute
    if hm < 930:
        return "pre_market"
    if hm < 1130:
        return "intraday"
    if hm < 1300:
        return "midday"
    if hm < 1500:
        return "intraday"
    return "after_market"


class ReportGenerator:
    def generate(self, all_data: Dict[str, List[NewsItem]], period: str = "pre_market") -> str:
        period_info = PERIOD_INFO.get(period, PERIOD_INFO["pre_market"])
        news = (all_data.get("财联社新闻") or []) + (all_data.get("宏观与国际") or [])
        analyze_items(news)

        verdict = self._verdict(all_data, news)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines: List[str] = []
        lines.append(f"📊 {period_info['name']}舆情简报 | {now}")
        lines.append(f"🧭 分析重点：{period_info['focus']}")
        lines.append(SEPARATOR)
        lines.append(verdict["line"])
        lines.append(SEPARATOR)

        lines.extend(self._section_market(all_data.get("美股行情"), "一、美股行情（隔夜）"))
        lines.extend(self._section_market(all_data.get("期货市场"), "二、期货市场"))
        lines.extend(self._section_a_market(all_data.get("A股市场")))
        lines.extend(self._section_sector_heat(all_data.get("A股市场")))
        lines.extend(self._section_funds(all_data.get("资金面")))
        lines.extend(self._section_watchlist(all_data.get("自选股")))
        lines.extend(self._section_news(news, period_info["name"]))
        lines.extend(self._section_sectors(news, all_data.get("A股市场")))
        lines.extend(self._section_advice(verdict, period))

        data_summary = {k: len(v) for k, v in all_data.items()}
        lines.append(SEPARATOR)
        lines.append("📦 数据来源：" + "，".join(f"{k} {v} 条" for k, v in data_summary.items()))
        lines.append("⚠️ 以上内容由公开数据自动汇总生成，仅供参考，不构成投资建议。")
        return "\n".join(lines)

    # ---------- 市场定性 ----------
    def _verdict(self, all_data: Dict[str, List[NewsItem]], news: List[NewsItem]) -> Dict:
        # 1) 新闻情感：按重要性加权
        news_score = 0.0
        weighted = [(n.sentiment, n.importance) for n in news if n.kind == "news"]
        if weighted:
            total_w = sum(w for _, w in weighted)
            news_score = sum(s * w for s, w in weighted) / total_w if total_w else 0.0
        # 只看高重要性新闻时更敏感
        top = [(s, w) for s, w in weighted if w >= 7]
        if top:
            top_w = sum(w for _, w in top)
            news_score = 0.6 * news_score + 0.4 * (sum(s * w for s, w in top) / top_w)

        # 2) 美股：三大指数平均涨跌幅
        us_items = [i for i in (all_data.get("美股行情") or []) if i.kind == "quote"]
        us_pcts = [i.metrics["change_pct"] for i in us_items if i.metrics.get("change_pct") is not None]
        us_score = _clip(_avg(us_pcts) / 1.5, -1, 1) if us_pcts else 0.0

        # 3) 期货：A50 权重最高，铜/油/金辅助
        fut_items = [i for i in (all_data.get("期货市场") or []) if i.kind == "quote"]
        fut_by_name = {i.metrics.get("name"): i.metrics for i in fut_items}
        a50 = (fut_by_name.get("富时A50期指") or {}).get("change_pct")
        futures_score = _clip(a50 / 1.0, -1, 1) if a50 is not None else 0.0
        helpers = [
            (fut_by_name.get("伦铜") or {}).get("change_pct"),
            (fut_by_name.get("原油主连") or fut_by_name.get("纽约原油") or {}).get("change_pct"),
        ]
        helpers = [h for h in helpers if h is not None]
        if helpers:
            futures_score = 0.7 * futures_score + 0.3 * _clip(_avg(helpers) / 2.0, -1, 1)

        # 4) 资金面：主力净流入 + 融资净买入（同一指标只取日期最新一条，与报告展示同口径）
        fund_items = _latest_metric_items(all_data.get("资金面"))
        main_net = margin_net = None
        for item in fund_items:
            m = item.metrics
            if m.get("name") == "两市主力资金净流入":
                main_net = m.get("main_net")
            elif m.get("name") == "两融数据":
                margin_net = m.get("rzjme")
        parts = []
        if main_net is not None:
            parts.append(_clip(main_net / 2e10, -1, 1))  # ±200 亿 → ±1
        if margin_net is not None:
            parts.append(_clip(margin_net / 1e10, -1, 1))  # ±100 亿 → ±1
        funds_score = _avg(parts) if parts else 0.0

        # 5) A 股实盘：涨跌分布情绪（上涨占比 + 涨停/跌停家数差）
        market_items = [i for i in (all_data.get("A股市场") or []) if i.kind == "metric"]
        dist = next((m for m in market_items if m.metrics.get("name") == "涨跌分布"), None)
        market_score = 0.0
        market_parts = []
        if dist:
            up_ratio = dist.metrics.get("up_ratio")
            up_limit = dist.metrics.get("up_limit")
            down_limit = dist.metrics.get("down_limit")
            if up_ratio is not None:
                market_parts.append(_clip((up_ratio - 50.0) / 30.0, -1, 1))  # 80%→+1, 20%→-1
            if up_limit is not None and down_limit is not None:
                market_parts.append(_clip((up_limit - down_limit) / 50.0, -1, 1))  # ±50 家 → ±1
        market_score = _avg(market_parts) if market_parts else 0.0

        # 可得性归一化：缺失维度不参与计算
        scores = {"news": news_score, "us": us_score, "futures": futures_score,
                  "funds": funds_score, "market": market_score}
        available = {
            "news": bool(weighted),
            "us": bool(us_pcts),
            "futures": fut_by_name.get("富时A50期指") is not None or bool(helpers),
            "funds": bool(parts),
            "market": bool(market_parts),
        }
        total_w = sum(WEIGHTS[k] for k in available if available[k]) or 1.0
        final = sum(scores[k] * WEIGHTS[k] for k in scores if available[k]) / total_w

        if final >= VERDICT_THRESHOLD:
            verdict = "偏多"
        elif final <= -VERDICT_THRESHOLD:
            verdict = "偏空"
        else:
            verdict = "震荡"
        mood = {"偏多": "乐观", "偏空": "谨慎", "震荡": "中性"}[verdict]
        # 图标从定性结论派生（而非独立阈值），确保与文字判定始终一致
        icon = _VERDICT_ICON[verdict]
        max_importance = max([w for _, w in weighted], default=0)
        if max_importance >= 8 or abs(final) >= 0.45:
            impact = "高"
        elif max_importance >= 6 or abs(final) >= 0.2:
            impact = "中"
        else:
            impact = "低"
        line = f"🎯 市场定性：{verdict} | {icon} 情感分 {final:+.2f}（{mood}） | 💥 影响等级 {impact}"
        return {
            "line": line,
            "verdict": verdict,
            "score": final,
            "impact": impact,
            "components": {k: round(v, 3) for k, v in scores.items()},
        }

    # ---------- 各区块 ----------
    def _section_market(self, items: Optional[List[NewsItem]], title: str) -> List[str]:
        lines = [title]
        quotes = [i for i in (items or []) if i.kind == "quote"]
        if not quotes:
            lines.append("  （数据源暂不可用）")
            return lines + [""]
        lines.append("  " + " ｜ ".join(f"{q.metrics.get('name')} {q.metrics.get('price', 0):.2f}（{_pct(q.metrics.get('change_pct'))}）" for q in quotes))
        if title.startswith("二"):
            lines.append("  注：A50 期指反映外资对 A 股的隔夜定价；铜、油代表全球需求与通胀预期。")
        return lines + [""]

    # ---------- 三、A 股市场概览（westock 免费源） ----------
    def _section_a_market(self, items: Optional[List[NewsItem]]) -> List[str]:
        lines = ["三、A股市场概览"]
        metrics = [i for i in (items or []) if i.kind == "metric"]
        if not metrics:
            lines.append("  （数据源暂不可用，westock CLI 未安装或调用失败）")
            return lines + [""]
        by_name = {m.metrics.get("name"): m for m in metrics}

        dist = by_name.get("涨跌分布")
        if dist:
            d = dist.metrics
            date = d.get("date") or "数据日未标注"
            up, down = d.get("up_count") or 0, d.get("down_count") or 0
            lines.append(
                f"  📈 涨跌分布（{date}）：上涨 {up:.0f} 家 / 下跌 {down:.0f} 家"
                f" ｜ 涨停 {(d.get('up_limit') or 0):.0f} 家 ｜ 跌停 {(d.get('down_limit') or 0):.0f} 家"
                f" ｜ 上涨占比 {(d.get('up_ratio') or 0):.0f}%"
            )
            if d.get("amount_yi") is not None:
                lines.append(f"  💵 两市成交额 {d['amount_yi']:.0f} 亿")
            ratio = d.get("up_ratio") or 50
            if ratio >= 60:
                lines.append("  ✅ 赚钱效应：强（普涨格局，可适当积极）")
            elif ratio <= 40:
                lines.append("  ⚠️ 赚钱效应：弱（亏钱效应主导，宜控制仓位）")
            else:
                lines.append("  ⚪ 赚钱效应：中性（分化格局，重个股轻指数）")

        idx = by_name.get("三大指数")
        if idx:
            indices = idx.metrics.get("indices") or {}
            parts = [
                f"{name} {(v.get('close') or 0):.2f}（{_pct(v.get('change_pct'))}）"
                for name, v in indices.items()
            ]
            date = idx.metrics.get("date") or "数据日未标注"
            lines.append(f"  📊 三大指数（{date}）：" + " ｜ ".join(parts))
        return lines + [""]

    # ---------- 四、板块热度（westock 免费源） ----------
    def _section_sector_heat(self, items: Optional[List[NewsItem]]) -> List[str]:
        lines = ["四、板块热度（实盘验证）"]
        metrics = [i for i in (items or []) if i.kind == "metric"]
        by_name = {m.metrics.get("name"): m for m in metrics}
        has_content = False

        industry = by_name.get("行业涨幅榜")
        if industry:
            has_content = True
            boards = industry.metrics.get("boards") or []
            date = industry.metrics.get("date") or "数据日未标注"
            lines.append(f"  🔥 行业涨幅榜（{date}）：")
            for b in boards[:6]:
                leader = f"，领涨 {b['leader']}" if b.get("leader") else ""
                lines.append(
                    f"    {b['name']} {(_pct(b.get('change_pct')))}（成交 {b.get('turnover_yi', 0):.0f} 亿{leader}）"
                )

        concept = by_name.get("概念资金榜")
        if concept:
            has_content = True
            boards = concept.metrics.get("boards") or []
            date = concept.metrics.get("date") or "数据日未标注"
            lines.append(f"  💰 概念主力净流入榜（{date}）：")
            for b in boards[:6]:
                pct = _pct(b.get("change_pct"))
                lines.append(
                    f"    {b['name']} 主力净流入 {(b.get('main_net_inflow') or 0) / 1e4:+.1f} 亿（{pct}）"
                )

        lhb = by_name.get("龙虎榜")
        if lhb:
            has_content = True
            stocks = lhb.metrics.get("stocks") or []
            date = lhb.metrics.get("date") or "数据日未标注"
            lines.append(f"  🐯 龙虎榜机构榜（{date}）：")
            for s in stocks[:5]:
                lines.append(
                    f"    {s['name']}（{s.get('code', '')}）净买入 {s.get('net_buy_yi', 0):+.2f} 亿"
                    f"（个股涨跌幅 {s.get('stock_change_pct') or 0:+.2f}%，上榜 {int(s.get('td_days') or 0)} 天）"
                )

        if not has_content:
            lines.append("  （数据源暂不可用）")
        return lines + [""]

    def _section_funds(self, items: Optional[List[NewsItem]]) -> List[str]:
        lines = ["五、资金面"]
        latest = _latest_metric_items(items)
        if not latest:
            lines.append("  （数据源暂不可用）")
            lines.append("  ⚠️ 两市主力资金与两融数据本次均未获取到，资金面维度不参与市场定性加权。")
            return lines + [""]
        for item in latest:
            lines.append(f"  💰 {item.title}")
            if item.content:
                lines.append(f"      {item.content}")
        # 缺失分项必须显式标注，避免读者误以为展示的就是完整资金面
        present = {i.metrics.get("name") for i in latest}
        for metric_name, desc in (
            ("两市主力资金净流入", "两市主力资金净流入（东财日频接口）"),
            ("两融数据", "两融数据（东财数据中心）"),
        ):
            if metric_name not in present:
                lines.append(
                    f"  ⚠️ {desc} 本次暂缺：采集失败或接口无返回，"
                    "该分项未计入市场定性，资金面评分仅基于已获取分项。"
                )
        return lines + [""]

    # ---------- 六、自选股监控（westock 免费源） ----------
    def _section_watchlist(self, watch_items: Optional[List[NewsItem]]) -> List[str]:
        if not watch_items:
            # 未配置 WATCHLIST：保留区块占位以维持编号连续，并给出启用指引
            return [
                "六、自选股监控",
                "  （未配置监控池：在技能目录 .env 中设置 WATCHLIST=sh600519,sz300750 后启用"
                " westock 技术指标/筹码/资金流）",
                "",
            ]
        lines = ["六、自选股监控"]
        for item in watch_items:
            m = item.metrics
            code = m.get("code", "")
            stock = m.get("stock") or code
            date = m.get("date") or "数据日未标注"
            head = f"  📌 {stock}（{code}）"
            if m.get("close") is not None:
                head += f" 收盘 {m['close']:.2f}（westock {date}）"
            lines.append(head)
            detail = []
            if m.get("main_net_yi") is not None:
                detail.append(f"当日主力 {m['main_net_yi']:+.2f} 亿")
            if m.get("main_net_5d_yi") is not None:
                detail.append(f"5日主力 {m['main_net_5d_yi']:+.2f} 亿")
            if m.get("main_net_20d_yi") is not None:
                detail.append(f"20日主力 {m['main_net_20d_yi']:+.2f} 亿")
            if m.get("ma_bull") is not None:
                detail.append("均线多头" if m["ma_bull"] else "均线未多头")
            if m.get("macd_golden") is not None:
                detail.append("MACD金叉" if m["macd_golden"] else "MACD未金叉")
            if m.get("rsi6") is not None:
                detail.append(f"RSI6 {m['rsi6']:.0f}")
            if m.get("chip_profit_rate") is not None:
                detail.append(f"获利盘 {m['chip_profit_rate']:.0f}%")
            if detail:
                lines.append("      " + "，".join(detail))
            if m.get("lhb_net_buy_yi") not in (None, 0):
                lines.append(f"      🐯 龙虎榜净买入 {m['lhb_net_buy_yi']:+.2f} 亿")
        return lines + [""]

    def _section_news(self, news: List[NewsItem], period_name: str) -> List[str]:
        lines = ["七、重点资讯（按重要性排序）"]
        rows = [n for n in news if n.kind == "news"]
        rows.sort(key=lambda n: (-n.importance, -abs(n.sentiment)))
        if not rows:
            lines.append("  （数据源暂不可用）")
            return lines + [""]
        for idx, item in enumerate(rows[:12], 1):
            stars = "★" * min(5, max(1, item.importance // 2))
            time_str = _format_pub_time(item.published_at)
            lines.append(f"  {idx:2d}. [{sentiment_icon(item.sentiment)} {label(item.sentiment)}] {item.title}")
            detail = f"      重要性 {item.importance}/10 {stars}　来源：{item.source} {time_str}"
            if item.url:
                detail += f"　{item.url}"
            lines.append(detail)
        return lines + [""]

    def _section_sectors(self, news: List[NewsItem], market_items: Optional[List[NewsItem]] = None) -> List[str]:
        lines = ["八、板块关联（消息面 × 实盘交叉验证）"]
        # 实盘板块涨幅索引：westock 板块榜名称 → 涨跌幅
        live_map: Dict[str, float] = {}
        for m in (market_items or []):
            if m.kind != "metric":
                continue
            for b in m.metrics.get("boards") or []:
                pct = b.get("change_pct")
                if b.get("name") and pct is not None:
                    live_map[b["name"]] = pct
        # 按板块累计净情感：同一板块的利好/利空相抵，避免重复出现在两侧
        # 阈值与新闻条目 labels/图标共用 SENTIMENT_THRESHOLD（±0.15），
        # 避免「标为中性⚪却仍归入利好板块」的口径分裂
        net: Dict[str, int] = {}
        for item in news:
            if item.kind != "news" or item.importance < 5:
                continue
            for sector in item.sectors:
                if item.sentiment >= SENTIMENT_THRESHOLD:
                    net[sector] = net.get(sector, 0) + item.importance
                elif item.sentiment <= -SENTIMENT_THRESHOLD:
                    net[sector] = net.get(sector, 0) - item.importance
        bull = {sector: v for sector, v in net.items() if v > 0}
        bear = {sector: -v for sector, v in net.items() if v < 0}

        def _with_live(name: str) -> str:
            """消息面板块命中实盘榜单时，标注真实涨幅（共振验证）。"""
            for live_name, pct in live_map.items():
                if live_name and (live_name in name or name in live_name):
                    return f"{name}〔实盘 {_pct(pct)}〕"
            return name

        bull_top = sorted(bull.items(), key=lambda kv: -kv[1])[:6]
        bear_top = sorted(bear.items(), key=lambda kv: -kv[1])[:6]
        lines.append("  🔴 利好板块：" + ("、".join(_with_live(s) for s, _ in bull_top) if bull_top else "暂无明显集中利好"))
        lines.append("  🟢 利空板块：" + ("、".join(_with_live(s) for s, _ in bear_top) if bear_top else "暂无明显集中利空"))
        if live_map:
            lines.append("  ℹ️ 〔实盘 ±%〕为 westock 板块榜真实涨跌幅：消息面与资金面共振的板块可信度更高。")
        return lines + [""]

    def _section_advice(self, verdict: Dict, period: str) -> List[str]:
        v = verdict["verdict"]
        impact = verdict["impact"]
        lines = ["九、操作建议（分风格）"]
        if v == "偏多":
            lines.append("  🐢 保守型：维持底仓，不追高；关注低位首板与业绩确定性方向。")
            lines.append("  🚶 稳健型：围绕利好板块主线做分歧低吸，仓位 5-7 成。")
            lines.append("  🚀 激进型：主打最强主线龙头，快进快出，严设止损。")
        elif v == "偏空":
            lines.append("  🐢 保守型：降低仓位，以观望为主，等待情绪冰点后的修复信号。")
            lines.append("  🚶 稳健型：控制仓位 3 成以内，只做防御或逆势板块。")
            lines.append("  🚀 激进型：减少出手，仅做超跌反弹或独立题材，T+0 思维。")
        else:
            lines.append("  🐢 保守型：持仓不动，等待方向明朗。")
            lines.append("  🚶 稳健型：半仓滚动，按板块轮动做差价。")
            lines.append("  🚀 激进型：只做当日最强题材，不恋战。")
        if impact == "高":
            lines.append("  ⚠️ 当前影响等级为「高」，重点资讯中可能存在改变市场节奏的事件，开盘前请逐条核实。")
        if period == "pre_market":
            lines.append("  📌 盘前提示：以上基于隔夜数据，9:15-9:25 竞价阶段请结合集合竞价强弱再确认。")
        elif period == "intraday":
            lines.append("  📌 盘中提示：A股涨跌分布与板块榜为盘中动态数据，情绪随指数波动易反复，请勿仅凭单一时点追涨杀跌。")
            lines.append("  ⏱️ 节奏提示：重点观察量能是否持续放大与领涨板块是否扩散，若冲高回落需及时降低预期。")
        elif period == "midday":
            lines.append("  📌 午盘提示：半日成交与涨跌分布反映上午情绪，午后开盘需关注量能能否延续及午后异动板块。")
            lines.append("  🔄 午后前瞻：结合上午主线强弱与资金流向，预判下午是延续还是切换，避免午后追高。")
        elif period == "after_market":
            lines.append("  📌 盘后提示：当日涨跌分布与板块榜已定格，重点复盘主线持续性与龙虎榜机构动向，为次日集合竞价做准备。")
            lines.append("  🗓️ 次日预判：结合隔夜外围（美股/期货）与晚间公告，预设次日高开/低开两种应对预案。")
        elif period == "weekend":
            lines.append("  📌 周末提示：数据截止周五收盘，重点梳理下周主线与潜在催化；周末消息面变化请在周一竞价重新确认。")
            lines.append("  🗓️ 下周预案：预设持仓止盈/止损位与关键事件日历，避免周一开盘临时决策。")
        elif period == "holiday":
            lines.append("  📌 节假日提示：数据截止节前最后交易日，休市期间外围市场照常波动，本简报不含假期增量信息。")
            lines.append("  🗓️ 节前持仓管理：控制总仓位、规避低流动性风险，重仓品种优先降低敞口。")
            lines.append("  🔭 节后首日观察：关注外围累计涨跌、开盘缺口方向与量能恢复，竞价确认后再行动。")
        return lines + [""]


def _avg(values: List[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _metric_date(item: NewsItem) -> str:
    """指标所属日期（缺省回退到发布时间），用于同一指标多日数据时取最新。"""
    return str(item.metrics.get("date") or item.published_at or "")


def _latest_metric_items(items: Optional[List[NewsItem]]) -> List[NewsItem]:
    """按指标名分组，仅保留日期最新的一条；展示与评分共用同一取数口径。

    采集器可能按时间正序返回多个交易日（如主力资金 klines 取最近 3 日），
    若直接去重取首条会展示最旧一天，而评分遍历取末条用最新一天，造成
    「报告展示旧值、定性用新值」的不一致。
    """
    latest: Dict[str, NewsItem] = {}
    order: List[str] = []
    for item in items or []:
        if item.kind != "metric":
            continue
        name = item.metrics.get("name")
        prev = latest.get(name)
        if prev is None:
            order.append(name)
            latest[name] = item
        elif _metric_date(item) >= _metric_date(prev):
            latest[name] = item
    return [latest[n] for n in order]


def _format_pub_time(published_at: str, now: Optional[datetime] = None) -> str:
    """资讯时间展示：当日只显示 HH:MM，跨日补全为 MM-DD HH:MM，避免旧闻被误读为当日消息。"""
    text = (published_at or "").strip()
    if len(text) < 16:
        return text
    try:
        dt = datetime.strptime(text[:16], "%Y-%m-%d %H:%M")
    except ValueError:
        return text[11:16]
    now = now or datetime.now()
    if dt.date() == now.date():
        return dt.strftime("%H:%M")
    if dt.year != now.year:
        return dt.strftime("%Y-%m-%d %H:%M")
    return dt.strftime("%m-%d %H:%M")


def _clip(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _pct(value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "--"
    return f"{value:+.2f}%"


def _trend_icon(value) -> str:
    """A 股习惯：涨红跌绿，平盘/缺失用白。"""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "⚪"
    if value > 0:
        return "🔴"
    if value < 0:
        return "🟢"
    return "⚪"


def _md_cell(value) -> str:
    """转义表格单元格中的竖线与换行，避免破坏 Markdown 表格结构。"""
    text = str(value if value is not None else "--")
    return re.sub(r"\s+", " ", text).replace("|", "\\|").strip()


class MarkdownReportGenerator(ReportGenerator):
    """Markdown 表格版简报：结论前置、数据表格化、资讯分层、时效标签化。

    数据口径完全复用父类（_verdict / _latest_metric_items 等），仅替换渲染层，
    因此与纯文本版共用同一套评分与标注逻辑，不产生第二套口径。
    """

    # 期货品种属性标签：帮助盘中快速判断驱动因子
    FUTURE_TAGS = {
        "富时A50期指": "外资定价",
        "纽约原油": "能源",
        "原油主连": "能源",
        "纽约黄金": "避险",
        "伦铜": "工业金属",
        "纽约白银": "贵金属",
        "铁矿石": "黑色系",
        "螺纹钢": "黑色系",
        "沪铜": "工业金属",
        "沪铝": "工业金属",
    }

    # 仓位参考区间（按市场定性映射，仅供参考，不替代父类文案）
    POSITION_HINT = {
        "偏多": ("3-5 成", "5-7 成", "7-9 成"),
        "偏空": ("0-2 成", "3 成以内", "3-5 成"),
        "震荡": ("3 成", "5 成", "5-7 成"),
    }

    def generate(self, all_data: Dict[str, List[NewsItem]], period: str = "pre_market") -> str:
        period_info = PERIOD_INFO.get(period, PERIOD_INFO["pre_market"])
        news = (all_data.get("财联社新闻") or []) + (all_data.get("宏观与国际") or [])
        analyze_items(news)
        verdict = self._verdict(all_data, news)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")

        lines = [
            f"# 📊 {period_info['name']}舆情简报 · {now}",
            "",
            f"> 🧭 分析重点：{period_info['focus']}",
            "",
            "---",
            "",
        ]
        lines.extend(self._md_verdict(verdict))
        lines.append("")
        lines.extend(self._md_us_market(all_data.get("美股行情")))
        lines.extend(self._md_futures(all_data.get("期货市场")))
        lines.extend(self._md_a_market(all_data.get("A股市场")))
        lines.extend(self._md_sector_heat(all_data.get("A股市场")))
        lines.extend(self._md_funds(all_data.get("资金面")))
        lines.extend(self._md_watchlist(all_data.get("自选股")))
        lines.extend(self._md_news(news))
        lines.extend(self._md_sectors(news, all_data.get("A股市场")))
        lines.extend(self._md_advice(verdict, period))

        data_summary = {k: len(v) for k, v in all_data.items()}
        lines += [
            "---",
            "",
            "> 📦 数据来源：" + "，".join(f"{k} {v} 条" for k, v in data_summary.items()),
            "> ⚠️ 以上内容由公开数据自动汇总生成，仅供参考，不构成投资建议。",
        ]
        return "\n".join(lines)

    # ---------- 市场定性 ----------
    def _md_verdict(self, verdict: Dict) -> List[str]:
        v = verdict["verdict"]
        mood = {"偏多": "乐观", "偏空": "谨慎", "震荡": "中性"}[v]
        c = verdict.get("components", {})
        dims = ("news", "market", "funds", "us", "futures")
        return [
            f"## 🎯 市场定性：{_VERDICT_ICON[v]} {v}",
            "",
            f"**情感分 {verdict['score']:+.2f}（{mood}）** · 影响等级 **{verdict['impact']}**",
            "",
            "| 新闻情感 | A股实盘 | 资金面 | 美股 | 期货 |",
            "|---:|---:|---:|---:|---:|",
            "| " + " | ".join(f"{c.get(k, 0):+.2f}" for k in dims) + " |",
        ]

    # ---------- 一、美股 ----------
    def _md_us_market(self, items: Optional[List[NewsItem]]) -> List[str]:
        lines = ["### 一、美股行情（隔夜）", ""]
        quotes = [i for i in (items or []) if i.kind == "quote"]
        if not quotes:
            return lines + ["（数据源暂不可用）", ""]
        lines += ["| 指数 | 收盘 | 涨跌 |", "|---|---:|---:|"]
        for q in quotes:
            pct = q.metrics.get("change_pct")
            lines.append(
                f"| {_md_cell(q.metrics.get('name'))} | {q.metrics.get('price', 0):.2f} "
                f"| {_trend_icon(pct)} {_pct(pct)} |"
            )
        return lines + [""]

    # ---------- 二、期货 ----------
    def _md_futures(self, items: Optional[List[NewsItem]]) -> List[str]:
        lines = ["### 二、期货市场", ""]
        quotes = [i for i in (items or []) if i.kind == "quote"]
        if not quotes:
            return lines + ["（数据源暂不可用）", ""]
        lines += ["| 品种 | 属性 | 最新 | 涨跌 |", "|---|---|---:|---:|"]
        for q in quotes:
            name = q.metrics.get("name") or ""
            pct = q.metrics.get("change_pct")
            lines.append(
                f"| {_md_cell(name)} | {self.FUTURE_TAGS.get(name, '--')} "
                f"| {q.metrics.get('price', 0):.2f} | {_trend_icon(pct)} {_pct(pct)} |"
            )
        return lines + ["", "> 注：A50 期指反映外资对 A 股的隔夜定价；铜、油代表全球需求与通胀预期。", ""]

    # ---------- 三、A 股概览 ----------
    def _md_a_market(self, items: Optional[List[NewsItem]]) -> List[str]:
        lines = ["### 三、A股市场概览", ""]
        metrics = [i for i in (items or []) if i.kind == "metric"]
        if not metrics:
            return lines + ["（数据源暂不可用，westock CLI 未安装或调用失败）", ""]
        by_name = {m.metrics.get("name"): m for m in metrics}

        dist = by_name.get("涨跌分布")
        if dist:
            d = dist.metrics
            ratio = d.get("up_ratio") or 50
            if ratio >= 60:
                effect = "✅ 强（普涨，可积极）"
            elif ratio <= 40:
                effect = "⚠️ 弱（亏钱效应，控仓）"
            else:
                effect = "⚪ 中性（分化，重个股）"
            amount = f"{d['amount_yi']:.0f} 亿" if d.get("amount_yi") is not None else "--"
            lines += [
                "| 上涨 | 下跌 | 涨停 | 跌停 | 上涨占比 | 两市成交额 | 赚钱效应 |",
                "|---:|---:|---:|---:|---:|---:|:---|",
                f"| {(d.get('up_count') or 0):.0f} | {(d.get('down_count') or 0):.0f} "
                f"| {(d.get('up_limit') or 0):.0f} | {(d.get('down_limit') or 0):.0f} "
                f"| {(d.get('up_ratio') or 0):.0f}% | {amount} | {effect} |",
                "",
                f"> 涨跌分布数据日期：{d.get('date') or '数据日未标注'}",
                "",
            ]

        idx = by_name.get("三大指数")
        if idx:
            lines += ["| 指数 | 收盘 | 涨跌 | 数据日期 |", "|---|---:|---:|---|"]
            for name, v in (idx.metrics.get("indices") or {}).items():
                pct = v.get("change_pct")
                lines.append(
                    f"| {_md_cell(name)} | {(v.get('close') or 0):.2f} "
                    f"| {_trend_icon(pct)} {_pct(pct)} "
                    f"| {_md_cell(idx.metrics.get('date') or '未标注')} |"
                )
            lines.append("")
        return lines

    # ---------- 四、板块热度 ----------
    def _md_sector_heat(self, items: Optional[List[NewsItem]]) -> List[str]:
        lines = ["### 四、板块热度（实盘验证）", ""]
        metrics = [i for i in (items or []) if i.kind == "metric"]
        by_name = {m.metrics.get("name"): m for m in metrics}
        has_content = False

        industry = by_name.get("行业涨幅榜")
        if industry:
            has_content = True
            date = industry.metrics.get("date") or "数据日未标注"
            lines += [
                f"**🔥 行业涨幅榜**（{date}）",
                "",
                "| 板块 | 涨幅 | 成交额 | 领涨股 |",
                "|---|---:|---:|---|",
            ]
            for b in (industry.metrics.get("boards") or [])[:6]:
                pct = b.get("change_pct")
                lines.append(
                    f"| {_md_cell(b['name'])} | {_trend_icon(pct)} {_pct(pct)} "
                    f"| {b.get('turnover_yi', 0):.0f} 亿 | {_md_cell(b.get('leader') or '--')} |"
                )
            lines.append("")

        concept = by_name.get("概念资金榜")
        if concept:
            has_content = True
            date = concept.metrics.get("date") or "数据日未标注"
            lines += [
                f"**💰 概念主力净流入榜**（{date}）",
                "",
                "| 概念 | 主力净流入 | 涨幅 |",
                "|---|---:|---:|",
            ]
            for b in (concept.metrics.get("boards") or [])[:6]:
                inflow = b.get("main_net_inflow") or 0
                pct = b.get("change_pct")
                lines.append(
                    f"| {_md_cell(b['name'])} | {_trend_icon(inflow)} {inflow / 1e4:+.1f} 亿 "
                    f"| {_trend_icon(pct)} {_pct(pct)} |"
                )
            lines.append("")

        lhb = by_name.get("龙虎榜")
        if lhb:
            has_content = True
            date = lhb.metrics.get("date") or "数据日未标注"
            lines += [
                f"**🐯 龙虎榜机构榜**（{date}）",
                "",
                "| 个股 | 代码 | 净买入 | 个股涨跌幅 | 上榜天数 |",
                "|---|---|---:|---:|---:|",
            ]
            for s in (lhb.metrics.get("stocks") or [])[:5]:
                lines.append(
                    f"| {_md_cell(s['name'])} | {_md_cell(s.get('code') or '--')} "
                    f"| {s.get('net_buy_yi', 0):+.2f} 亿 "
                    f"| {_pct(s.get('stock_change_pct'))} | {int(s.get('td_days') or 0)} |"
                )
            lines.append("")

        if not has_content:
            lines += ["（数据源暂不可用）", ""]
        return lines

    # ---------- 五、资金面 ----------
    def _md_funds(self, items: Optional[List[NewsItem]]) -> List[str]:
        lines = ["### 五、资金面", ""]
        latest = _latest_metric_items(items)
        if not latest:
            return lines + [
                "（数据源暂不可用）",
                "> ⚠️ 两市主力资金与两融数据本次均未获取到，资金面维度不参与市场定性加权。",
                "",
            ]
        lines += ["| 指标 | 数值摘要 | 数据日期 |", "|---|---|---|"]
        for item in latest:
            m = item.metrics
            summary = item.content or item.title
            lines.append(
                f"| {_md_cell(m.get('name'))} | {_md_cell(summary)} "
                f"| {_md_cell(m.get('date') or '未标注')} |"
            )
        present = {i.metrics.get("name") for i in latest}
        for metric_name, desc in (
            ("两市主力资金净流入", "两市主力资金净流入（东财日频接口）"),
            ("两融数据", "两融数据（东财数据中心）"),
        ):
            if metric_name not in present:
                lines.append(
                    f"| ⚠️ {desc} | 本次暂缺：采集失败或接口无返回，该分项未计入市场定性 | -- |"
                )
        return lines + [""]

    # ---------- 六、自选股 ----------
    def _md_watchlist(self, watch_items: Optional[List[NewsItem]]) -> List[str]:
        lines = ["### 六、自选股监控", ""]
        if not watch_items:
            return lines + [
                "> 未配置监控池：在技能目录 `.env` 中设置 "
                "`WATCHLIST=sh600519,sz300750` 后启用 westock 技术指标/筹码/资金流。",
                "",
            ]
        lines += [
            "| 个股 | 代码 | 收盘 | 当日主力 | 5日主力 | 20日主力 | 技术面 | 获利盘 |",
            "|---|---|---:|---:|---:|---:|---|---:|",
        ]
        for item in watch_items:
            m = item.metrics
            tech = []
            if m.get("ma_bull") is not None:
                tech.append("均线多头" if m["ma_bull"] else "均线未多头")
            if m.get("macd_golden") is not None:
                tech.append("MACD金叉" if m["macd_golden"] else "MACD未金叉")
            if m.get("rsi6") is not None:
                tech.append(f"RSI6 {m['rsi6']:.0f}")
            lines.append(
                f"| {_md_cell(m.get('stock') or m.get('code'))} | {_md_cell(m.get('code'))} "
                f"| {(m.get('close') or 0):.2f} "
                f"| {m.get('main_net_yi', 0):+.2f} 亿 | {m.get('main_net_5d_yi', 0):+.2f} 亿 "
                f"| {m.get('main_net_20d_yi', 0):+.2f} 亿 "
                f"| {_md_cell('、'.join(tech) or '--')} "
                f"| {(m.get('chip_profit_rate') or 0):.0f}% |"
            )
        return lines + [""]

    # ---------- 七、资讯分层 ----------
    def _md_news(self, news: List[NewsItem]) -> List[str]:
        lines = ["### 七、重点资讯（按重要性排序）", ""]
        rows = [n for n in news if n.kind == "news"]
        rows.sort(key=lambda n: (-n.importance, -abs(n.sentiment)))
        if not rows:
            return lines + ["（数据源暂不可用）", ""]

        header = ["| # | 方向 | 标题 | 重要性 | 时间 |", "|---:|:---:|---|---:|---|"]

        def _row(idx: int, item: NewsItem) -> str:
            stars = "★" * min(5, max(1, item.importance // 2))
            return (
                f"| {idx} | {sentiment_icon(item.sentiment)} {label(item.sentiment)} "
                f"| {_md_cell(item.title)} | {item.importance}/10 {stars} "
                f"| {_md_cell(_format_pub_time(item.published_at))} |"
            )

        top, rest = rows[:4], rows[4:12]
        lines += ["**🔥 高影响（前 4 条）**", ""] + header
        lines += [_row(i, item) for i, item in enumerate(top, 1)]
        lines.append("")
        if rest:
            lines += ["**其余资讯（标题速览）**", ""] + header
            lines += [_row(i, item) for i, item in enumerate(rest, 5)]
            lines.append("")
        # 链接全部保留（含速览区），避免分层展示造成溯源信息丢失
        links = [(i, item) for i, item in enumerate(rows[:12], 1) if item.url]
        if links:
            lines += ["**🔗 相关链接**", ""]
            lines += [f"- [{i}] {item.title} — {item.url}" for i, item in links]
            lines.append("")
        return lines

    # ---------- 八、板块关联 ----------
    def _md_sectors(self, news: List[NewsItem], market_items: Optional[List[NewsItem]] = None) -> List[str]:
        lines = ["### 八、板块关联（消息面 × 实盘交叉验证）", ""]
        live_map: Dict[str, float] = {}
        for m in (market_items or []):
            if m.kind != "metric":
                continue
            for b in m.metrics.get("boards") or []:
                pct = b.get("change_pct")
                if b.get("name") and pct is not None:
                    live_map[b["name"]] = pct
        net: Dict[str, int] = {}
        for item in news:
            if item.kind != "news" or item.importance < 5:
                continue
            for sector in item.sectors:
                if item.sentiment >= SENTIMENT_THRESHOLD:
                    net[sector] = net.get(sector, 0) + item.importance
                elif item.sentiment <= -SENTIMENT_THRESHOLD:
                    net[sector] = net.get(sector, 0) - item.importance
        bull = {s: v for s, v in net.items() if v > 0}
        bear = {s: -v for s, v in net.items() if v < 0}

        def _with_live(name: str) -> str:
            for live_name, pct in live_map.items():
                if live_name and (live_name in name or name in live_name):
                    return f"{name}〔实盘 {_pct(pct)}〕"
            return name

        bull_top = sorted(bull.items(), key=lambda kv: -kv[1])[:6]
        bear_top = sorted(bear.items(), key=lambda kv: -kv[1])[:6]
        lines += [
            "| 方向 | 板块 |",
            "|:---:|---|",
            f"| 🔴 利好 | {_md_cell('、'.join(_with_live(s) for s, _ in bull_top) or '暂无明显集中利好')} |",
            f"| 🟢 利空 | {_md_cell('、'.join(_with_live(s) for s, _ in bear_top) or '暂无明显集中利空')} |",
            "",
        ]
        if live_map:
            lines += ["> ℹ️ 〔实盘 ±%〕为 westock 板块榜真实涨跌幅：消息面与资金面共振的板块可信度更高。", ""]
        return lines

    # ---------- 九、操作建议 ----------
    def _md_advice(self, verdict: Dict, period: str) -> List[str]:
        # 复用父类文案逻辑，仅把纯文本行转成表格 + 引用块，避免策略口径漂移
        base = super()._section_advice(verdict, period)
        rows, notes = [], []
        for line in base[1:]:
            text = line.strip()
            if not text:
                continue
            if text.startswith(("🐢", "🚶", "🚀")) and "：" in text:
                style, detail = text.split("：", 1)
                rows.append((style, detail))
            else:
                notes.append(text)
        lines = ["### 九、操作建议（分风格）", "", "| 风格 | 建议 | 仓位参考 |", "|:---:|---|---|"]
        positions = self.POSITION_HINT.get(verdict["verdict"], ("--", "--", "--"))
        for (style, detail), hint in zip(rows, positions):
            lines.append(f"| {style} | {_md_cell(detail)} | {hint} |")
        lines.append("")
        lines += [f"> {note}" for note in notes]
        return lines + [""]
