# -*- coding: utf-8 -*-
"""自选股监控采集（westock CLI，免费，P1）。

依据 .env 中的 WATCHLIST（逗号分隔的 westock 代码，如 sh600519,sz300750）：
- 个股资金流向（当日主力净流入、5/10/20 日累计）
- 筹码成本（获利比例、成本集中度）
- 技术指标（MA 排列、MACD、RSI）
- 个股龙虎榜（当日是否上榜，仅盘后时段）

未配置 WATCHLIST 时采集器直接返回空结果（ok=True，正常跳过）。
"""
from __future__ import annotations

import asyncio
import logging
from typing import List

from config import WATCHLIST

from .base import BaseCollector, CollectResult
from .cli_runner import parse_md_tables, resolve_cli, run_cli, to_float

logger = logging.getLogger(__name__)

AFTER_CLOSE_PERIODS = {"after_market", "weekend", "holiday"}


class WestockWatchlistCollector(BaseCollector):
    category = "自选股"
    display_source = "腾讯自选股"

    def __init__(self, period: str = "auto", watchlist: List[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.period = period
        self.watchlist = watchlist if watchlist is not None else WATCHLIST

    async def collect(self) -> CollectResult:
        items: List = []
        errors: List[str] = []
        if not self.watchlist:
            return CollectResult(self.category, items, ok=True)
        cli = resolve_cli("westock")
        if not cli:
            return CollectResult(self.category, items, ok=False, error="westock CLI 未安装")
        codes = ",".join(self.watchlist)
        tasks = [
            self._fund_flow(cli, codes),
            self._chip(cli, codes),
            self._technical(cli, codes),
        ]
        if self.period in AFTER_CLOSE_PERIODS:
            tasks.append(self._fund_lhb(cli, codes))
        results = await asyncio.gather(*tasks, return_exceptions=True)
        data = {}
        for name, result in zip(("flow", "chip", "tech", "lhb"), results):
            if isinstance(result, Exception):
                errors.append(f"{name}: {result}")
                logger.warning("westock watchlist [%s] 失败: %s", name, result)
            else:
                data[name] = result
        # 合并成每股一个 item
        names = {code: "" for code in self.watchlist}
        for row in data.get("flow", []):
            names[row.get("code", "")] = row.get("name", "")
        lhb_by_code = {r.get("code"): r for r in data.get("lhb", [])}
        for code in self.watchlist:
            flow = next((r for r in data.get("flow", []) if r.get("code") == code), {})
            chip = next((r for r in data.get("chip", []) if r.get("code") == code), {})
            tech = next((r for r in data.get("tech", []) if r.get("code") == code), {})
            name = names.get(code) or chip.get("name") or code
            metrics = self._build_metrics(code, name, flow, chip, tech, lhb_by_code.get(code))
            if not metrics:
                continue
            items.append(self.item(
                kind="metric",
                title=self._summarize(metrics),
                metrics=metrics,
            ))
        return CollectResult(self.category, items, ok=bool(items), error="; ".join(errors))

    # ---------- 原始表 ----------
    async def _fund_flow(self, cli: str, codes: str):
        text = await run_cli([cli, "fund", "flow", codes])
        return parse_md_tables(text)

    async def _chip(self, cli: str, codes: str):
        text = await run_cli([cli, "chip", codes])
        return parse_md_tables(text)

    async def _technical(self, cli: str, codes: str):
        text = await run_cli([cli, "technical", codes])
        return parse_md_tables(text)

    async def _fund_lhb(self, cli: str, codes: str):
        text = await run_cli([cli, "fund", "lhb", codes])
        return parse_md_tables(text)

    # ---------- 组装 ----------
    @staticmethod
    def _build_metrics(code, name, flow, chip, tech, lhb):
        if not (flow or chip or tech):
            return None
        m = {"name": "自选股", "code": code, "stock": name}
        if flow:
            m.update({
                "close": to_float(flow.get("ClosePrice")),
                "date": flow.get("EndDate", ""),
                "main_net_yi": (to_float(flow.get("MainNetFlow")) or 0) / 1e8,
                "main_net_5d_yi": (to_float(flow.get("MainNetFlow5D")) or 0) / 1e8,
                "main_net_20d_yi": (to_float(flow.get("MainNetFlow20D")) or 0) / 1e8,
                "inflow_rank": to_float(flow.get("MainInflowRank")),
            })
        if chip:
            m.update({
                "chip_date": chip.get("date", ""),
                "chip_profit_rate": to_float(chip.get("chipProfitRate")),
                "chip_avg_cost": to_float(chip.get("chipAvgCost")),
                "chip_concentration_90": to_float(chip.get("chipConcentration90")),
            })
        if tech:
            ma5, ma10, ma20 = to_float(tech.get("MA_5")), to_float(tech.get("MA_10")), to_float(tech.get("MA_20"))
            dif, dea = to_float(tech.get("DIF")), to_float(tech.get("DEA"))
            m.update({
                "tech_date": tech.get("date", ""),
                "ma5": ma5, "ma10": ma10, "ma20": ma20,
                "ma_bull": bool(ma5 and ma10 and ma20 and ma5 > ma10 > ma20),
                "macd_golden": bool(dif is not None and dea is not None and dif > dea),
                "macd_hist": to_float(tech.get("MACD")),
                "rsi6": to_float(tech.get("RSI_6")),
                "rsi12": to_float(tech.get("RSI_12")),
            })
        if lhb:
            m["lhb_date"] = lhb.get("date", "") or lhb.get("tradeDate", "")
            m["lhb_net_buy_yi"] = (to_float(lhb.get("netBuyAmt")) or 0) / 1e8
        return m

    @staticmethod
    def _summarize(m):
        name = m.get("stock") or m.get("code")
        parts = [name]
        if m.get("close") is not None:
            parts.append(f"收盘 {m['close']:.2f}")
        if m.get("main_net_yi") is not None:
            parts.append(f"当日主力 {m['main_net_yi']:+.2f} 亿")
        if m.get("ma_bull") is not None:
            parts.append("均线多头" if m["ma_bull"] else "均线未多头")
        if m.get("macd_golden") is not None:
            parts.append("MACD金叉" if m["macd_golden"] else "MACD未金叉")
        if m.get("chip_profit_rate") is not None:
            parts.append(f"获利盘 {m['chip_profit_rate']:.0f}%")
        if m.get("lhb_net_buy_yi") is not None and m.get("lhb_net_buy_yi") != 0:
            parts.append(f"龙虎榜净买 {m['lhb_net_buy_yi']:+.2f} 亿")
        return "（自选股）" + "，".join(str(p) for p in parts)
