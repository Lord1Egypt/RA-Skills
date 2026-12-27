#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V2 付费账户验签 + 运行时身份注入 —— 全家族单一真源（2026-12-14）。

背景：12 个技能前端系统选项页都有付费账户卡（指向 /api/billing/verify），但只有
meta / ct-sas2r 的 server 实现了该端点并注入运行时身份；其余 10 个技能 server 里
billing 零命中，用户填账户点验证 → 404，业务 v2 调用永久匿名 → 429。

本模块把验签和注入抽象为**纯函数**，不依赖任何 HTTP 框架（FastAPI /
BaseHTTPRequestHandler / 自研 server 均可一行薄壳接入）：

    resp = handle_verify(body, v2shared_module)
    # body: {"billing": {"account_id", "billing_token"}}
    # v2shared_module: 该技能的 v2shared 副本（提供 set_runtime_billing）

设计纪律：
  - 验签复用 ct-base/adapters/v2_billing_shared.py 的 claims()（恒定时间比对、
    账号一致性、过期校验），绝不重造验签算法；
  - 注入复用技能 v2shared 的 set_runtime_billing()（仅内存、不落盘、不写 env）；
  - 恒返回 dict（业务失败非 HTTP 错误），不回显令牌明文；
  - 请求体无令牌时回落 server 进程 env（CT_BILLING_ACCOUNT / CT_BILLING_TOKEN）。
"""
from __future__ import annotations

import os
import sys
import time
from typing import Any, Dict, Optional

try:
    import v2_billing_shared as _billing
except ImportError:  # 分发时同目录必有；缺件 fail-closed
    _billing = None


def _empty(acct: Optional[str] = None, err: str = "") -> Dict[str, Any]:
    return {"ok": False, "error": err, "plan": None, "account_id": acct or None,
            "exp": None, "remaining_days": None}


def handle_verify(body: Any, v2shared_module: Any, *,
                  log_fn: Any = None) -> Dict[str, Any]:
    """验证付费令牌并在成功后注入进程内运行时身份。

    Args:
        body: 请求体 dict，形如 {"billing": {"account_id", "billing_token"}}
        v2shared_module: 该技能的共享件模块（含 set_runtime_billing）
        log_fn: 可选日志函数（签名同 print）；绝不接收令牌明文

    Returns:
        响应 dict：ok / account_id / plan / exp / remaining_days / error
    """
    bill = body.get("billing") if isinstance(body, dict) else None
    bill = bill if isinstance(bill, dict) else {}
    acct = str(bill.get("account_id") or "").strip()
    tok = str(bill.get("billing_token") or "").strip()
    if not (acct and tok):
        acct = acct or str(os.environ.get("CT_BILLING_ACCOUNT") or "").strip()
        tok = tok or str(os.environ.get("CT_BILLING_TOKEN") or "").strip()
    if not tok:
        return _empty(acct, "未配置令牌")
    if _billing is None:
        return _empty(acct, "验签模块不可用")

    claims = _billing.claims(tok, account_id=acct or None)
    if log_fn is not None:
        try:
            log_fn("[billing/verify] acct=%s verified=%s" % (
                (acct or "<empty>")[:60], bool(claims)))
        except Exception:  # noqa: BLE001
            pass
    if not claims:
        return _empty(acct, "令牌无效 / 过期 / 篡改")

    vacct, plan = claims
    # 注入运行时身份：本进程所有 v2 调用自动带上（仅内存、不落盘）
    if v2shared_module is not None:
        try:
            v2shared_module.set_runtime_billing(vacct, tok)
        except Exception as exc:  # noqa: BLE001
            if log_fn is not None:
                try:
                    log_fn("[billing/verify] runtime injection failed: %s"
                           % type(exc).__name__)
                except Exception:
                    pass
    # exp 从令牌第 2 段读取（claims 已验签且未过期，这里只做展示）
    try:
        exp = int(str(tok).split(".")[1])
    except (IndexError, TypeError, ValueError):
        exp = 0
    remaining = max(0, int((exp - time.time()) / 86400)) if exp else 0
    return {"ok": True, "account_id": vacct, "plan": plan,
            "exp": exp, "remaining_days": remaining, "error": None}


__all__ = ["handle_verify"]
