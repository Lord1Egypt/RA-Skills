#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""证券之星资金筹码 Skill — 常量配置。"""

VERSION = "1.0.0"

# 页面与接口地址
BASE_URL = "https://quote.stockstar.com"
BILLBOARD_BASE = BASE_URL + "/BillBoard"
BLOCKTRADE_BASE = BASE_URL + "/BlockTrade"
FINANCING_BASE = BASE_URL + "/Financing"
QUOTEAPI_BASE = BASE_URL + "/quoteapi"
STOCK_INFO_BASE = "https://stock.quote.stockstar.com/info"

BILLBOARD_API_URL = QUOTEAPI_BASE + "/billboard_department/{tid}"
FINANCING_CHART_URL = QUOTEAPI_BASE + "/financing_chart/{market}/{start}/{fre}"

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

# 龙虎榜
BILLBOARD_MARKETS = {"sh": "沪市", "sz": "深市", "bjs": "北交所"}
BILLBOARD_MARKET_ORDER = ["sh", "sz", "bjs"]
BILLBOARD_MAX_HISTORY_PAGES = 20
BILLBOARD_INSTITUTION_KEYWORDS = ("机构专用",)
BILLBOARD_INSTITUTION_CODE = "jgmmtj"

# 大宗交易
BLOCKTRADE_PAGE_SIZE = 30
BLOCKTRADE_MAX_PAGES = 30

# 融资融券
FINANCING_MARKETS = {"all": "总计", "sh": "沪市", "sz": "深市", "bj": "北交所"}
FINANCING_MARKET_ORDER = ["sh", "sz", "bj", "all"]
FINANCING_PERIODS = ["1d", "3d", "5d", "10d"]
FINANCING_DETAIL_SORTS = {"net": "融资净买入", "rqye": "融券余额"}
FINANCING_CHART_MARKETS = {"all": 0, "sh": 1, "sz": 2}
FINANCING_CHART_FRE = 1
FINANCING_TREND_MAX_DAYS = 250
FINANCING_STOCK_DAYS = 20

# 输出提示
DISCLAIMER = "以上数据来自证券之星公开页面，仅为信息整理，不构成任何投资建议。"
DATA_NOTE = "页面展示值按亿/万四舍五入，数值为按单位换算的近似值；趋势接口为元/股精确值。"
