# -*- coding: utf-8 -*-
"""期货市场采集：新浪主源（外盘 hf_ / 国内 nf_）+ 东方财富主连合约备源。"""
from __future__ import annotations

import logging
from typing import List, Optional

from .base import BaseCollector, CollectResult, format_pct
from .us_stock import SINA_HEADERS, _to_float

logger = logging.getLogger(__name__)

# (新浪代码, 展示名称, 类型)  hf_ = 外盘期货, nf_ = 国内期货
SINA_FUTURES = [
    ("hf_CHA50CFD", "富时A50期指", "hf"),
    ("hf_CL", "纽约原油", "hf"),
    ("hf_GC", "纽约黄金", "hf"),
    ("hf_CAD", "伦铜", "hf"),
    ("hf_SI", "纽约白银", "hf"),
    ("nf_I0", "铁矿石", "nf"),
    ("nf_RB0", "螺纹钢", "nf"),
    ("nf_CU0", "沪铜", "nf"),
    ("nf_AL0", "沪铝", "nf"),
]

# 东方财富主连合约备源
EM_FUTURES = {
    "113.scm": "原油主连",
    "113.aum": "黄金主连",
    "113.cum": "沪铜主连",
    "113.alm": "沪铝主连",
    "114.im": "铁矿石主连",
    "114.rbm": "螺纹钢主连",
}


def _parse_hf(raw: str, name: str) -> Optional[dict]:
    # 当前价, 买价, 卖价, 最高, 最低, 时间, 昨结算, 开盘, ..., 日期, 名称
    parts = raw.split(",")
    if len(parts) < 14:
        return None
    price = _to_float(parts[0])
    prev_settle = _to_float(parts[7])
    if price is None or not prev_settle:
        return None
    change_pct = (price - prev_settle) / prev_settle * 100
    return {
        "name": name,
        "price": price,
        "change_pct": change_pct,
        "change": price - prev_settle,
        "high": _to_float(parts[4]),
        "low": _to_float(parts[5]),
        "trade_time": f"{parts[12]} {parts[6]}",
    }


def _parse_nf(raw: str, name: str) -> Optional[dict]:
    # 名称, 时间, 开盘, 最高, 最低, 昨收, 买价, 卖价, 最新价, 结算价, 昨结算, ...
    parts = raw.split(",")
    if len(parts) < 11:
        return None
    price = _to_float(parts[8])
    prev_settle = _to_float(parts[10])
    if price is None or not prev_settle:
        return None
    change_pct = (price - prev_settle) / prev_settle * 100
    return {
        "name": name,
        "price": price,
        "change_pct": change_pct,
        "change": price - prev_settle,
        "high": _to_float(parts[3]),
        "low": _to_float(parts[4]),
        "trade_time": parts[1],
    }


class FuturesCollector(BaseCollector):
    category = "期货市场"
    display_source = "新浪财经"

    async def collect(self) -> CollectResult:
        try:
            items = await self._from_sina()
            if items:
                return CollectResult(self.category, items)
        except Exception as exc:  # noqa: BLE001
            logger.warning("新浪期货采集失败，切换东财备源: %s", exc)

        try:
            items = await self._from_eastmoney()
        except Exception as exc:  # noqa: BLE001
            logger.error("东财期货采集失败: %s", exc)
            return CollectResult(self.category, [], ok=False, error=str(exc))
        return CollectResult(self.category, items)

    async def _from_sina(self) -> List:
        url = "https://hq.sinajs.cn/list=" + ",".join(code for code, _, _ in SINA_FUTURES)
        text = await self.fetch_text(url, headers=SINA_HEADERS, encoding="gbk")
        raw_map = {}
        for line in text.splitlines():
            idx = line.find('="')
            if idx <= 0:
                continue
            code = line[len("var hq_str_"):idx]
            raw_map[code] = line[idx + 2:].rstrip('";\r')

        items: List = []
        for code, name, kind in SINA_FUTURES:
            raw = raw_map.get(code, "")
            if not raw:
                continue
            metrics = _parse_hf(raw, name) if kind == "hf" else _parse_nf(raw, name)
            if not metrics:
                continue
            direction = "涨" if metrics["change_pct"] >= 0 else "跌"
            items.append(self.item(
                kind="quote",
                title=f"{name} {metrics['price']:.2f}（{format_pct(metrics['change_pct'])}）",
                content=f"{name}{direction} {format_pct(metrics['change_pct'])}，最高 {metrics['high']}，最低 {metrics['low']}",
                url="https://finance.sina.com.cn/futuremarket/",
                published_at=metrics["trade_time"],
                metrics=metrics,
            ))
        return items

    async def _from_eastmoney(self) -> List:
        url = (
            "https://push2.eastmoney.com/api/qt/ulist.np/get"
            "?fltt=2&invt=2&fields=f2,f3,f4,f12,f14&secids=" + ",".join(EM_FUTURES)
        )
        data = await self.fetch_json(url)
        rows = (data or {}).get("data", {}).get("diff") or []
        if isinstance(rows, dict):
            rows = list(rows.values())
        items: List = []
        for row in rows:
            key = f"{row.get('f13')}.{row.get('f12')}"
            name = EM_FUTURES.get(key, row.get("f14") or row.get("f12"))
            price = _to_float(row.get("f2"))
            change_pct = _to_float(row.get("f3"))
            if price is None:
                continue
            items.append(self.item(
                kind="quote",
                source="东方财富",
                title=f"{name} {price:.2f}（{format_pct(change_pct)}）",
                metrics={"name": name, "price": price, "change_pct": change_pct},
            ))
        return items
