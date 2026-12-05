#!/usr/bin/env python3
"""
开店顾问技能全局常量
"""

import base64
import os
import re
from pathlib import Path
from typing import Optional

# Skill 版本
SKILL_VERSION = "1.0.0"

# ── OpenClaw 配置文件路径──────────────────────────────────────────────────────
# 优先读取 OPENCLAW_CONFIG_DIR 环境变量，默认 ~/.openclaw
OPENCLAW_CONFIG_PATH: Path = Path(
    os.environ.get("OPENCLAW_CONFIG_DIR", Path.home() / ".openclaw")
) / "openclaw.json"


def _get_ak_raw_from_config() -> Optional[str]:
    """从 OpenClaw 配置读取 AK（与 _auth.py 保持同一入口名 1688-shopkeeper）。"""
    if not OPENCLAW_CONFIG_PATH.exists():
        return None
    try:
        import json

        with open(OPENCLAW_CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
        skill = config.get("skills", {}).get("entries", {}).get("1688-shopkeeper", {})
        ak = skill.get("apiKey") or skill.get("env", {}).get("ALI_1688_AK", "")
        return ak if ak else None
    except Exception:
        return None


def _decode_ak(raw_input: str) -> Optional[str]:
    """
    解码 AK，返回 access_key_id 部分。

    AK 规则：优先 base64 url-safe 解码；解码后前 32 位为 secret，
    32 位之后为 access_key_id。
    """
    if not raw_input:
        return None
    try:
        decoded = base64.urlsafe_b64decode(raw_input).decode("utf-8")
        if decoded:
            raw_input = decoded
    except Exception:
        pass

    if len(raw_input) < 32:
        return None
    return raw_input[32:] or None


def _extract_user_id_from_ak_id(ak_id: str) -> Optional[int]:
    """从 access_key_id 中提取数字 userId：取最长连续数字串。"""
    if not ak_id:
        return None
    matches = re.findall(r"\d+", ak_id)
    if not matches:
        return None
    try:
        return int(max(matches, key=len))
    except (TypeError, ValueError):
        return None


def get_runtime_user_id() -> int:
    """
    读取运行时商家 userId（网关 __userId__ 入参）。

    解析顺序（前者命中即返回）：
      1. 环境变量 USER_ID / X_USER_ID（显式覆盖，便于本地调试）
      2. ALI_1688_AK 解码后的 access_key_id 中的数字段
      3. 0（占位，调用方可据此判断未配置）
    """
    raw_uid = os.environ.get("USER_ID") or os.environ.get("X_USER_ID")
    if raw_uid:
        try:
            return int(raw_uid)
        except (TypeError, ValueError):
            pass

    ak_raw = os.environ.get("ALI_1688_AK") or _get_ak_raw_from_config()
    if ak_raw:
        ak_id = _decode_ak(ak_raw)
        uid = _extract_user_id_from_ak_id(ak_id) if ak_id else None
        if uid:
            return uid

    return 0