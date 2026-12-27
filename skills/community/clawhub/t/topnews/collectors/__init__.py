# -*- coding: utf-8 -*-
"""数据采集模块。"""
from .base import BaseCollector, CollectResult, NewsItem
from .us_stock import USStockCollector
from .futures import FuturesCollector
from .cls_news import CLSNewsCollector
from .macro_news import MacroNewsCollector
from .capital_flow import CapitalFlowCollector
from .westock_market import WestockMarketCollector
from .westock_watch import WestockWatchlistCollector

__all__ = [
    "BaseCollector",
    "CollectResult",
    "NewsItem",
    "USStockCollector",
    "FuturesCollector",
    "CLSNewsCollector",
    "MacroNewsCollector",
    "CapitalFlowCollector",
    "WestockMarketCollector",
    "WestockWatchlistCollector",
]
