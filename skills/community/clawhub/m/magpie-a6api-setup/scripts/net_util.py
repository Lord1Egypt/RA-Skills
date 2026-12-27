# -*- coding: utf-8 -*-
"""magpie-a6api-setup 共用 HTTP 小工具（仅 Python 标准库）。

统一处理：User-Agent（可用环境变量 MAGPIE_SKILL_UA 覆盖）、超时、429/Retry-After 退避重试。
"""
import json
import os
import time
import urllib.error
import urllib.request

VERSION = "1.2.1"
DEFAULT_UA = "magpie-a6api-setup/" + VERSION
# 允许用环境变量覆盖请求头（某些出口网络会被默认 UA 拒绝）
USER_AGENT = os.environ.get("MAGPIE_SKILL_UA", DEFAULT_UA)


class HttpError(Exception):
    """HTTP 请求最终失败。status=0 表示网络层错误（连不上/超时）。"""

    def __init__(self, status, body=b"", message=""):
        super().__init__(message or ("HTTP %s" % status))
        self.status = status
        self.body = body
        self.message = message


def mask_key(key):
    """只显示打码后的 Key，绝不回显完整或部分 Key。"""
    if not key:
        return "(空)"
    return "sk-****"


def default_headers(api_key=None):
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    return headers


def _retry_after_seconds(value, attempt):
    """解析 Retry-After（秒数），缺省用指数退避，单次最多等 10 秒。"""
    wait = None
    if value:
        try:
            wait = int(str(value).strip())
        except ValueError:
            wait = None
    if wait is None:
        wait = 2 ** attempt
    return max(1, min(wait, 10))


def _request(method, url, data=None, headers=None, timeout=25, retries=2):
    last_status, last_body = 0, b""
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read(), dict(resp.headers)
        except urllib.error.HTTPError as exc:
            body = b""
            try:
                body = exc.read()
            except Exception:
                pass
            last_status, last_body = exc.code, body
            if exc.code == 429 and attempt < retries:
                wait = _retry_after_seconds(exc.headers.get("Retry-After") if exc.headers else None, attempt)
                print("  [限流 429] 等 %d 秒后重试（第 %d/%d 次）..." % (wait, attempt + 1, retries))
                time.sleep(wait)
                continue
            raise HttpError(exc.code, body, "HTTP %d" % exc.code)
        except urllib.error.URLError as exc:
            last_status, last_body = 0, b""
            if attempt < retries:
                time.sleep(1 + attempt)
                continue
            raise HttpError(0, b"", "网络错误：%s" % getattr(exc, "reason", exc))
        except Exception as exc:  # 超时等
            last_status, last_body = 0, b""
            if attempt < retries:
                time.sleep(1 + attempt)
                continue
            raise HttpError(0, b"", "请求失败：%s" % exc)
    raise HttpError(last_status, last_body, "HTTP %s" % last_status)


def http_get(url, headers=None, timeout=25, retries=2):
    """GET 请求（429 自动退避重试），返回 (status, body_bytes, headers)。失败抛 HttpError。"""
    return _request("GET", url, headers=headers, timeout=timeout, retries=retries)


def http_post_json(url, payload, headers=None, timeout=60, retries=1):
    """POST JSON 请求（429 自动退避重试），返回 (status, body_bytes, headers)。失败抛 HttpError。"""
    body = json.dumps(payload).encode("utf-8")
    h = dict(headers or {})
    h.setdefault("Content-Type", "application/json; charset=utf-8")
    return _request("POST", url, data=body, headers=h, timeout=timeout, retries=retries)


def parse_json(raw):
    """安全解析 JSON，失败返回 None。"""
    try:
        return json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        return None


def error_code(exc):
    return getattr(exc, "status", 0)
