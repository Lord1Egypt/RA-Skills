#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具模块：提供 HTTP 请求和输出格式化的通用函数。

包含：
- http_get: 发送 GET 请求，自动处理编码和错误
- normalize_stock_id: 股票代码转 stockid 格式（sh/sz/bj 前缀）
- output_json / output_error / output_text: 三种输出格式
"""

import json
import re
import sys
import urllib.error
import urllib.request

from config import TIMEOUT, MARKET_PREFIX


class FetchError(Exception):
    """网络请求失败（区别于“页面无数据”）。"""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def _build_request(url):
    return urllib.request.Request(url, headers={
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
    })


def _decode(content):
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("gbk", errors="replace")


def http_get(url, raise_on_error=True):
    """
    发送 HTTP GET 请求，返回响应文本。

    自动处理：
    - User-Agent 伪装成 Chrome 浏览器，避免被反爬
    - 响应编码自动探测（优先 utf-8，失败则回退 gbk）

    参数：
        url: 完整的请求 URL
        raise_on_error: True 时（默认）HTTP/网络异常直接输出 JSON 错误并退出进程；
                       False 时返回空字符串，由调用方决定错误处理策略

    返回：
        响应体的文本内容（str）；raise_on_error=False 且出错时返回 ""
    """
    req = _build_request(url)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return _decode(resp.read())
    except urllib.error.HTTPError as e:
        if raise_on_error:
            print(json.dumps({"error": f"HTTP error: {e.code} {e.reason}", "status": "failed"}))
            sys.exit(1)
        return ""
    except urllib.error.URLError as e:
        if raise_on_error:
            print(json.dumps({"error": f"Network error: {e.reason}", "status": "failed"}))
            sys.exit(1)
        return ""


def http_get_or_raise(url):
    """
    发送 HTTP GET 请求，失败时抛出 FetchError。

    与 http_get 不同：把“没有该页面 / 服务端异常 / 网络异常”显式暴露给调用方，
    避免和“页面存在但没有观点数据”混为一谈。

    参数：
        url: 完整的请求 URL

    返回：
        响应体的文本内容（str）

    异常：
        FetchError: HTTP 或网络错误
    """
    req = _build_request(url)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return _decode(resp.read())
    except urllib.error.HTTPError as e:
        raise FetchError(f"HTTP {e.code} {e.reason}", e.code) from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise FetchError(f"网络错误：{e}") from e


def normalize_stock_id(code):
    """
    将股票代码转换为 stockid 格式（如 sh600000、sz000001、bj920002）。

    规则：
    - 已有 sh/sz/bj 前缀 → 直接返回
    - 6 位纯数字 → 根据前两位自动补前缀（含北交所）
    - 其他格式 → 返回原值（由调用方处理）

    参数：
        code: 股票代码字符串

    返回：
        stockid 格式字符串（如 "sh600000"、"bj920002"）
    """
    code = code.strip()
    if re.match(r'^(sh|sz|bj)\d{6}$', code):
        return code
    if re.match(r'^\d{6}$', code):
        prefix = MARKET_PREFIX.get(code[:2], "")
        if prefix:
            return f"{prefix}{code}"
    return code


def output_json(data, status="success"):
    """以 JSON 格式输出到 stdout，供 AI agent 解析使用"""
    data = {**data, "status": status}
    print(json.dumps(data, ensure_ascii=False))


def output_error(message, error_type=None, hint=None):
    """以 JSON 格式输出错误信息（可选错误类型与可行动提示）"""
    data = {"error": message, "status": "failed"}
    if error_type:
        data["error_type"] = error_type
    if hint:
        data["hint"] = hint
    print(json.dumps(data, ensure_ascii=False))


def output_text(text):
    """以纯文本格式输出到 stdout，供人类直接阅读"""
    print(text)
