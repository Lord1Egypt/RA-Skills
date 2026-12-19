# -*- coding: utf-8 -*-
"""CT 双后端共享 P1 签名计费/身份令牌（ct-base §13.8/§13.9 · 2026-12-05）。

背景
----
§13.9 的「每用户」桶当前键源是服务端观测 IP，代理/VPN 轮换出口可绕过；
R 侧自 2026-11-17 有 L4 验签基础设施（默认关），PY 侧没有。本模块把签发 +
验签 + 身份抽取收敛为**唯一真源**，两侧注入同字节副本。

令牌格式（向后兼容 R 侧 L4 三段式）
----------------------------------
* 付费（三段，沿用旧格式）：`<account_id>.<exp_int>.<hmac_hex>`
  `hmac_hex = HMAC_SHA256(secret, "<account_id>:<exp_int>")`
* 免费但已签名（四段，2026-12-05 新增）：`<account_id>.<exp_int>.free.<hmac_hex>`
  `hmac_hex = HMAC_SHA256(secret, "<account_id>:<exp_int>:free")`
  `paid` 也可显式写成四段；三段式恒按 `paid` 解释，存量令牌零影响。

**关键语义（勿简化为「有签名=付费」）**
---------------------------------------
* `plan=paid`（含三段旧式）：付费，绕过全局/每用户匿名双层额度；
* `plan=free`：免费已签名用户——**仍受匿名双层额度约束**，但「每用户」桶改用
  `signed:<sha256(account_id)>`，跨 IP / 跨 PY-R 稳定，根治 IP 轮换绕过；
* 无令牌 / 无效签名 / 过期 / 错绑 account_id：按纯匿名，仍走 IP 桶。

两种模式
--------
1. **Legacy（默认，收费未启用）**：`CT_ANTISCRAPE_BILLING_VERIFY_ENABLED` 未开。
   `billing_token` / `account_id` 任一非空（strip 后）即视为付费，绕过匿名额度。
   与现网逐字一致，未升级客户端零影响。
2. **P1 验签（未来启用收费时）**：开关打开后按上述 plan 语义判定；开关打开但
   缺 `CT_ANTISCRAPE_BILLING_SECRET` → fail-closed：所有请求按纯匿名 IP 桶，
   并打显式告警，绝不退化成 legacy 绕过。

纪律：不记录、不回显令牌与密钥；落额度表的只有加盐后的身份哈希前缀。
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
import time
from typing import Any, Optional, Tuple

logger = logging.getLogger("ct-v2-billing")

_ENABLE_ENV = "CT_ANTISCRAPE_BILLING_VERIFY_ENABLED"
_SECRET_ENV = "CT_ANTISCRAPE_BILLING_SECRET"
_TTL_ENV = "CT_ANTISCRAPE_BILLING_TOKEN_TTL_SEC"

_warned_no_secret = False


def _env_bool(name: str, default: bool = False) -> bool:
    v = (os.environ.get(name) or "").strip().lower()
    if not v:
        return default
    return v in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    try:
        return int((os.environ.get(name) or "").strip() or default)
    except (TypeError, ValueError):
        return default


def verify_enabled() -> bool:
    """是否处于 P1 验签模式（开关维度；与密钥是否配置分开判断）。"""
    return _env_bool(_ENABLE_ENV, False)


def secret() -> str:
    return (os.environ.get(_SECRET_ENV) or "").strip()


def _active_secret() -> str:
    global _warned_no_secret
    s = secret()
    if verify_enabled() and not s and not _warned_no_secret:
        logger.warning(
            "[v2-billing] %s=1 但未配 %s；验签模式 fail-closed：所有请求按纯匿名计额度，"
            "绝不退化成 legacy 绕过。", _ENABLE_ENV, _SECRET_ENV)
        _warned_no_secret = True
    return s


def mint(account_id: str, *, plan: str = "paid", ttl_sec: Optional[int] = None,
         secret_value: Optional[str] = None, now: Optional[float] = None) -> str:
    """服务端/计费系统签发令牌。plan ∈ {paid, free}；仅可信侧调用。"""
    account = str(account_id or "").strip()
    if not account:
        raise ValueError("account_id 不能为空")
    plan = str(plan or "paid").strip().lower()
    if plan not in ("paid", "free", "exempt"):
        raise ValueError("plan 必须是 paid / free / exempt")
    sec = secret() if secret_value is None else str(secret_value or "").strip()
    if not sec:
        raise ValueError("签发需要 billing secret（env %s 或 secret_value）" % _SECRET_ENV)
    exp = int(now if now is not None else time.time()) + (
        _env_int(_TTL_ENV, 86400) if ttl_sec is None else int(ttl_sec)
    )
    if plan == "paid":
        # 三段式 = 存量 L4 格式，老客户端/老服务端也认
        msg = "%s:%d" % (account, exp)
        return "%s.%d.%s" % (account, exp, _sign(msg, sec))
    # free / exempt 均为四段：<acct>.<exp>.<plan>.<sig>，签名含 plan 防跨档篡改
    msg = "%s:%d:%s" % (account, exp, plan)
    return "%s.%d.%s.%s" % (account, exp, plan, _sign(msg, sec))


def _sign(msg: str, sec: str) -> str:
    return hmac.new(sec.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()


def claims(token: Any, *, account_id: Optional[str] = None,
           secret_value: Optional[str] = None, now: Optional[float] = None
           ) -> Optional[Tuple[str, str]]:
    """验签并返回 (account_id, plan)；无效返回 None。恒定时间比对。"""
    if not verify_enabled():
        return None
    sec = secret() if secret_value is None else str(secret_value or "").strip()
    if not sec:
        return None
    tok = str(token or "").strip()
    parts = tok.split(".")
    if len(parts) not in (3, 4):
        return None
    account, exp_s = parts[0], parts[1]
    if not account.strip():
        return None
    if account_id is not None and str(account_id or "").strip() != account:
        return None
    try:
        exp = int(exp_s)
    except (TypeError, ValueError):
        return None
    if exp <= int(now if now is not None else time.time()):
        return None
    if len(parts) == 3:
        plan = "paid"
        sig = parts[2]
        msg = "%s:%s" % (account, exp_s)
    else:
        plan = parts[2].strip().lower()
        if plan not in ("paid", "free", "exempt"):
            return None
        sig = parts[3]
        msg = "%s:%s:%s" % (account, exp_s, plan)
    if not hmac.compare_digest(_sign(msg, sec), sig):
        return None
    return account, plan


def verify(token: Any, *, account_id: Optional[str] = None,
           secret_value: Optional[str] = None, now: Optional[float] = None) -> bool:
    """仅判断签名是否有效（不看 plan）；兼容旧调用方。"""
    return claims(token, account_id=account_id, secret_value=secret_value, now=now) is not None


def fields(payload: Any, *, kind: str = "meta") -> Tuple[str, str]:
    """取 (account_id, billing_token)；PY 读 meta 内层，R 读拍平后顶层。"""
    if not isinstance(payload, dict):
        return "", ""
    if kind == "meta":
        meta = payload.get("meta")
        src = meta if isinstance(meta, dict) else {}
    elif kind == "flat":
        src = payload
    else:
        raise ValueError("kind 必须是 'meta' 或 'flat'")
    return str(src.get("account_id") or "").strip(), str(src.get("billing_token") or "").strip()


def is_paid(payload: Any, *, kind: str = "meta", now: Optional[float] = None) -> bool:
    """是否付费（绕过匿名额度）—— PY `is_anon` / R `_is_anon` 共用。"""
    account, token = fields(payload, kind=kind)
    if verify_enabled():
        _active_secret()
        c = claims(token, account_id=account or None, now=now)
        return bool(c and c[1] == "paid")
    # legacy：收费未启用，字段存在即绕过（§20.12 二选一）
    return bool(account or token)


def is_quota_exempt(payload: Any, *, kind: str = "meta", now: Optional[float] = None) -> bool:
    """是否**豁免匿名额度**（plan ∈ {paid, exempt}）。

    2026-12-11：与 `is_paid()` 刻意分离——`is_paid` 只表示「付费用户」，
    本函数表示「不受匿名额度约束」。`exempt`（内部测试机）免额度但**不是付费用户**，
    计费层调 `is_paid()` 时永远不会把它算进去。
    """
    account, token = fields(payload, kind=kind)
    if verify_enabled():
        _active_secret()
        c = claims(token, account_id=account or None, now=now)
        return bool(c and c[1] in ("paid", "exempt"))
    return bool(account or token)


def is_exempt(payload: Any, *, kind: str = "meta", now: Optional[float] = None) -> bool:
    """是否**完全豁免**（plan == "exempt"）：额度 + 限流 + L2 全免，保留并发。

    仅 P1 验签模式可判定——legacy 模式下无签名可验，恒返回 False，
    绝不因字段存在就放开限流（安全侧失效）。
    """
    if not verify_enabled():
        return False
    account, token = fields(payload, kind=kind)
    c = claims(token, account_id=account or None, now=now)
    return bool(c and c[1] == "exempt")


def is_anon(payload: Any, *, kind: str = "meta", now: Optional[float] = None) -> bool:
    """是否受匿名额度约束（对外语义不变：非豁免即匿名）。"""
    return not is_quota_exempt(payload, kind=kind, now=now)


def identity(payload: Any, src_ip: str, *, kind: str = "meta",
             now: Optional[float] = None) -> str:
    """匿名额度每用户身份键（带命名空间，与 IP 桶永不碰撞）。

    验签通过（paid / free 均可）→ `signed:<sha256(account_id)[:32]>`：
    free 用户因此跨 IP / 跨后端稳定，轮换出口不再绕过每用户额度；
    paid 用户虽绕过匿名额度，同一身份仍可用于计费层配额。
    其余 → `ip:<src_ip>`，沿用既有语义。
    """
    account, token = fields(payload, kind=kind)
    if verify_enabled():
        c = claims(token, account_id=account or None, now=now)
        if c:
            # 必须用**令牌内已验证的 account**：billing_token 单独携带（§20.12 二选一）
            # 时 payload.account_id 为空，若用空串哈希会让所有仅令牌用户共用同一身份桶。
            digest = hashlib.sha256(c[0].encode("utf-8")).hexdigest()[:32]
            return "signed:" + digest
    return "ip:" + str(src_ip or "")


def snapshot() -> dict:
    """只读配置快照（不回显密钥/令牌），供 health 与自检。"""
    return {
        "verify_enabled": verify_enabled(),
        "secret_configured": bool(secret()),
        "token_ttl_sec": _env_int(_TTL_ENV, 86400),
        "mode": "p1_verify" if verify_enabled() else "legacy_presence",
    }


__all__ = [
    "verify_enabled", "secret", "mint", "claims", "verify", "fields", "is_paid",
    "is_quota_exempt", "is_exempt", "is_anon", "identity", "snapshot",
]
