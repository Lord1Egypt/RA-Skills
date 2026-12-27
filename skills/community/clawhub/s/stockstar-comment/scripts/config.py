#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""证券之星千股千评 Skill — 常量配置。"""

VERSION = "1.0.0"

# 页面地址
BASE_URL = "https://quote.stockstar.com"
COMMENT_LIST_URL = BASE_URL + "/Comment/"
COMMENT_LIST_PAGE_URL = BASE_URL + "/Comment/1_0_{page}.html"
COMMENT_STOCK_URL = BASE_URL + "/Comment/Comment_{code}.html"
COMMENT_EVAL_URL = BASE_URL + "/Comment/Eval/{code}"

# 股票搜索建议接口（返回 GBK 编码的 JSON）
SUGGEST_URL = "https://q.ssajax.cn/info/handler/xsuggesthandler.ashx"

# 请求配置
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
TIMEOUT = 15
RETRIES = 2

# 列表页每页条数（页面固定 30 条/页）
PAGE_SIZE = 30

# 六维指标（顺序与页面雷达图一致）
DIMENSIONS = ["护城河", "成长性", "盈利能力", "财务健康", "安全边际", "股息率"]

# 市场标识
MARKET_LABELS = {"a": "A股", "hk": "港股"}

# 输出提示
DATA_NOTE = "千股千评页面未标注评级更新时间，评级与评语以页面当前展示为准。"
AI_DISCLAIMER_NOTE = "AI 估值分析由证券之星 AI 模型自动生成，可能存在不准确或滞后的信息，仅供学习参考，不构成投资建议。"
