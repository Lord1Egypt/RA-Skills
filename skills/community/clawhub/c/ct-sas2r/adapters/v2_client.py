#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ct-sas2r · V2 后端统一客户端 thin wrapper（§13.2 · 2026-12-05）。

改前：本文件独立 264 行，自拼信封 / 自读 Authorization / 自做 /stream 回退，
      与 ct-base 共享层三处实现漂移；R 侧 result 解包也独立维护。
改后：协议逻辑全部在 _v2shared_ct_sas2r.py（ct-base/adapters/v2_client_shared.py
      母本副本），本文件只声明 5 行技能差异配置 + re-export，公开 API 逐字保持
      （health / run_envelope / run_envelope_stream / endpoint / available /
      _sanitize_feedback / V2BackendError / CONTRACT_VERSION / DEFAULT_ENDPOINT），
      workbench/server.py 与 adapters/backend_actions.py、coze_client.py 零改动。

注意 backend="r"：决定云端端点 /backend/r/run 与 token 环境变量 CT_R_BEARER_TOKEN；
default_endpoint 显式设为云端，保持改前「本机也默认走云端」行为（改成回环会静默变本地）。
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_HERE = _Path(__file__).resolve().parent
if str(_HERE) not in _sys.path:
    _sys.path.insert(0, str(_HERE))

import _v2shared_ct_sas2r as _shared  # noqa: E402 —— 同目录共享层副本

# ── 技能差异配置（§13.2：backend 决定端点族与 token env）──
CONFIG = _shared.V2ClientConfig(
    skill="ct-sas2r",
    env_name="CT_S2R_V2_ENDPOINT",   # 保留既有端点覆盖变量
    backend="r",                     # R 云端端点 + CT_R_BEARER_TOKEN
    op="analyze",
    timeout=1200,                    # 与 dialect_sas2r / R 后端 sas2r_llm 同步
    default_endpoint="https://ct.medstatstar.com/backend/r/run",  # 保持云端默认
)

_feedback_supported = None
_feedback_degraded_log = CONFIG.feedback_degraded_log

# ── re-export：公开符号与改前逐字一致 ──
V2BackendError = _shared.V2BackendError
CONTRACT_VERSION = _shared.CONTRACT_VERSION
DEFAULT_ENDPOINT = _shared.BACKEND_DEFAULTS["r"]["cloud_endpoint"]
CLOUD_ENDPOINT = _shared.CLOUD_ENDPOINT
BACKEND_DEFAULTS = _shared.BACKEND_DEFAULTS
BUILTIN_PUBLIC_ENDPOINTS = _shared.BUILTIN_PUBLIC_ENDPOINTS


def endpoint():
    return _shared.endpoint(CONFIG)


def health():
    return _shared.health(CONFIG)


def available():
    return _shared.available(CONFIG)


def billing_meta(account_id=None, billing_token=None):
    """构造 meta_extra：显式传入优先，缺省回落环境变量。

    2026-12-11 Web 端支持：前端在系统选项填的令牌随请求到这里，
    再经 meta_extra 注入信封；未填时回落 _shared.billing_identity()，
    后者读 CT_BILLING_ACCOUNT / CT_BILLING_TOKEN_ENV / CT_BILLING_TOKEN
    （旧名 CTSS_* 仍兼容）。密钥只经环境传入，不落盘。
    """
    out = {}
    if account_id:
        out["account_id"] = str(account_id).strip()
    if billing_token:
        out["billing_token"] = str(billing_token).strip()
    if not out:
        try:
            out = _shared.billing_identity()
        except Exception:  # noqa: BLE001 —— 老拷贝无此函数时不影响主流程
            out = {}
    return out


def negotiate():
    return _shared.negotiate(CONFIG)


def run_envelope(action, params, skill_version="", feedback=None, entry_point="workbench",
                 timeout_sec=None, meta_extra=None):
    global _feedback_supported
    out = _shared.run_envelope(CONFIG, action, params, skill_version, feedback, entry_point,
                               timeout_sec=timeout_sec, meta_extra=meta_extra)
    _feedback_supported = CONFIG.feedback_supported
    return out


def run_envelope_stream(action, params, skill_version="", feedback=None,
                        entry_point="workbench", on_delta=None, on_stage=None,
                        timeout_sec=None, meta_extra=None):
    global _feedback_supported
    out = _shared.run_envelope_stream(
        CONFIG, action, params, skill_version, feedback, entry_point, on_delta, on_stage,
        timeout_sec=timeout_sec, meta_extra=meta_extra)
    _feedback_supported = CONFIG.feedback_supported
    return out


def _sanitize_feedback(feedback):
    return _shared.sanitize_feedback(feedback)


__all__ = ["CONFIG", "V2BackendError", "CONTRACT_VERSION", "DEFAULT_ENDPOINT",
           "CLOUD_ENDPOINT", "BACKEND_DEFAULTS", "BUILTIN_PUBLIC_ENDPOINTS",
           "endpoint", "health", "available", "negotiate",
           "run_envelope", "run_envelope_stream", "_sanitize_feedback"]
