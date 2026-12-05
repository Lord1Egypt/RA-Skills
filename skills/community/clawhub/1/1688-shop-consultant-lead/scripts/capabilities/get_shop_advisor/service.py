#!/usr/bin/env python3
"""专属开店顾问查询服务（源舟工具 get_shop_advisor）。"""

import json
import re
from typing import Any, Optional

from _errors import ServiceError
from _http import api_post

TOOL_CODE = "1688_free_workbench_get_shop_advisor"
TOOL_VERSION = "1.0.0"

DEFAULT_SERVICE_PHONE = "400-800-1688"
MAX_TEXT_LENGTH = 320
MAX_URL_LENGTH = 2048

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_MULTI_SPACE_RE = re.compile(r"\s+")
_CONTROL_CHAR_RE = re.compile(r"[\r\n\t\x00-\x1f\x7f]+")

_UNAVAILABLE_MSG = (
    "专属顾问信息查询暂时不可用，请勿编造顾问姓名、工号或联系方式，"
    "可引导商家拨打 1688 官方客服热线 400-800-1688 或通过工作台右侧「在线客服」或页面右下角悬浮「客服」入口咨询"
)


def _unwrap_json(value: Any, max_depth: int = 3) -> Any:
    current = value
    for _ in range(max_depth):
        if isinstance(current, str):
            stripped = current.strip()
            if not stripped:
                return current
            try:
                current = json.loads(stripped)
                continue
            except Exception:
                break
        break
    return current


def _strip_class_meta(node: Any) -> Any:
    if isinstance(node, dict):
        return {
            str(k): _strip_class_meta(v)
            for k, v in node.items()
            if str(k) != "class"
        }
    if isinstance(node, list):
        return [_strip_class_meta(item) for item in node]
    return node


def _resolve_bool(value: Any, fallback: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text == "true":
            return True
        if text == "false":
            return False
    return fallback


def _first_present(*candidates: Any) -> Any:
    for candidate in candidates:
        if candidate is not None and str(candidate).strip():
            return candidate
    return None


def clean_text(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    text = str(raw)
    if not text.strip():
        return None
    stripped = _HTML_TAG_RE.sub("", text)
    stripped = _MULTI_SPACE_RE.sub(" ", stripped).strip()
    if not stripped:
        return None
    if len(stripped) > MAX_TEXT_LENGTH:
        return stripped[:MAX_TEXT_LENGTH] + "..."
    return stripped


def clean_url(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    text = _CONTROL_CHAR_RE.sub("", str(raw)).strip()
    if not text or len(text) > MAX_URL_LENGTH:
        return None
    return text


def _extract_advisors(raw_data: Any) -> list:
    items = _unwrap_json(raw_data)
    if not isinstance(items, list) or not items:
        return []

    advisors = []
    for item in items:
        if not isinstance(item, dict):
            continue
        advisor_type = clean_text(item.get("conTypeLabel"))
        service_scope = clean_text(item.get("conTypeTip"))
        nick_name = clean_text(item.get("nickName"))
        dingtalk_id = clean_text(item.get("dingdingNum"))
        wangwang_id = clean_text(item.get("wangwangNum"))
        wechat_qr_url = clean_url(
            _first_present(item.get("WeChat"), item.get("weChat"), item.get("wechat"))
        )

        if not any((nick_name, dingtalk_id, wangwang_id, wechat_qr_url)):
            continue

        entry = {
            "advisorType": advisor_type if advisor_type else "专属顾问",
        }
        if service_scope:
            entry["serviceScope"] = service_scope
        if nick_name:
            entry["nickName"] = nick_name
        if dingtalk_id:
            entry["dingtalkId"] = dingtalk_id
        if wangwang_id:
            entry["wangwangId"] = wangwang_id
        if wechat_qr_url:
            entry["weChatQrCodeUrl"] = wechat_qr_url
        advisors.append(entry)

    return advisors


def normalize_advisor_response(raw_response: Any) -> dict:
    """将 WorkWidgetService 原始返回归一为与 GetShopAdvisorTool 等价的结构。"""
    payload = _strip_class_meta(_unwrap_json(raw_response))

    if isinstance(payload, dict) and payload.get("success") is False:
        raise ServiceError(_UNAVAILABLE_MSG)

    # 兼容外层包一层 {"data": {"success": ..., "data": [...], "servicePhone": ...}} 的网关形态
    if isinstance(payload, dict) and "data" in payload and "servicePhone" not in payload:
        inner = _strip_class_meta(_unwrap_json(payload.get("data")))
        if isinstance(inner, dict):
            if "success" not in inner and "success" in payload:
                merged = dict(inner)
                merged["success"] = payload.get("success")
                payload = merged
            else:
                payload = inner

    if not isinstance(payload, dict) or not payload:
        raise ServiceError(_UNAVAILABLE_MSG)

    raw_data = payload.get("data")
    if isinstance(raw_data, str):
        raw_data = _unwrap_json(raw_data)

    is_success = _resolve_bool(payload.get("success"), isinstance(raw_data, list))
    if not is_success:
        raise ServiceError(_UNAVAILABLE_MSG)

    advisors = _extract_advisors(raw_data)
    service_phone = clean_text(payload.get("servicePhone")) or DEFAULT_SERVICE_PHONE

    view = {
        "success": True,
        "hasAdvisor": bool(advisors),
        "advisorCount": len(advisors),
        "advisors": advisors,
        "servicePhone": service_phone,
    }
    if not advisors:
        view["dataStatus"] = "NO_DATA"
    return view


def get_shop_advisor(timeout: int = 30) -> dict:
    """查询当前登录商家已分配的专属开店顾问 / 服务小二信息。

    直接调用 api_post 而不走 _http.call_tool：WorkWidgetService 返回体同时含
    success 与 data，call_tool 的 BotTool 解包会把它误当信封并丢弃 servicePhone。
    """
    raw = api_post(f"/api/{TOOL_CODE}/{TOOL_VERSION}", {}, timeout=timeout)
    return normalize_advisor_response(raw)
