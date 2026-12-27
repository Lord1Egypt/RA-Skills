# -*- coding: utf-8 -*-
"""美股行情采集：新浪主源 + 东方财富备源。"""
from __future__ import annotations

import logging
import re
from typing import List, Optional

from .base import BaseCollector, CollectResult, format_pct

logger = logging.getLogger(__name__)

SINA_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
    "Referer": "https://finance.sina.com.cn",
    "Accept": "*/*",
}

# 新浪代码 → 展示名
SINA_SYMBOLS = {
    "gb_dji": "道琼斯",
    "gb_ixic": "纳斯达克",
    "gb_inx": "标普500",
}
# 东方财富 secid → 展示名（备源）
EM_SECIDS = {
    "100.DJIA": "道琼斯",
    "100.NDX": "纳斯达克",
    "100.SPX": "标普500",
}


def _to_float(text: str) -> Optional[float]:
    try:
        value = float(text)
        return None if value != value else value  # 过滤 NaN
    except (TypeError, ValueError):
        return None


class USStockCollector(BaseCollector):
    category = "美股行情"
    display_source = "新浪财经"

    async def collect(self) -> CollectResult:
        items: List = []
        try:
            items = await self._from_sina()
            if items:
                return CollectResult(self.category, items)
        except Exception as exc:  # noqa: BLE001
            logger.warning("新浪美股采集失败，切换东财备源: %s", exc)

        try:
            items = await self._from_eastmoney()
        except Exception as exc:  # noqa: BLE001
            logger.error("东财美股采集失败: %s", exc)
            return CollectResult(self.category, [], ok=False, error=str(exc))
        return CollectResult(self.category, items)

    async def _from_sina(self) -> List:
        url = "https://hq.sinajs.cn/list=" + ",".join(SINA_SYMBOLS)
        text = await self.fetch_text(url, headers=SINA_HEADERS, encoding="gbk")
        items: List = []
        for line in text.splitlines():
            match = re.match(r'var hq_str_(\w+)="(.*)";', line)
            if not match or not match.group(2):
                continue
            symbol, raw = match.groups()
            parts = raw.split(",")
            name = SINA_SYMBOLS.get(symbol, symbol)
            price = _to_float(parts[1])
            change_pct = _to_float(parts[2])
            change = _to_float(parts[4]) if len(parts) > 4 else None
            if price is None:
                continue
            trade_time = parts[3] if len(parts) > 3 else ""
            items.append(self.item(
                kind="quote",
                title=f"{name} {price:.2f}（{format_pct(change_pct)}）",
                content=f"{name}最新 {price:.2f}，涨跌 {format_pct(change_pct)}，行情时间 {trade_time}",
                url=f"https://finance.sina.com.cn/",
                published_at=trade_time,
                metrics={
                    "name": name,
                    "price": price,
                    "change_pct": change_pct,
                    "change": change,
                    "trade_time": trade_time,
                },
            ))
        return items

    async def _from_eastmoney(self) -> List:
        url = (
            "https://push2.eastmoney.com/api/qt/ulist.np/get"
            "?fltt=2&invt=2&fields=f2,f3,f4,f12,f14&secids=" + ",".join(EM_SECIDS)
        )
        data = await self.fetch_json(url)
        diff = (data or {}).get("data") or {}
        rows = diff.get("diff") or []
        if isinstance(rows, dict):
            rows = list(rows.values())
        items: List = []
        for row in rows:
            name = EM_SECIDS.get(row.get("f12"), row.get("f14") or row.get("f12"))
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
