#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公共工具：HTTP 请求、并发抓取、文本清理、数字解析、股票搜索与代码解析。"""

import gzip
import html as _html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from config import RETRIES, SUGGEST_URL, TIMEOUT, USER_AGENT


class StockStarError(Exception):
    """业务异常：异常消息可直接展示给用户。"""


class AmbiguousStockError(StockStarError):
    """名称匹配到多只股票，需要用户用代码确认。"""

    def __init__(self, message, candidates):
        super().__init__(message)
        self.candidates = candidates


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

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


def http_get_json(url, headers=None):
    text = http_get(url, headers=headers)
    try:
        return json.loads(text)
    except (ValueError, json.JSONDecodeError):
        raise StockStarError(f"接口返回格式异常：{url}")


def gather(tasks, max_workers=6):
    """并发执行 {key: 无参函数}，返回 {key: ("ok", 值) | ("error", 异常)}。"""
    if not tasks:
        return {}
    out = {}
    with ThreadPoolExecutor(max_workers=min(max_workers, len(tasks))) as pool:
        futures = {key: pool.submit(fn) for key, fn in tasks.items()}
        for key, fut in futures.items():
            try:
                out[key] = ("ok", fut.result())
            except Exception as exc:  # noqa: BLE001 每个任务独立失败
                out[key] = ("error", exc)
    return out


# ---------------------------------------------------------------------------
# 文本与数字
# ---------------------------------------------------------------------------

def strip_tags(text):
    """去掉 HTML 标签并还原实体，压缩空白。"""
    if not text:
        return ""
    text = re.sub(r"<script.*?</script>", "", text, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", "", text, flags=re.S | re.I)
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = _html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def parse_cn_number(text):
    """把“11466亿 / 5619万 / -3.31亿 / 0 / --”解析为以元（或股）为单位的数值；无效返回 None。"""
    if text is None:
        return None
    s = str(text).strip().replace(",", "").replace(" ", "").replace("+", "")
    if s in ("", "--", "-", "—"):
        return None
    m = re.match(r"^(-?\d+(?:\.\d+)?)(亿|万)?(%?)$", s)
    if not m:
        return None
    value = float(m.group(1))
    unit = m.group(2)
    if unit == "亿":
        value *= 1e8
    elif unit == "万":
        value *= 1e4
    return round(value, 2)  # 消除浮点噪声；百分数同样适用


def parse_plain_number(text):
    """解析普通数字（可带 +/-、千分位、%），无效返回 None。"""
    if text is None:
        return None
    s = str(text).strip().replace(",", "").replace("%", "").replace("+", "").replace(" ", "")
    if s in ("", "--", "-", "—"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def parse_pct(text):
    value = parse_plain_number(text)
    return value


def compact_to_date(compact):
    """20261224 → 2026-12-24；非法输入原样返回。"""
    s = str(compact or "")
    if re.fullmatch(r"\d{8}", s):
        return f"{s[0:4]}-{s[4:6]}-{s[6:8]}"
    return s


def normalize_date(value):
    """校验并返回 YYYY-MM-DD；None 返回 None。"""
    if value is None:
        return None
    s = str(value).strip()
    try:
        dt = datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        raise StockStarError(f"日期格式不正确：{value}（应为 YYYY-MM-DD，如 2026-12-24）")
    return dt.strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# 股票搜索与代码解析
# ---------------------------------------------------------------------------

def search_stock(keyword, limit=10):
    """按名称前缀/拼音/代码搜索（建议接口不支持中间子串匹配）。"""
    q = urllib.parse.quote(urllib.parse.quote((keyword or "").strip()))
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
        if sec_type == 700 or not re.fullmatch(r"\d{6}", code):
            continue  # 本技能仅覆盖沪深北 A 股/基金 6 位代码，不含港股
        if sec_type == 101:
            market, market_label = "a", "A股"
        else:
            market, market_label = "fund", (str(item[3]) if len(item) > 3 and item[3] else "基金/其他")
        candidates.append({
            "code": code,
            "name": name,
            "pinyin": str(item[2]) if len(item) > 2 else "",
            "market": market,
            "market_label": market_label,
        })
        if len(candidates) >= limit:
            break
    return candidates


def resolve_stock(value):
    """把 6 位代码或名称解析为 {"code","name","market","market_label"}；多匹配抛 AmbiguousStockError。"""
    raw = (value or "").strip()
    if not raw:
        raise StockStarError("请提供股票代码或名称。")
    if re.fullmatch(r"\d{6}", raw):
        return {"code": raw, "name": "", "market": "a", "market_label": "A股"}
    candidates = search_stock(raw)
    if not candidates:
        raise StockStarError(
            f"未找到与“{raw}”匹配的股票，请检查名称或改用 6 位代码查询"
            "（搜索按名称开头匹配，可尝试完整名称或拼音首字母）。"
        )
    exact = [c for c in candidates if c["name"] == raw]
    if len(exact) == 1:
        return exact[0]
    if len(candidates) == 1:
        return candidates[0]
    preview = "、".join(f"{c['name']}({c['code']})" for c in candidates[:5])
    raise AmbiguousStockError(f"找到多只匹配的股票：{preview}，请使用 6 位股票代码查询。", candidates)
