#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""页面抓取层：列表页、个股页、AI 估值分析页。"""

from config import (
    COMMENT_EVAL_URL,
    COMMENT_LIST_PAGE_URL,
    COMMENT_LIST_URL,
    COMMENT_STOCK_URL,
)
from utils import http_get


def list_url(page=1):
    if page <= 1:
        return COMMENT_LIST_URL
    return COMMENT_LIST_PAGE_URL.format(page=page)


def fetch_list(page=1):
    return http_get(list_url(page))


def fetch_stock(code):
    return http_get(COMMENT_STOCK_URL.format(code=code))


def fetch_eval(code):
    return http_get(COMMENT_EVAL_URL.format(code=code))
