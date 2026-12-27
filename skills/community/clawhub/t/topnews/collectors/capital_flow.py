# -*- coding: utf-8 -*-
"""资金面采集：沪深两市主力资金净流入（东财日频）+ 全市场两融数据（东财数据中心）。

说明：北向资金自 2024-08 起不再盘中实时披露净流入，已移除该口径。
"""
from __future__ import annotations

import logging
from typing import List

from .base import BaseCollector, CollectResult, format_yi
from .us_stock import _to_float

logger = logging.getLogger(__name__)

FFLOW_URL = (
    "https://push2.eastmoney.com/api/qt/stock/fflow/kline/get"
    "?lmt=5&klt=101&secid=1.000001&secid2=0.399001"
    "&fields1=f1,f2,f3,f7&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65"
)
MARGIN_URL = (
    "https://datacenter-web.eastmoney.com/api/data/v1/get"
    "?reportName=RPTA_RZRQ_LSHJ&columns=ALL&source=WEB&client=WEB"
    "&sortColumns=dim_date&sortTypes=-1&pageNumber=1&pageSize=3"
)


class CapitalFlowCollector(BaseCollector):
    category = "资金面"
    display_source = "东方财富"

    async def collect(self) -> CollectResult:
        items: List = []
        errors: List[str] = []
        try:
            items.extend(await self._main_fund_flow())
        except Exception as exc:  # noqa: BLE001
            errors.append(f"主力资金: {exc}")
            logger.warning("主力资金采集失败: %s", exc)
        try:
            items.extend(await self._margin())
        except Exception as exc:  # noqa: BLE001
            errors.append(f"两融: {exc}")
            logger.warning("两融数据采集失败: %s", exc)
        return CollectResult(self.category, items, ok=bool(items), error="; ".join(errors))

    async def _main_fund_flow(self) -> List:
        data = await self.fetch_json(FFLOW_URL)
        klines = ((data or {}).get("data") or {}).get("klines") or []
        items: List = []
        # kline: 日期, 主力净流入, 小单, 中单, 大单, 超大单, 主力净占比, ...
        for line in klines[-3:]:
            parts = line.split(",")
            if len(parts) < 6:
                continue
            date = parts[0]
            main_net = _to_float(parts[1])
            super_net = _to_float(parts[5])
            main_pct = _to_float(parts[6]) if len(parts) > 6 else None
            if main_net is None:
                continue
            direction = "净流入" if main_net >= 0 else "净流出"
            items.append(self.item(
                kind="metric",
                title=f"两市主力资金{direction}（{date}）: {format_yi(main_net)}",
                content=f"{date} 沪深两市主力资金{direction} {format_yi(main_net)}，其中超大单 {format_yi(super_net)}",
                url="https://data.eastmoney.com/zjlx/dpzjlx.html",
                published_at=date,
                metrics={
                    "name": "两市主力资金净流入",
                    "date": date,
                    "main_net": main_net,
                    "super_net": super_net,
                    "main_pct": main_pct,
                },
            ))
        return items

    async def _margin(self) -> List:
        data = await self.fetch_json(MARGIN_URL)
        rows = ((data or {}).get("result") or {}).get("data") or []
        items: List = []
        if not rows:
            return items
        latest = rows[0]
        date = str(latest.get("DIM_DATE") or "")[:10]
        rzye = _to_float(latest.get("RZYE"))      # 融资余额
        rzjme = _to_float(latest.get("RZJME"))    # 融资净买入
        rzmre = _to_float(latest.get("RZMRE"))    # 融资买入额
        rqye = _to_float(latest.get("RQYE"))      # 融券余额
        items.append(self.item(
            kind="metric",
            title=f"两融余额（{date}）: 融资余额 {format_yi(rzye).replace('+', '')}，融资净买入 {format_yi(rzjme)}",
            content=(
                f"{date} 沪深两市融资余额 {format_yi(rzye).replace('+', '')}，"
                f"融资买入额 {format_yi(rzmre).replace('+', '')}，融资净买入 {format_yi(rzjme)}，融券余额 {format_yi(rqye).replace('+', '')}"
            ),
            url="https://data.eastmoney.com/rzrq/",
            published_at=date,
            metrics={
                "name": "两融数据",
                "date": date,
                "rzye": rzye,
                "rzjme": rzjme,
                "rzmre": rzmre,
                "rqye": rqye,
            },
        ))
        return items
