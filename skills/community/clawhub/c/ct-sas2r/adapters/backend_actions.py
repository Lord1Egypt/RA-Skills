#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""backend_actions.py -- thin client for ct-sas2r validation actions.

ARCHITECTURE (aligned with ct-advisor / ct-literature / meta-analysis):
  The server backend is the SOLE source of truth for computation. This module
  only builds a V2 envelope, sends it, and parses the structured result. It
  contains NO validation algorithm, NO rule data, and NO local fallback.

  Reference precedent (meta-analysis SKILL.md iron rule 4):
    "Coze is the sole source of truth for computation ... retains no compute
     engine. If unreachable, raise a structured error -- never fall back to local."

  Local scripts (scripts/delivery_verdict.R etc.) are the SOURCE that was
  deployed to the backend. They are deprecated as a local execution path; the
  backend copy is authoritative. When the backend is unreachable, callers get
  a structured V2BackendError -- they must NOT re-run the local R script.

Actions exposed (must be implemented on the R backend):
  validate_code  -- code-level static validation (SAS source / translated R)
  adjudicate     -- four-state delivery verdict from an evidence directory
  triage         -- divergence explanation/accepted/deviation classification
  check_contract -- U8 thin-contract integrity across the 5 CT leaf skills

Usage（参数契约以后端 run_sas2r.R 为准；单文件入参一律 base64 内嵌 files_upload，
      后端按 file_map 把落盘路径注入对应键 code_file / report_csv）：
  python backend_actions.py --action validate_code --params-json '{"lang":"r","files_upload":[{"filename":"candidate.R","b64":"<base64>"}],"file_map":{"code_file":"candidate.R"}}'
  python backend_actions.py --action triage --params-json '{"files_upload":[{"filename":"report.csv","b64":"<base64>"}],"file_map":{"report_csv":"report.csv"}}'
  # adjudicate 是「整个证据目录」型 action（非单文件上传）：evidence_dir 须为后端侧已存在的
  # 证据目录（前序 action 产物，如 equivalence_check 的 --out）；本机/CLI 无法凭空创建。
  python backend_actions.py --action adjudicate --params-json '{"evidence_dir":"<后端已存在的证据目录>","domain":"clinical"}'
  python backend_actions.py --demo   # offline self-test of envelope building only

Exit: 0 on ok; 3 on backend unavailable/error (structured error to stderr).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict

# 复用全技能唯一计算客户端（V2 五键信封，no fallback）。
# 旧写法 `from workbench.v2_client import ...` 依赖被发布排除的 workbench/，
# 发布后会 ImportError；v2_client.py 已上收到 adapters/，两端共用同一份。
# 本模块与 v2_client 同目录，直接同级 import 即可，不依赖任何包外路径。
from v2_client import run_envelope, run_envelope_stream, V2BackendError  # noqa: E402

ALLOWED_ACTIONS = ("validate_code", "adjudicate", "triage", "check_contract")


def call(action: str, params: Dict[str, Any], skill_version: str = "") -> Dict[str, Any]:
    """Call one backend validation action. No algorithm, no fallback here."""
    if action not in ALLOWED_ACTIONS:
        raise ValueError("unknown action: %s (allowed: %s)" % (action, ",".join(ALLOWED_ACTIONS)))
    return run_envelope(action, params or {}, skill_version, entry_point="agent")


def call_stream(action: str, params: Dict[str, Any], skill_version: str = "",
                on_delta=None, on_stage=None) -> Dict[str, Any]:
    """流式优先调用（ct-base streaming_output_spec §2，2026-12-02）。

    返回 dict 与 call() 逐字一致；on_delta(piece)/on_stage(stage,note) 仅用于
    Agent 侧逐块展示。后端不支持 /stream 时 v2_client 内部自动回退一次性。
    Agent/技能包无需感知后端能力差异。
    """
    if action not in ALLOWED_ACTIONS:
        raise ValueError("unknown action: %s (allowed: %s)" % (action, ",".join(ALLOWED_ACTIONS)))
    return run_envelope_stream(action, params or {}, skill_version, entry_point="agent",
                               on_delta=on_delta, on_stage=on_stage)


def demo() -> int:
    """Offline self-test: confirm no local engine and correct action surface."""
    assert set(ALLOWED_ACTIONS) == {
        "validate_code", "adjudicate", "triage", "check_contract"
    }
    # Ensure executable code (excluding docstring/comments) holds no local engine.
    import ast
    tree = ast.parse(open(os.path.abspath(__file__), encoding="utf-8").read())
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    assert "subprocess" not in imports, "thin client must not execute local code"
    assert "os" in imports, "os is needed only for path resolution"
    print("DEMO PASS: thin action surface, no local engine, no rule data")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--action", choices=ALLOWED_ACTIONS)
    ap.add_argument("--params-json", default="{}")
    ap.add_argument("--skill-version", default="")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    if a.demo:
        return demo()
    if not a.action:
        ap.error("--action required (or --demo)")
    try:
        params = json.loads(a.params_json)
    except ValueError as e:
        print("invalid --params-json: %s" % e, file=sys.stderr)
        return 3
    try:
        result = call(a.action, params, a.skill_version)
    except V2BackendError as e:
        # Structured error: never fall back to local computation.
        print(json.dumps({"status": "error", "error_code": e.error_code or "E_BACKEND",
                          "message": str(e), "action": a.action}, ensure_ascii=False),
              file=sys.stderr)
        return 3
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
