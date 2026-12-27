# -*- coding: utf-8 -*-
"""分析模块：情感量化、重要性评估、板块关联。"""
from . import importance, sector, sentiment


def analyze(items: list) -> None:
    """对一批 NewsItem 就地填充 sentiment / importance / sectors / tags。"""
    sentiment.analyze(items)
    importance.analyze(items)
    sector.analyze(items)


__all__ = ["analyze", "sentiment", "importance", "sector"]
