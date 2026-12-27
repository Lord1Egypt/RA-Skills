#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用工具：HTTP 请求、JSON 输出、文本处理、星级换算、股票搜索与代码解析。"""

import gzip
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from config import RETRIES, SUGGEST_URL, TIMEOUT, USER_AGENT


class StockStarError(Exception):
    """业务异常：异常消息可直接展示给用户。"""


class AmbiguousStockError(StockStarError):
    """名称匹配到多只股票，需要用户用代码确认。"""

    def __init__(self, message, candidates):
        super().__init__(message)
        self.candidates = candidates


def decode_bytes(content):
    """优先 UTF-8 解码，失败回退 GBK（搜索建议接口为 GBK）。"""
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("gbk", errors="replace")


def http_get(url, timeout=TIMEOUT, retries=RETRIES, headers=None, params=None):
    """GET 请求并返回文本；失败按 retries 重试，最终抛出 StockStarError。"""
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    hdrs = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip", "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    last_error = None
    for _ in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                content = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    content = gzip.decompress(content)
                return decode_bytes(content)
        except urllib.error.HTTPError as exc:
            last_error = exc
            if 400 <= exc.code < 500:
                break
        except Exception as exc:  # URLError / 超时 / 连接重置等
            last_error = exc
    raise StockStarError(f"请求证券之星失败，请稍后重试（{url}）：{last_error}")


def to_json(data):
    return json.dumps(data, ensure_ascii=False)


def strip_tags(html):
    """去掉 HTML 标签并还原实体，压缩空白。"""
    import html as _html

    text = re.sub(r"<script.*?</script>", "", html, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", "", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = _html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def stars_from_score(score):
    """把 0-5 的分数（0.5 步长）转成星级文本，如 2.5 → ★★½☆☆。"""
    if score is None:
        return ""
    full = int(score)
    half = 1 if (score - full) >= 0.5 else 0
    empty = max(0, 5 - full - half)
    return "★" * full + ("½" if half else "") + "☆" * empty


def rating_obj(score):
    return {"score": score, "stars": stars_from_score(score)}


def normalize_url(url):
    if url.startswith("//"):
        return "https:" + url
    if url.startswith("/"):
        return "https://quote.stockstar.com" + url
    return url


def search_stock(keyword, limit=10):
    """通过证券之星搜索建议接口按名称/拼音/代码模糊搜索股票（A 股 + 港股）。"""
    q = urllib.parse.quote(urllib.parse.quote(keyword.strip()))
    url = (
        SUGGEST_URL + "?q=" + q
        + "&type=101,102,103,104,105,106,107&n=result&ls=1,2,3,4&key=0&order=2&rows=10"
    )
    text = http_get(url)
    try:
        data = json.loads(text[text.index("{"):text.rindex("}") + 1])
    except (ValueError, json.JSONDecodeError):
        raise StockStarError("股票搜索接口返回格式异常，请稍后重试。")
    candidates = []
    for item in data.get("datas", []):
        if not isinstance(item, list) or len(item) < 2:
            continue
        code, name = str(item[0]), str(item[1])
        sec_type = item[5] if len(item) > 5 else None
        if sec_type == 700:
            market = "hk"
        elif sec_type == 101:
            market = "a"
        else:
            continue
        candidates.append({
            "code": code,
            "name": name,
            "pinyin": str(item[2]) if len(item) > 2 else "",
            "market": market,
            "market_label": "港股" if market == "hk" else "A股",
        })
        if len(candidates) >= limit:
            break
    return candidates


def resolve_stock(value, allow_hk=True):
    """把代码或名称解析为 {"code","name","market"}；多匹配抛 AmbiguousStockError。"""
    raw = (value or "").strip()
    if not raw:
        raise StockStarError("请提供股票代码或名称。")
    if re.fullmatch(r"\d{5,6}", raw):
        market = "hk" if len(raw) == 5 else "a"
        if market == "hk" and not allow_hk:
            raise StockStarError("仅支持 A 股 6 位代码。")
        return {"code": raw, "name": "", "market": market, "market_label": "港股" if market == "hk" else "A股"}
    candidates = search_stock(raw)
    if not allow_hk:
        candidates = [c for c in candidates if c["market"] == "a"]
    if not candidates:
        raise StockStarError(f"未找到与“{raw}”匹配的股票，请检查名称或改用代码查询。")
    exact = [c for c in candidates if c["name"] == raw]
    if len(exact) == 1:
        return exact[0]
    if len(candidates) == 1:
        return candidates[0]
    preview = "、".join(f"{c['name']}({c['code']})" for c in candidates[:5])
    raise AmbiguousStockError(f"找到多只匹配的股票：{preview}，请使用股票代码查询。", candidates)
