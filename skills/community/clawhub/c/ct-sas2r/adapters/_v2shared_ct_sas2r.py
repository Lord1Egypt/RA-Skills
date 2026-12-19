#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CT 系列 V2 后端共享客户端（改造2 · 2026-12-02）。

目的：把散落在 6 份 workbench/v2_client.py 的协议逻辑收敛为单一实现，
技能侧只留「skill / env / timeout」三行配置 + thin wrapper。与 coze_r_gateway
母本机制一致：改协议只改这一份，所有技能自动同步。

契约（零兼容层，与 ct-base streaming_output_spec 一致）：
  * 信封顶层恰好 v/skill/op/meta/body 五键；
  * meta.query_origin = sha256:<64hex>（反盗调）；
  * body = {"action": str, "params": obj}；
  * dialect A 双层 data：resp["data"]["data"] 才是旧引擎结果；
  * /run 与 /stream 最终业务载荷逐字一致；
  * feedback 白名单 4 键，E_V2_LEGACY_FIELD 时降级重试不丢主业务。

B 档边界：只连回环或作者公共后端白名单，绝不外传数据到不可控第三方。
零第三方依赖（仅标准库），可被各技能以文件路径直接导入。
"""
from __future__ import annotations

import hashlib
import json
import os
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Optional

CONTRACT_VERSION = 2
CLOUD_ENDPOINT = "https://ct.medstatstar.com/backend/py/run"
# §13 统一后台接入：按 backend 派生云端端点与 token 环境变量名。
# 默认 python 保持既有值不变，已上线 6 个 wrapper 零改动。
BACKEND_DEFAULTS = {
    "python": {"cloud_endpoint": CLOUD_ENDPOINT, "token_env": "CT_PY_BEARER_TOKEN"},
    "r": {"cloud_endpoint": "https://ct.medstatstar.com/backend/r/run",
          "token_env": "CT_R_BEARER_TOKEN"},
}
BUILTIN_PUBLIC_ENDPOINTS = frozenset({v["cloud_endpoint"] for v in BACKEND_DEFAULTS.values()})
# 2026-12-13 瞬时故障重试：后端限流/网关抖动返回 429/5xx 时，单次失败不应让
# 上层算子（去重 / 引文核验 / 检索）直接降级为空结果。全部 op 均为幂等计算，
# 重试安全。429 优先读 Retry-After，否则按 1s / 3s 退避；上限 30s、最多 2 次。
RETRY_STATUS = frozenset({429, 500, 502, 503, 504})
MAX_RETRIES = 2
RETRY_BACKOFF = (1.0, 3.0)


def retry_wait(err, attempt: int) -> float:
    """按 Retry-After（若给）或固定退避表计算等待秒数。"""
    sec = 0.0
    try:
        sec = float((err.headers or {}).get("Retry-After") or 0)
    except (TypeError, ValueError, AttributeError):
        sec = 0.0
    if sec <= 0:
        sec = RETRY_BACKOFF[min(attempt, len(RETRY_BACKOFF) - 1)]
    return min(sec, 30.0)


def is_retryable(err) -> bool:
    """HTTPError 且状态码属于瞬时故障集合。"""
    return isinstance(err, urllib.error.HTTPError) and err.code in RETRY_STATUS
FEEDBACK_KEYS = frozenset({"rating", "action", "result_hash", "ts"})
# 2026-12-08 P0-2：允许技能侧显式透传的治理字段（与后端 META_FIELDS 对齐）。
# 只收治理/溯源字段，绝不收凭据（api_key 只能走 meta.llm_config 由后端专用处理）。
GOVERNANCE_META_KEYS = frozenset({
    "request_id", "call_seq", "log_mode", "call_type", "is_qa",
    "account_id", "billing_token",
    # 2026-12-13：用户自行配置的数据源 key（ENV 名 → 值），仅随 search 请求上送，
    # 后端按源优先级覆盖服务端 env。凭据只在内存态，绝不落盘 / 不写日志 / 不回显。
    "source_keys",
})

# 2026-12-11：用户计费身份（决策：令牌**不分技能**，一处配置全技能生效）。
# 设计对齐 user_llm.config_from_env（§23.8.7 R16.10）：
#   * 与 backend 派生的 Bearer token 刻意分开——
#       CT_PY/R_BEARER_TOKEN   -> HTTP Authorization（客户端准入凭证）
#       CT_BILLING_*           -> 信封 meta（用户身份/计费凭证）
#   * **密钥不落盘**：只读进程环境，不读/不写任何配置文件（无 billing.dat）。
#     这是 §29.13「密钥不落盘」在无前端场景下的等价形态。
#   * 间接层：CT_BILLING_TOKEN_ENV 只放「存放令牌的变量名」，令牌本体在用户
#     自己命名的变量里，避免令牌进 shell history / 配置脚本。
BILLING_ACCOUNT_ENV = "CT_BILLING_ACCOUNT"
BILLING_TOKEN_ENV = "CT_BILLING_TOKEN"
BILLING_TOKEN_INDIRECT_ENV = "CT_BILLING_TOKEN_ENV"
# 旧名兼容（samplesize 早期实现用过 CTSS_*，读取时回退）
_BILLING_ACCOUNT_LEGACY = ("CTSS_ACCOUNT_ID",)
_BILLING_TOKEN_LEGACY = ("CTSS_BILLING_TOKEN",)

# 2026-12-14：进程内运行时 billing 身份（仅内存、不落盘、不写 os.environ）。
# 工作台系统选项页提交的账户验签成功后由 server 调 set_runtime_billing() 注入，
# 供本进程所有 v2 调用（analyze/search/batch）自动带上——修复「页面填了账户但
# 业务调用仍匿名 → 429」。这是全家族单一真源，经 publish_inject 分发到各技能。
_RUNTIME_BILLING: Dict[str, str] = {}


def set_runtime_billing(account_id: str = "", billing_token: str = "") -> None:
    """设置进程内 billing 身份；空串清空对应项。令牌只在内存，绝不落盘。"""
    global _RUNTIME_BILLING
    _RUNTIME_BILLING = {
        "account_id": (account_id or "").strip(),
        "billing_token": (billing_token or "").strip(),
    }


def runtime_billing() -> Dict[str, str]:
    """返回进程内 billing 身份的副本（不暴露内部字典引用）。"""
    return dict(_RUNTIME_BILLING)


def _billing_env_get(name: str, skill: str = "") -> str:
    """读环境变量：技能级 `NAME@<skill>` 优先，其次全局 `NAME`。"""
    sk = (skill or "").strip()
    if sk:
        v = (os.environ.get("%s@%s" % (name, sk)) or "").strip()
        if v:
            return v
    return (os.environ.get(name) or "").strip()


def billing_identity(skill: str = "") -> Dict[str, str]:
    """从环境变量组装用户计费身份。**只读环境，绝不读写磁盘。**

    识别的变量（技能级加 `@<skill>` 后缀可单技能覆盖）：
      CT_BILLING_ACCOUNT      账号 id（如 filesrv-test）
      CT_BILLING_TOKEN_ENV    **推荐**：指向「存放令牌的那个环境变量名」
      CT_BILLING_TOKEN        便捷写法：直接给令牌（会留在 shell history，不推荐）
      CTSS_ACCOUNT_ID / CTSS_BILLING_TOKEN   旧名回退（向后兼容）

    未配置 → 返回 {}，行为与改动前逐字一致（全部走免费路径）。
    令牌明文不打印、不落盘、不进日志。
    """
    # 运行时身份（工作台页面提交并验签通过）优先于环境变量——它是用户当前会话
    # 明确配置的账户，比进程启动时的静态 env 更贴近用户意图。
    _rt = runtime_billing()
    acct = _rt.get("account_id", "")
    if not acct:
        acct = _billing_env_get(BILLING_ACCOUNT_ENV, skill)
    if not acct:
        for lg in _BILLING_ACCOUNT_LEGACY:
            acct = _billing_env_get(lg, skill)
            if acct:
                break

    tok = _rt.get("billing_token", "")
    indirect = "" if tok else _billing_env_get(BILLING_TOKEN_INDIRECT_ENV, skill)
    if indirect:
        # 间接层：环境里只出现「变量名」，令牌本体在用户自己命名的变量中
        tok = (os.environ.get(indirect) or "").strip()
    if not tok:
        tok = _billing_env_get(BILLING_TOKEN_ENV, skill)
    if not tok:
        for lg in _BILLING_TOKEN_LEGACY:
            tok = _billing_env_get(lg, skill)
            if tok:
                break

    out: Dict[str, str] = {}
    if acct:
        out["account_id"] = acct
    if tok:
        out["billing_token"] = tok
    return out


def describe_billing_contract() -> str:
    """人类可读的配置说明（供 SKILL.md 直接引用，避免两处措辞漂移）。"""
    return (
        "设置你的付费账户（技能端无系统选项页时用环境变量；密钥不落盘）：\n"
        "  CT_BILLING_ACCOUNT     账号 id，如 filesrv-test\n"
        "  CT_BILLING_TOKEN_ENV   存放令牌的环境变量名（推荐），或直接用 CT_BILLING_TOKEN\n"
        "账号与令牌齐备才生效；缺任一项则按免费额度处理。\n"
        "令牌等同凭据：不要写进配置文件、不要提交到仓库、不要留在 shell history。"
    )


class V2BackendError(RuntimeError):
    def __init__(self, message: str, error_code: str = ""):
        super().__init__(message)
        self.error_code = error_code


class V2ClientConfig:
    """技能差异的全部配置——新增技能只需在 wrapper 里写这 4 行。"""

    def __init__(self, skill: str, *, env_name: str, op: str = "analyze",
                 timeout: int = 60, default_endpoint: str = "http://127.0.0.1:18770/run",
                 cloud_endpoint: str = "", public_endpoints=None, backend: str = "python",
                 token_env: str = ""):
        backend = str(backend or "python").lower()
        if backend not in BACKEND_DEFAULTS:
            raise V2BackendError("unknown backend: %s" % backend, "E_V2_BACKEND")
        defaults = BACKEND_DEFAULTS[backend]
        self.backend = backend
        self.token_env = token_env or defaults["token_env"]
        self.skill = skill
        self.env_name = env_name
        self.op = op
        self.timeout = timeout
        self.default_endpoint = default_endpoint
        self.cloud_endpoint = cloud_endpoint or defaults["cloud_endpoint"]
        self.public_endpoints = frozenset(
            BUILTIN_PUBLIC_ENDPOINTS | {self.cloud_endpoint} | set(public_endpoints or ()))
        # 运行态协商（首带 feedback 试探，确认不支持后不再注入）
        self.feedback_supported: Optional[bool] = None
        self.feedback_degraded_log: list = []


def endpoint(cfg: V2ClientConfig) -> str:
    explicit = os.environ.get(cfg.env_name, "").strip()
    if explicit:
        return explicit
    # 云端（PORT 注入）→ 作者公共后端；本地 → 默认回环端点
    return cfg.cloud_endpoint if os.environ.get("PORT") else cfg.default_endpoint


def _loopback_only(cfg: V2ClientConfig, ep: str) -> None:
    u = urllib.parse.urlparse(ep)
    if u.scheme not in ("http", "https"):
        raise V2BackendError("v2 endpoint must be http(s)", "E_LOCAL_ENDPOINT")
    if ep.rstrip("/") in {e.rstrip("/") for e in cfg.public_endpoints}:
        return
    host = (u.hostname or "").lower()
    try:
        ip = socket.gethostbyname(host) if host else ""
    except OSError:
        ip = ""
    if host not in ("127.0.0.1", "localhost", "::1") and not ip.startswith("127."):
        raise V2BackendError("v2 endpoint must be loopback or author-public", "E_LOCAL_ENDPOINT")


def _query_origin() -> str:
    return "sha256:" + hashlib.sha256(socket.gethostname().encode("utf-8")).hexdigest()


def _stream_url(ep: str) -> str:
    u = urllib.parse.urlsplit(ep)
    path = u.path.rstrip("/")
    path = path[:-4] + "/stream" if path.endswith("/run") else path + "/stream"
    return urllib.parse.urlunsplit((u.scheme, u.netloc, path, "", ""))


def _health_url(ep: str) -> str:
    p = urllib.parse.urlsplit(ep)
    path = p.path.rstrip("/")
    path = (path[:-4] if path.endswith("/run") else path) + "/health"
    return urllib.parse.urlunsplit((p.scheme, p.netloc, path, "", ""))


def sanitize_feedback(feedback: Any) -> Dict[str, Any]:
    if not isinstance(feedback, dict):
        return {}
    out = {k: v for k, v in feedback.items() if k in FEEDBACK_KEYS}
    if out.get("rating") not in ("good", "poor"):
        return {}
    return out


def _build_envelope(cfg: V2ClientConfig, action: str, params: Dict[str, Any],
                    skill_version: str, feedback: Any, entry_point: str,
                    meta_extra: Dict[str, Any] | None = None) -> Dict[str, Any]:
    meta: Dict[str, Any] = {"query_origin": _query_origin(), "entry_point": entry_point}
    if skill_version:
        meta["skill_version"] = skill_version
    fb = sanitize_feedback(feedback)
    if fb and cfg.feedback_supported is not False:
        meta["feedback"] = fb
    # 2026-12-11：先注入统一的用户计费身份（env 一处配置，所有技能自动带上）。
    # 顺序在 meta_extra 之前 —— 技能显式传的同名键仍可覆盖，向后兼容。
    for _k, _v in billing_identity().items():
        meta[_k] = _v
    # P0-2：技能侧治理字段白名单透传；默认 None 时行为逐字不变。
    if isinstance(meta_extra, dict):
        for k, v in meta_extra.items():
            if k in GOVERNANCE_META_KEYS and v not in (None, ""):
                meta[k] = v
    return {"v": CONTRACT_VERSION, "skill": cfg.skill, "op": cfg.op,
            "meta": meta, "body": {"action": action, "params": params}}


def _headers(cfg: Optional[V2ClientConfig] = None) -> Dict[str, str]:
    headers = {"Content-Type": "application/json"}
    # §13.2：token 环境变量名按 backend 派生；缺省仍为 CT_PY_BEARER_TOKEN，
    # 已上线 wrapper 不传 cfg 时行为完全不变。
    env_name = (cfg.token_env if cfg is not None else "") or "CT_PY_BEARER_TOKEN"
    token = os.environ.get(env_name, "").strip()
    if token:
        headers["Authorization"] = "Bearer " + token
    return headers


def _unpack_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """解包 V2 响应——兼容两侧后端各自的合法响应形态（§13 统一客户端）：

    - Python 后端 dialect A：`status=ok, data=<inner>`，inner 可能是
      `{"status":"ok","data":{...}}`（双层）或已是业务 dict；
    - R 后端：`status=ok, result="<json str>"`，业务 dict 在 result 里。
      2026-12-05 前本函数只认 data.data，导致 backend="r" 的技能
      （ct-analysis / ct-sas2r）拿到 200 却抛 E_V2_BAD_RESPONSE。
    - 优先 data（Python 既有语义逐字不变），仅当无 data 时回落 result。
    """
    if payload.get("status") != "ok":
        raise V2BackendError(
            "v2 backend error: %s" % (payload.get("error_code") or payload.get("status")),
            str(payload.get("error_code") or ""))
    outer = payload.get("data")
    if isinstance(outer, dict):
        if outer.get("status") == "degraded":
            raise V2BackendError("v2 bridge degraded: %s" % outer.get("reason", "unknown"),
                                 "E_V2_BRIDGE_DEGRADED")
        result = outer.get("data")
        return result if isinstance(result, dict) else outer
    # R 后端：result 为 JSON 字符串（也可能已是 dict）
    if "result" in payload:
        raw = payload.get("result")
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except ValueError as e:
                raise V2BackendError("v2 result is not JSON", "E_V2_BAD_RESPONSE") from e
        if isinstance(raw, dict):
            return raw
    raise V2BackendError("v2 response missing data/result", "E_V2_BAD_RESPONSE")


def _fetch_health(cfg: V2ClientConfig) -> dict:
    ep = endpoint(cfg)
    _loopback_only(cfg, ep)
    with urllib.request.urlopen(_health_url(ep), timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


def health(cfg: V2ClientConfig) -> Dict[str, Any]:
    """公开健康探测（§13 统一客户端）；ct-sas2r工作台直接调用本符号。"""
    return _fetch_health(cfg)


def available(cfg: V2ClientConfig) -> bool:
    try:
        data = health(cfg)
        return bool(data.get("status") == "ok" and data.get("contract") == "v2")
    except Exception:
        return False


def negotiate(cfg: V2ClientConfig) -> dict:
    """改造4：能力协商结果（health.contract_features / streamable_skills）。

    失败返回安全默认值（feedback/stream 均 False → 客户端走一次性 /run，
    不猜 404），绝不因协商失败阻断主业务。
    """
    try:
        data = _fetch_health(cfg)
        features = data.get("contract_features") or {}
        return {
            "feedback": bool(features.get("feedback", False)),
            "stream": bool(features.get("stream", False)),
            "streamable_skills": data.get("streamable_skills") or {},
            "negotiated": True,
        }
    except Exception:
        return {"feedback": False, "stream": False, "streamable_skills": {},
                "negotiated": False}


def run_envelope(cfg: V2ClientConfig, action: str, params: Dict[str, Any],
                 skill_version: str = "", feedback: Any = None,
                 entry_point: str = "workbench",
                 timeout_sec: float | None = None,
                 meta_extra: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """发 V2 信封。timeout_sec 为单次覆盖（ct-sas2r LLM 三角色预算用），缺省 cfg.timeout。"""
    ep = endpoint(cfg)
    _loopback_only(cfg, ep)
    envelope = _build_envelope(cfg, action, params, skill_version, feedback,
                               entry_point, meta_extra=meta_extra)
    req = urllib.request.Request(
        ep, data=json.dumps(envelope, ensure_ascii=False).encode("utf-8"),
        headers=_headers(cfg), method="POST")
    wait = cfg.timeout if timeout_sec is None else max(1, int(timeout_sec))
    attempt = 0
    while True:
        try:
            with urllib.request.urlopen(req, timeout=wait) as r:
                payload = json.loads(r.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            if is_retryable(e) and attempt < MAX_RETRIES:
                try:
                    e.read()
                except Exception:
                    pass
                time.sleep(retry_wait(e, attempt))
                attempt += 1
                continue
            detail = rejected = ""
            try:
                d = json.loads(e.read().decode("utf-8"))
                detail = str(d.get("error_code") or d.get("error_message") or d.get("error") or "")
                rejected = " ".join(str(x) for x in (d.get("rejected_fields") or []))
            except Exception:
                pass
            if ("LEGACY_FIELD" in detail or "LEGACY_FIELD" in rejected) and (
                    "feedback" in detail or "feedback" in rejected) and feedback is not None:
                cfg.feedback_supported = False
                cfg.feedback_degraded_log.append(sanitize_feedback(feedback) or {})
                return run_envelope(cfg, action, params, skill_version, None, entry_point,
                                    timeout_sec=timeout_sec, meta_extra=meta_extra)
            raise V2BackendError("v2 backend http %d: %s" % (e.code, detail), detail) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise V2BackendError("v2 backend unreachable", "E_UNREACHABLE") from None
    if feedback is not None:
        cfg.feedback_supported = True
    return _unpack_payload(payload)


def run_envelope_stream(cfg: V2ClientConfig, action: str, params: Dict[str, Any],
                        skill_version: str = "", feedback: Any = None,
                        entry_point: str = "workbench", on_delta: Callable = None,
                        on_stage: Callable = None,
                        timeout_sec: float | None = None,
                        meta_extra: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """流式发信；回退一次性时 timeout_sec 透传，保持单次预算口径一致。"""
    ep = endpoint(cfg)
    _loopback_only(cfg, ep)
    envelope = _build_envelope(cfg, action, params, skill_version, feedback,
                               entry_point, meta_extra=meta_extra)
    req = urllib.request.Request(
        _stream_url(ep), data=json.dumps(envelope, ensure_ascii=False).encode("utf-8"),
        headers=_headers(cfg), method="POST")
    wait = cfg.timeout if timeout_sec is None else max(1, int(timeout_sec))
    result_frame: Any = None
    raw_payload: Dict[str, Any] = {}
    stream_status = "fallback"
    try:
        with urllib.request.urlopen(req, timeout=wait) as r:
            for raw_line in r:
                line = raw_line.decode("utf-8", "replace").rstrip("\r\n")
                if not line.startswith("data:"):
                    continue
                s = line[len("data:"):].strip()
                if s == "[DONE]":
                    break
                try:
                    ev = json.loads(s)
                except ValueError:
                    continue
                if not isinstance(ev, dict):
                    continue
                etype = ev.get("type")
                if etype == "delta" and isinstance(ev.get("text"), str):
                    if callable(on_delta):
                        try:
                            on_delta(ev["text"])
                        except Exception:
                            pass
                elif etype == "stage":
                    if callable(on_stage):
                        try:
                            on_stage(str(ev.get("stage") or ""), str(ev.get("note") or ""))
                        except Exception:
                            pass
                elif etype == "result":
                    result_frame = ev.get("data")
                    meta = ev.get("meta") or {}
                    if isinstance(meta, dict):
                        stream_status = str(meta.get("stream_status") or "fallback")
                    raw_payload = {"status": "ok", "data": result_frame, "meta": meta}
                elif etype == "error":
                    emsg = str(ev.get("error_message") or "")
                    ecode = str(ev.get("error_code") or "")
                    if "LEGACY_FIELD" in (emsg + ecode) and "feedback" in emsg and feedback is not None:
                        cfg.feedback_supported = False
                        cfg.feedback_degraded_log.append(sanitize_feedback(feedback) or {})
                        return run_envelope_stream(cfg, action, params, skill_version, None,
                                                   entry_point, on_delta, on_stage,
                                                   timeout_sec=timeout_sec,
                                                   meta_extra=meta_extra)
    except Exception:
        return run_envelope(cfg, action, params, skill_version, feedback, entry_point,
                            timeout_sec=timeout_sec, meta_extra=meta_extra)

    if not isinstance(result_frame, dict):
        return run_envelope(cfg, action, params, skill_version, feedback, entry_point,
                            timeout_sec=timeout_sec, meta_extra=meta_extra)
    result = _unpack_payload(raw_payload)
    if callable(on_stage):
        try:
            on_stage("stream_status", stream_status)
        except Exception:
            pass
    return result


__all__ = [
    "CONTRACT_VERSION", "CLOUD_ENDPOINT", "BACKEND_DEFAULTS",
    "BUILTIN_PUBLIC_ENDPOINTS", "FEEDBACK_KEYS", "GOVERNANCE_META_KEYS",
    "BILLING_ACCOUNT_ENV", "BILLING_TOKEN_ENV", "BILLING_TOKEN_INDIRECT_ENV",
    "billing_identity", "describe_billing_contract",
    "set_runtime_billing", "runtime_billing",
    "V2BackendError", "V2ClientConfig", "endpoint", "health", "available", "negotiate",
    "sanitize_feedback", "run_envelope", "run_envelope_stream",
]
