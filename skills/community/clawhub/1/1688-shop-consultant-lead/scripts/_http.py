#!/usr/bin/env python3
"""
通用 HTTP 客户端

职责：签名注入、自动重试、统一错误映射。
所有 capability 的 service 层通过 api_post() 调用 1688 API，
不再各自处理 HTTP / 重试 / 错误解析。
"""

import json
import os
import re
import time
import logging
from functools import wraps

try:
    import requests
except ImportError:  # 预发应用机/精简执行环境没有 requests，走标准库替身
    import _http_fallback as requests

from _auth import get_auth_headers
from _const import get_runtime_user_id
from _errors import AuthError, ParamError, RateLimitError, ServiceError

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger('1688_http')

BASE_URL = os.environ.get("SKILLS_GATEWAY_BASE_URL", "https://skills-gateway.1688.com")
MAX_RETRIES = 3
RETRY_DELAY_BASE = 1


# ── 重试 ─────────────────────────────────────────────────────────────────────

def _with_retry(max_retries: int = MAX_RETRIES):
    """仅重试 ConnectionError / Timeout，其余异常直接传播"""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exc = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except (requests.exceptions.ConnectionError,
                        requests.exceptions.Timeout) as e:
                    last_exc = e
                    delay = min(RETRY_DELAY_BASE * (2 ** attempt), 10)
                    logger.warning("网络异常(尝试%d/%d): %s, %ds后重试",
                                   attempt + 1, max_retries, e, delay)
                    if attempt < max_retries - 1:
                        time.sleep(delay)
            raise ServiceError(f"网络异常，已重试{max_retries}次: {last_exc}")
        return wrapper
    return decorator


# ── 错误映射 ──────────────────────────────────────────────────────────────────

def _handle_http_error(e: requests.exceptions.HTTPError):
    """HTTP 状态码 → SkillError"""
    status = e.response.status_code if e.response is not None else None
    if status == 401:
        raise AuthError("签名无效或已过期（401）")
    if status == 429:
        raise RateLimitError("请求被限流（429），请稍后重试")
    if status == 400:
        raise ParamError("请求参数不合法（400）")
    raise ServiceError(f"HTTP 错误 {status}")


def _handle_biz_error(result: dict):
    """业务错误（HTTP 200 但 success=false）→ SkillError"""
    msg_code = str(result.get("msgCode") or "")
    msg_info = result.get("msgInfo")
    code_match = re.search(r"\b(400|401|429|500)\b", msg_code)
    normalized = code_match.group(1) if code_match else ""

    if normalized == "401":
        raise AuthError("签名无效（401）")
    if normalized == "429":
        raise RateLimitError("请求被限流（429）")
    if normalized == "400":
        raise ParamError("请求参数不合法（400）")
    if normalized == "500":
        raise ServiceError("服务异常（500），请稍后重试")

    detail = msg_info or msg_code or "未知业务错误"
    raise ServiceError(str(detail))


# ── 公共请求 ──────────────────────────────────────────────────────────────────

@_with_retry()
def api_post(path: str, body: dict = None, timeout: int = 30) -> dict:
    """
    POST 请求 1688 API（自动签名 + 重试 + 错误映射）

    Args:
        path:    API 路径，如 /api/toolsCode/toolsVersion
        body:    请求体 dict（会 json.dumps）
        timeout: 超时秒数

    Returns:
        API 响应中的 data 字段（dict）

    Raises:
        AuthError / ParamError / RateLimitError / ServiceError
    """
    url = f"{BASE_URL}{path}"
    # __userId__ 由 AK 解析得到，供 BotToolService.invoke(userId, toolParam) 使用
    payload = {"__userId__": get_runtime_user_id()}
    if body:
        payload.update(body)
    body_str = json.dumps(payload, ensure_ascii=False)

    headers = get_auth_headers("POST", path, body_str)
    if not headers:
        raise AuthError("AK 未配置")

    try:
        resp = requests.post(url, headers=headers, data=body_str.encode("utf-8"), timeout=timeout)
        resp.raise_for_status()
    except requests.exceptions.HTTPError as e:
        _handle_http_error(e)

    result = resp.json()
    if result.get("success") is False:
        _handle_biz_error(result)

    data = result.get("data", {})
    if not isinstance(data, dict):
        raise ServiceError("API 返回结构异常（data 不是对象）")

    return data


# ── BotTool 信封解包 ─────────────────────────────────────────────────────────

def unwrap_tool_payload(response, tool_label: str = "工具") -> dict:
    """
    解包工具返回值，统一成业务 dict。

    兼容三种返回形态：
      1. BotTool 信封 {success, data, message}（seller-agent 的 BotToolService）
      2. 裸业务对象（brave-troops 的独立 HSF 接口直接返回 DTO）
      3. 裸 JSON 字符串（Java 侧 JSON.toJSONString(...)）
    """
    # 形态 1：只有同时带 success 与 data 才当信封处理，避免把业务 DTO 里的 data 字段误当信封。
    # 开店顾问接口的业务体自带 success 但没有 data 层（协议要求扁平平铺），必须落到形态 4。
    if isinstance(response, dict) and "success" in response and "data" in response:
        if response.get("success") is False:
            message = response.get("message") or "未知错误"
            raise ServiceError(f"{tool_label}执行失败：{message}")
        payload = response.get("data")
    else:
        payload = response

    # 形态 2 / 3：字符串逐层解 JSON（最多 3 层，防止自引用）
    for _ in range(3):
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
                continue
            except Exception:
                break
        break

    if isinstance(payload, dict):
        # 形态 4：业务体自带 success（开店顾问接口协议）。
        # 外层网关的 success 只代表链路通，业务成没成要看这一层，否则失败会被当成「商家什么都没有」。
        if payload.get("success") is False:
            code = payload.get("errorCode") or "BIZ_ERROR"
            detail = payload.get("errorMessage") or payload.get("message") or "业务处理失败"
            raise ServiceError(f"{tool_label}执行失败[{code}]：{detail}")
        return payload
    if isinstance(payload, list):
        return {"results": payload}
    if payload is None:
        return {}
    return {"value": payload}


def call_tool(tool_code: str, body: dict = None, tool_label: str = None,
              timeout: int = 30, version: str = "1.0.0") -> dict:
    """调用源舟工具并解包业务 data：call_tool('1688_free_workbench_context_get', {...})。"""
    response = api_post(f"/api/{tool_code}/{version}", body or {}, timeout=timeout)
    return unwrap_tool_payload(response, tool_label or tool_code)

