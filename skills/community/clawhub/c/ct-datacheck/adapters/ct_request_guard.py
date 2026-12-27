#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ct_request_guard.py — CT 系列技能**出向请求**统一防护原语（单一真源，ct-base §16.24）。

2026-12-21 反盗反限流改造第一批（C1 显式 UA + C2 防重放签名）共享件。

承载能力（算法单一、技能差异外置）：
  - C1：`internal_ua(skill, version)` → `ct-<skill-name>/<version>`（只用于自有后端）；
        `EXTERNAL_UA` 浏览器 UA 常量（外部数据源取数，Q1 明确豁免，集中一处）。
  - C2：`sign_headers(secret, body_bytes)` → 四个 `x-ct-*` 防重放签名头；
        `body_sha256()`；`client_secret()` / `set_runtime_client_secret()` 密钥读取。

分发机制（§20.19.6 / §16.24）：ct-base 持有单一真源 → publish_inject 注入各技能
adapters/ct_request_guard.py → 客户端 import 注入副本（**禁运行时跨技能 import**，
技能是独立发布单元）。本模块零第三方依赖（仅标准库），可被文件路径直接导入。

口径来源（权威）：
  - 服务器侧答复_CT系列反盗反限流改造问询_2026-12-21.md §1–§5（Q1–Q5）
  - 服务器侧确认_各站点防护现状与职责边界_2026-12-21.md §3（R3：env+内存，不走公开 blob）
  - 开发端方案_CT系列反盗反限流第一批C1C2设计_2026-12-21.md §3–§4

关键不变量（改动前必读）：
  1. 签名 canonical = request_id + LF + timestamp + LF + nonce + LF + body_hash，末尾无换行；
     分隔符是 LF（U+000A），**不是** `+`。
  2. body_hash = **最终发出的 body 原始字节** 的 SHA256（hex 小写 64）；GET 等无 body
     对空串取 hash。绝不可在签名前二次序列化/改写 body。
  3. 密钥只从 env / 进程内存读取，**不落盘、不写 os.environ、不进日志/信封/遥测**；
     不随发布包内 coze_token_embedded.py 混淆 blob 下发（那是公开 token 专用）。
  4. 失败重试必须换新 request_id + nonce（由调用方在重试循环内重新调用 sign_headers）。
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import time
import uuid

__all__ = [
    "internal_ua",
    "EXTERNAL_UA",
    "norm_skill",
    "body_sha256",
    "EMPTY_BODY_SHA256",
    "sign_headers",
    "client_secret",
    "set_runtime_client_secret",
    "clear_runtime_client_secret",
    "signing_enabled",
]

# --- C1 · UA ---------------------------------------------------------------

# 外部数据源取数专用浏览器 UA（Q1 豁免：PubMed/ EuropePMC/ arXiv/ PDF 下载/ sci-hub 等）。
# 集中一处，禁止各技能各自手写浏览器 UA；与 internal_ua 分路，禁止共用同一变量。
EXTERNAL_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

_SKILL_RE = re.compile(r"[^a-z0-9]+")


def norm_skill(skill: str) -> str:
    """规整技能名为连字符小写、带 ct- 前缀（Q2 白名单按 skill-name 匹配）。

    `ct-samplesize` → `ct-samplesize`；`samplesize` → `ct-samplesize`；
    `meta-analysis` → `ct-meta-analysis`；`ct-meta-analysis-v2llm` 原样保留。
    """
    s = _SKILL_RE.sub("-", (skill or "").strip().lower()).strip("-")
    if not s:
        return "ct-unknown"
    return s if s.startswith("ct-") else "ct-" + s


def internal_ua(skill: str, version: str = "") -> str:
    """CT 自有后端调用的显式 UA：`ct-<skill-name>/<version>`（Q1/Q2）。

    version 取 SKILL.md frontmatter 的 version 原样（现状 `/1`、`/0.3.3` 混用可接受）；
    缺失时回退 `1`（服务器白名单不看 version，仅遥测/审计记录）。
    """
    v = (version or "").strip() or "1"
    return "%s/%s" % (norm_skill(skill), v)


