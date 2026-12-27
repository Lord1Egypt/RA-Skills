# -*- coding: utf-8 -*-
"""A 股市场微结构采集（westock CLI，免费，数据源：腾讯自选股）。

覆盖：
- 涨跌分布（涨/跌/平/涨停/跌停家数、上涨占比、两市成交额）
- 三大指数收盘统计（上证/深成/创业板）
- 板块行情榜（行业涨幅榜 + 概念主力净流入榜）
- 全市场龙虎榜（机构榜，仅盘后时段）

时效性：westock 各命令数据日期可能为 T 日或 T-1 日，
解析输出中的「数据日期」并写入 metrics，报告层强制标注。
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import List

from .base import BaseCollector, CollectResult
from .cli_runner import extract_data_date, parse_md_tables, resolve_cli, run_cli, to_float

logger = logging.getLogger(__name__)

# 盘后才采集龙虎榜的时段
AFTER_CLOSE_PERIODS = {"after_market", "weekend", "holiday"}


class WestockMarketCollector(BaseCollector):
    category = "A股市场"
    display_source = "腾讯自选股"

    def __init__(self, period: str = "auto", **kwargs):
        super().__init__(**kwargs)
        self.period = period

    @staticmethod
    def _date_label(date: str) -> str:
        """源未返回「数据日期」时，显式标注采集日，避免伪装成精确数据日。"""
        return date or f"数据日未标注，采集日 {datetime.now().strftime('%Y-%m-%d')}"

    async def collect(self) -> CollectResult:
        items: List = []
        errors: List[str] = []
        cli = resolve_cli("westock")
        if not cli:
            return CollectResult(
                self.category, [], ok=False,
                error="westock CLI 未安装（技能 @tencent-adm/westock-data 提供安装脚本）",
            )
        tasks = [
            ("涨跌分布", self._changedist(cli)),
            ("三大指数", self._index_trade(cli)),
            ("行业涨幅榜", self._sector_ranking(cli, kind="industry", sort_field="changePct")),
            ("概念资金榜", self._sector_ranking(cli, kind="concept", sort_field="mainNetInflow")),
        ]
        if self.period in AFTER_CLOSE_PERIODS:
            tasks.append(("龙虎榜", self._lhb(cli)))
        coros = [coro for _, coro in tasks]
        results = await __import__("asyncio").gather(*coros, return_exceptions=True)
        for (name, _), result in zip(tasks, results):
            if isinstance(result, Exception):
                errors.append(f"{name}: {result}")
                logger.warning("westock [%s] 采集失败: %s", name, result)
            elif result:
                items.append(result)
        return CollectResult(self.category, items, ok=bool(items), error="; ".join(errors))

    # ---------- 涨跌分布 ----------
    async def _changedist(self, cli: str):
        text = await run_cli([cli, "changedist"])
        date = self._date_label(extract_data_date(text))
        rows = parse_md_tables(text)
        if not rows:
            raise RuntimeError("涨跌分布返回空表格")
        row = rows[0]
        amount = self._parse_amount(text)
        raw_ratio = to_float(row.get("upRatio"))
        # 单位归一化：westock 的 upRatio 可能为 0-1 小数或 0-100 百分比，统一为百分比
        up_ratio = self._normalize_ratio(raw_ratio)
        metrics = {
            "name": "涨跌分布",
            "date": date,
            "up_count": to_float(row.get("upCount")),
            "down_count": to_float(row.get("downCount")),
            "flat_count": to_float(row.get("flatCount")),
            "up_limit": to_float(row.get("upLimitCount")),
            "down_limit": to_float(row.get("downLimitCount")),
            "up_ratio": up_ratio,
            "up_ratio_raw": raw_ratio,
            "amount_yi": amount,
        }
        up, down = metrics["up_count"] or 0, metrics["down_count"] or 0
        ratio = metrics["up_ratio"]
        title = f"涨跌分布（{date or '最新'}）：上涨 {up:.0f} 家 / 下跌 {down:.0f} 家，涨停 {metrics['up_limit'] or 0:.0f} 家，跌停 {metrics['down_limit'] or 0:.0f} 家"
        if ratio is not None:
            title += f"，上涨占比 {ratio:.0f}%"
        if amount is not None:
            title += f"，两市成交 {amount:.0f} 亿"
        return self.item(kind="metric", title=title, metrics=metrics)

    @staticmethod
    def _normalize_ratio(value):
        """上涨占比归一化到 0-100 百分比，容忍 westock 返回 0-1 小数或带上百分号的字符串。"""
        if value is None:
            return None
        try:
            v = float(value)
        except (TypeError, ValueError):
            return None
        # 0-1 视为小数比例 → 转百分比；已是 0-100 则保持不变
        return round(v * 100, 2) if 0 <= v <= 1 else round(v, 2)

    @staticmethod
    def _parse_amount(text: str):
        import re

        m = re.search(r"两市成交额[:：]\s*([\d.]+)\s*亿", text)
        return to_float(m.group(1)) if m else None

    # ---------- 三大指数 ----------
    async def _index_trade(self, cli: str):
        text = await run_cli([cli, "market-overview", "--type", "trade"])
        date = self._date_label(extract_data_date(text))
        rows = parse_md_tables(text)
        if not rows:
            raise RuntimeError("三大指数返回空表格")
        by_indicator: dict = {}
        for row in rows:
            by_indicator[row.get("indicator", "")] = row
        pct_row = by_indicator.get("涨跌幅", {})
        close_row = by_indicator.get("收盘", {})
        names = [k for k in pct_row.keys() if k != "indicator"]
        if not names:
            raise RuntimeError("三大指数列缺失")
        # 一个 item 聚合三大指数，metrics 存每只指数
        indices = {}
        for name in names:
            indices[name] = {
                "close": to_float(close_row.get(name)),
                "change_pct": to_float(pct_row.get(name)),
            }
        summary = "、".join(
            f"{n} {(indices[n]['close'] or 0):.2f}（{(indices[n]['change_pct'] or 0):+.2f}%）"
            for n in names
        )
        return self.item(
            kind="metric",
            title=f"A股三大指数（{date or '最新'}）：{summary}",
            metrics={"name": "三大指数", "date": date, "indices": indices},
        )

    # ---------- 板块行情榜 ----------
    async def _sector_ranking(self, cli: str, kind: str, sort_field: str):
        text = await run_cli(
            [cli, "sector", "ranking", "--kind", kind, "--type", sort_field, "--order", "desc"]
        )
        date = self._date_label(extract_data_date(text))
        rows = parse_md_tables(text)
        if not rows:
            raise RuntimeError(f"{kind} 板块榜返回空表格")
        boards = []
        for row in rows[:10]:
            boards.append({
                "name": row.get("name", ""),
                "change_pct": to_float(row.get("changePct")),
                "main_net_inflow": to_float(row.get("mainNetInflow")),  # 单位：万元
                "main_net_inflow_5d": to_float(row.get("mainNetInflow5d")),
                "turnover_yi": (to_float(row.get("turnover")) or 0) / 1e4,  # 万元 → 亿元
                "up_count": row.get("upCount", ""),
                "leader": row.get("leader", ""),
            })
        label = "行业涨幅榜" if kind == "industry" else "概念资金榜"
        sort_label = "涨跌幅" if sort_field == "changePct" else "主力净流入"
        top = "、".join(
            f"{b['name']} {(b['change_pct'] or 0):+.2f}%"
            if sort_field == "changePct"
            else f"{b['name']}（主力净流入 {(b['main_net_inflow'] or 0) / 1e4:+.1f} 亿）"
            for b in boards[:5]
        )
        return self.item(
            kind="metric",
            title=f"{label}（{date or '最新'}，按{sort_label}降序）：{top}",
            metrics={"name": label, "date": date, "kind": kind, "boards": boards},
        )

    # ---------- 全市场龙虎榜（机构榜） ----------
    async def _lhb(self, cli: str):
        text = await run_cli([cli, "lhb", "--type", "institution"])
        date = self._date_label(extract_data_date(text))
        rows = parse_md_tables(text)
        if not rows:
            raise RuntimeError("龙虎榜返回空表格")
        stocks = []
        seen = set()
        for row in rows:
            name = row.get("name", "")
            if not name or name in seen:
                continue
            seen.add(name)
            stocks.append({
                "code": row.get("code", ""),
                "name": name,
                "net_buy_yi": (to_float(row.get("netBuyAmt")) or 0) / 1e8,
                "stock_change_pct": to_float(row.get("instBuyRate")),
                "td_days": to_float(row.get("tdDays")),
            })
            if len(stocks) >= 8:
                break
        top = "、".join(f"{s['name']}（净买入 {s['net_buy_yi']:+.2f} 亿）" for s in stocks[:5])
        return self.item(
            kind="metric",
            title=f"龙虎榜机构榜（{date or '最新'}）：{top}",
            metrics={"name": "龙虎榜", "date": date, "stocks": stocks},
        )
