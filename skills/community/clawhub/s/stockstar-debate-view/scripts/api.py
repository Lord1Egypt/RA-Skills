#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API 调用层：封装所有对外的 HTTP 请求。

包含：
- fetch_debate_page: 获取多空观点页面的完整 HTML
- search_stock: 通过 suggest API 模糊搜索股票
"""

import json
import re
import urllib.parse

from config import BASE_URL
from utils import http_get, http_get_or_raise, normalize_stock_id


def fetch_debate_page(stock_code):
    """
    获取多空观点页面的完整 HTML。

    数据来源：
        GET {BASE_URL}/dkbl/{stockid}

    参数：
        stock_code: 股票代码（支持 600000 / sh600000 / 920002 / bj920002）

    返回：
        str: 页面完整 HTML 文本（交由 parser 解析）

    异常：
        FetchError: 页面不存在、服务端异常或网络异常
    """
    stockid = normalize_stock_id(stock_code)
    url = f"{BASE_URL}/dkbl/{stockid}"
    return http_get_or_raise(url)


def search_stock(keyword, retries=2):
    """
    通过 suggest API 搜索股票。

    此接口支持代码、中文全称、拼音缩写等多种输入，
    与前端 JS 使用相同的请求格式。

    注意：请求参数 q 需要经过双重 URL 编码

    参数：
        keyword: 用户输入的搜索词
        retries: 重试次数（默认 2）

    返回：
        list[dict]: 每项含 name, code, stockid, source；
                    所有重试均失败时返回空列表
    """
    q = keyword.strip()

    url = (
        "https://q.ssajax.cn/info/handler/xsuggesthandler.ashx?"
        f"q={urllib.parse.quote(urllib.parse.quote(q))}"
        "&type=101,102,103,104,105,106,107&n=result"
        "&ls=1,2,3,4&key=0&order=2&rows=10"
    )

    for attempt in range(retries):
        try:
            text = http_get(url, raise_on_error=False)
            if not text:
                continue
            data = json.loads(text[text.index("{"):text.rindex("}") + 1])
            candidates = []
            for item in data.get("datas", []):
                if len(item) >= 2:
                    code = item[0]
                    name = item[1]
                    # 只保留 A 股（6 位代码）
                    if re.match(r'^\d{6}$', code):
                        # 接口第 8 个字段是带市场前缀的 stockid，优先采用；
                        # 缺失时按本地规则补前缀（兼容北交所 92xxxx）。
                        raw_stockid = str(item[7]) if len(item) > 7 else ""
                        if re.match(r'^(sh|sz|bj)\d{6}$', raw_stockid):
                            stockid = raw_stockid
                        else:
                            stockid = normalize_stock_id(code)
                        candidates.append({
                            "name": name,
                            "code": code,
                            "stockid": stockid,
                            "source": "suggest"
                        })
            return candidates
        except Exception:
            if attempt == retries - 1:
                return []
    return []