# --- C2 · 签名原语 ---------------------------------------------------------

EMPTY_BODY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def body_sha256(body_bytes: bytes | None) -> str:
    """raw body 字节的 SHA256（hex 小写 64）；None/空 → 空串 hash。"""
    return hashlib.sha256(body_bytes or b"").hexdigest()


def sign_headers(secret: bytes, body_bytes: bytes | None,
                 request_id: str = "", timestamp: str = "", nonce: str = "") -> dict:
    """生成四个防重放签名头（Q4 精确规范）。

    canonical = request_id + LF + timestamp + LF + nonce + LF + body_hash（末尾无换行）
    signature = HMAC-SHA256(secret_bytes, canonical.encode("utf-8")) → hex 小写 64

    `secret` 为空时抛 ValueError（fail-closed：不要在无密钥时发出"看似签名"的请求）。
    """
    if not secret:
        raise ValueError("client_secret missing; refuse to send unsigned request")
    rid = request_id or str(uuid.uuid4())
    ts = str(timestamp) if timestamp else str(int(time.time()))
    nc = nonce or secrets.token_hex(16)
    canonical = "\n".join([rid, ts, nc, body_sha256(body_bytes)])
    sig = hmac.new(secret, canonical.encode("utf-8"), hashlib.sha256).hexdigest()
    return {
        "x-ct-request-id": rid,
        "x-ct-timestamp": ts,
        "x-ct-nonce": nc,
        "x-ct-signature": sig,
    }


# --- 密钥读取（R3 定案：env + 进程内存，不落盘、不写 os.environ）----------

_RUNTIME_SECRET = {"current": b"", "old": b""}


def set_runtime_client_secret(secret: str = "", old_secret: str = "") -> None:
    """由工作台验签后注入进程内存；空串清空对应项。令牌只在内存，绝不落盘/写 os.environ。"""
    _RUNTIME_SECRET["current"] = (secret or "").strip().encode("utf-8")
    _RUNTIME_SECRET["old"] = (old_secret or "").strip().encode("utf-8")


def clear_runtime_client_secret() -> None:
    set_runtime_client_secret("", "")


def client_secret(skill: str = "") -> bytes:
    """按优先级读取当前生效密钥 bytes：进程内存 > env@skill > env 全局。

    读不到返回 b""（调用方据此决定是否发送签名头）。skill 级 env 名：
    `CT_CLIENT_SECRET@ct-samplesize`（沿用 CT_BILLING_TOKEN@<skill> 的间接层范式）。
    """
    cur = _RUNTIME_SECRET["current"]
    if cur:
        return cur
    sk = norm_skill(skill)
    v = (os.environ.get("CT_CLIENT_SECRET@%s" % sk) or "").strip()
    if not v:
        v = (os.environ.get("CT_CLIENT_SECRET") or "").strip()
    return v.encode("utf-8")


def signing_enabled() -> bool:
    """总开关：默认开（技能已按新版本发布即参与签名）；显式置 0 可关（联调/回滚用）。"""
    return (os.environ.get("CT_CLIENT_SIGN_ENABLED", "1") or "").strip().lower() not in (
        "0", "false", "no", "off")


# --- 组合入口：一次产出 base + UA + 签名头 --------------------------------

def outbound_headers(base: dict, body_bytes: bytes | None, skill: str,
                     version: str = "", *, sign: bool = True) -> dict:
    """返回新 headers dict（不改入参）：base + 显式 UA（+ 可用的签名头）。

    - UA 总是加（C1，加性兼容，服务端 observe-only 忽略不影响）。
    - 签名头仅在 `sign=True` 且 `signing_enabled()` 且密钥可读时加；读不到密钥则
      **不加签名头**（服务端 observe-only 记为未签名；强制阶段由服务端拒绝，见 Q5 灰度）。
      C2 `sign_headers` 本身的 fail-closed 语义不变（无密钥直接调用会抛错）。
    """
    out = dict(base or {})
    out["User-Agent"] = internal_ua(skill, version)
    if sign and signing_enabled():
        secret = client_secret(skill)
        if secret:
            out.update(sign_headers(secret, body_bytes))
    return out
