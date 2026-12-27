# -*- coding: utf-8 -*-
"""简报生成器。"""
from .generator import MarkdownReportGenerator, PERIOD_INFO, ReportGenerator, detect_period

__all__ = ["ReportGenerator", "MarkdownReportGenerator", "detect_period", "PERIOD_INFO"]
