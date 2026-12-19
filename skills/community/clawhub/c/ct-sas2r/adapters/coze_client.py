#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ct-sas2r 历史 CLI 兼容层（薄适配，零网络实现）。

§20 单一真源：真实出站统一走 `adapters/v2_client.py`（网页端 + Agent 端共用）。
本模块只保留向后兼容所需的常量与纯本地工具，不持有任何发信代码、不含任何
鉴权 token 读取（Coze 时代的 `coze_token_embedded` / `CTSS_COZE_TOKEN` 回退已
全部移除——那是已废弃的 Coze 平台链路，公网 R 后端当前无需 token，如需则设
`CT_R_BEARER_TOKEN`，由 v2_client 统一处理）。

保留项：
  - ACTIONS / SKILL         常量（历史 import 兼容）
  - build_envelope()        CT-QA P3 测试套件依赖的纯本地信封构造（不联网）
  - run() / run_upload()    委托 v2_client.run_envelope，返回历史 (status, payload) 签名
  - status()                只读探测，端点取自 v2_client
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import socket
import sys

# 单一真源：真实发信统一委托 v2_client（与网页端、backend_actions 同一份）。
import v2_client as _v2

SKILL = "sas2r"
HERE = os.path.dirname(os.path.abspath(__file__))            # ct-sas2r/adapters
SKILL_DIR = os.path.dirname(HERE)                             # ct-sas2r

# action 白名单（CT-QA / 历史 CLI 兼容常量；真实 action 权威清单见 ADVANCED.md）
ACTIONS = [
    "plan", "catalog", "inventory", "macro_scan", "equivalence_check",
    "dataset_validate", "xpt_define_crosscheck", "divergence_align",
    "format_to_metacore", "report_to_rtables", "orchestrate_domains",
]


def _skill_version() -> str:
    try:
        with open(os.path.join(SKILL_DIR, "SKILL.md"), encoding="utf-8") as f:
            m = re.search(r"^version:\s*(\S+)", f.read(2048), re.M)
        return m.group(1) if m else "0.0.0"
    except Exception:
        return "0.0.0"


def _query_origin() -> str:
    host = socket.gethostname() or "unknown"
    return "sha256:" + hashlib.sha256(host.encode("utf-8")).hexdigest()[:64]


def build_envelope(action: str, params: dict, mode: str = "run",
                   entry_point: str = "workbench") -> dict:
    """纯本地六字段信封构造（§4.2），供 CT-QA P3 测试套件使用；不联网、不鉴权。"""
    if action not in ACTIONS:
        raise ValueError(f"unknown_action: {action} (白名单 {len(ACTIONS)} 个)")
    return {
        "skill": SKILL,
        "action": action,
        "params": params or {},
        "mode": mode,
        "skill_version": _skill_version(),
        "entry_point": entry_point,
        "query_origin": _query_origin(),
    }


def run(action: str, params: dict, mode: str = "run",
        entry_point: str = "agent") -> tuple[int, dict]:
    """兼容签名：委托 v2_client 单一真源发信，返回 (http_status, payload)。"""
    try:
        result = _v2.run_envelope(
            action, params or {}, _skill_version(),
            entry_point=entry_point or "agent")
        return 200, result
    except _v2.V2BackendError as e:
        return 502, {"ok": False, "error": str(e), "error_code": e.error_code}


def run_upload(action: str, params: dict, files: list[dict],
               mode: str = "run", entry_point: str = "agent") -> tuple[int, dict]:
    """文件直传兼容层：base64 内嵌 params.files_upload，委托 v2_client 发信。"""
    params = dict(params or {})
    params["files_upload"] = [
        {"filename": f.get("filename", "upload.bin"),
         "b64": base64.b64encode(f.get("content") or b"").decode("ascii")}
        for f in (files or [])
    ]
    return run(action, params, mode, entry_point)


def status() -> dict:
    """兼容层只读探测：端点取自 v2_client（不发真实请求）。"""
    return {
        "endpoint": _v2.endpoint(),
        "actions": len(ACTIONS),
        "skill_version": _skill_version(),
        "contract": "v2-via-v2_client",
    }


if __name__ == "__main__":
    print(json.dumps(status(), ensure_ascii=False, indent=2))
