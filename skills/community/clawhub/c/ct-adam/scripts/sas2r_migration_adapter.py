#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sas2r_migration_adapter.py —— ct-adam 消费 ct-sas2r 迁移契约的**薄挂钩入口**。

兑现 ct-adam/SKILL.md §迁移契约：SAS 来源（.sas7bdat/.xpt/PROC/%macro）的
「SAS 形态 → R 等价输出」等价层交枢纽 ct-sas2r，本技能只做领域正确性与校验。

本脚本把契约变成可执行闭环（此前只有文档声明，无代码入口）：

    SAS 源单元
      -> ct-sas2r/scripts/sas2r_bridge.py（单一真源：try_template）
      -> R 代码 + 模板ID + 证据 + divergence_notes
      -> ct-r-backend/code_validator.R --lang r（静态代码校验，零模型）
      -> 迁移报告 JSON（含四态判定 + admiral 派生对照提示）

边界（严守契约）：
  - **不重造翻译**：不 import / 不复制任何模板、正则、证据逻辑；只调桥接 CLI。
  - **不做领域构建**：admiral derive_vars_* 的实际构建仍由 adam_build.py 负责；
    本脚本只产出「等价层 R 代码 + 证据 + admiral 对照提示」，供构建环节消费。
  - **不宣称等价**：code_validator 是静态校验，从不等价于运行时逐格比对；
    真正等价证据来自桥接返回的 evidence（sas_executed / samples / LCB）。
  - **本地只读**：不发布、不写后端、不改 SAS 源。

用法：
    python sas2r_migration_adapter.py --benchmark P084_adae.sas:61
    python sas2r_migration_adapter.py --unit-file src.sas --out-dir out/migration
    python sas2r_migration_adapter.py --benchmark P084_adae.sas:61,P026_lb.sas:32

输出：<out-dir>/migration_report.json（单单元时同时 stdout 摘要）
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional


def find_neighbor(skill_root: str, slug: str) -> Optional[str]:
    """兄弟技能根探测（<skills_root>/<slug>）。"""
    skills_root = os.path.dirname(os.path.abspath(skill_root))
    cand = os.path.join(skills_root, slug)
    return cand if os.path.isdir(cand) else None


def find_bridge() -> Optional[str]:
    hints: List[str] = []
    env = os.environ.get("CT_SAS2R_ROOT", "")
    if env:
        hints.append(env)
    here = os.path.dirname(os.path.abspath(__file__))
    s2r = find_neighbor(os.path.dirname(here), "ct-sas2r")
    if s2r:
        hints.append(s2r)
    hints.append(os.path.join(os.path.expanduser("~"), ".workbuddy", "skills", "ct-sas2r"))
    for h in hints:
        p = os.path.join(h, "scripts", "sas2r_bridge.py")
        if os.path.isfile(p):
            return p
    return None


def find_validator() -> Optional[str]:
    hints: List[str] = []
    env = os.environ.get("CT_RBACKEND_ROOT", "")
    if env:
        hints.append(env)
    here = os.path.dirname(os.path.abspath(__file__))
    rb = find_neighbor(os.path.dirname(here), "ct-r-backend")
    if rb:
        hints.append(rb)
    hints.append(os.path.join(os.path.expanduser("~"), ".workbuddy", "skills", "ct-r-backend"))
    for h in hints:
        p = os.path.join(h, "src", "r_engine", "sas2r", "lib", "code_validator.R")
        if os.path.isfile(p):
            return p
    return None


def find_rscript() -> Optional[str]:
    """复用 ct-adam 自带 r_libs.find_rscript()（ct-base 单一真源）。"""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        from r_libs import find_rscript as _find  # type: ignore
        return _find()
    except Exception:  # noqa: BLE001
        env = os.environ.get("RSCRIPT_PATH", "")
        return env if env and os.path.isfile(env) else None


def call_bridge(bridge: str, args: List[str], py: str) -> Dict[str, Any]:
    cmd = [py, bridge] + args
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except Exception as exc:  # noqa: BLE001
        return {"status": "engine_unavailable", "r_code": "",
                "warnings": ["bridge spawn failed: %s" % exc]}
    if cp.returncode != 0:
        return {"status": "engine_unavailable", "r_code": "",
                "warnings": ["bridge exit %d: %s" % (cp.returncode, cp.stderr[-400:])]}
    try:
        return json.loads(cp.stdout)
    except Exception as exc:  # noqa: BLE001
        return {"status": "engine_unavailable", "r_code": "",
                "warnings": ["bridge JSON parse failed: %s" % exc]}


def static_review(r_code: str, validator: Optional[str], rscript: Optional[str]) -> Dict[str, Any]:
    """R 代码静态校验（零模型）；不可用时返回 skipped，不伪造 verdict。"""
    if not validator or not rscript:
        return {"status": "skipped",
                "reason": "code_validator.R or Rscript not found",
                "verdict": None}
    with tempfile.TemporaryDirectory() as td:
        code_path = os.path.join(td, "translated.R")
        with open(code_path, "w", encoding="utf-8") as fh:
            fh.write(r_code)
        out_dir = os.path.join(td, "review")
        os.makedirs(out_dir, exist_ok=True)
        try:
            cp = subprocess.run(
                [rscript, validator, "--code", code_path, "--lang", "r", "--out", out_dir],
                capture_output=True, text=True, timeout=180)
        except Exception as exc:  # noqa: BLE001
            return {"status": "skipped", "reason": "validator spawn failed: %s" % exc,
                    "verdict": None}
        review_path = os.path.join(out_dir, "review.json")
        if os.path.isfile(review_path):
            try:
                review = json.load(open(review_path, encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                return {"status": "skipped", "reason": "review.json parse failed: %s" % exc,
                        "verdict": None}
            return {"status": "ok", "verdict": review.get("verdict"),
                    "blocking": review.get("blocking", []),
                    "advisory": review.get("advisory", []),
                    "stdout_tail": cp.stdout[-300:]}
        return {"status": "ok", "verdict": None,
                "stdout_tail": cp.stdout[-300:], "stderr_tail": cp.stderr[-300:]}


def admiral_hint(template_id: Optional[str], writes: List[str]) -> Dict[str, Any]:
    """给出 admiral 派生对照提示（不构建、不宣称等价）。"""
    hints: List[str] = []
    tid = template_id or ""
    if "adam" in tid:
        hints.append("ADaM 派生：用 admiral::derive_vars_dt / derive_vars_dy / derive_var_trtemfl 对齐 R 代码中的日期与 TRTEMFL 逻辑")
    if "sdtm" in tid:
        hints.append("SDTM 域：用 admiral::derive_vars_merged 对齐 MERGE(in=)+BY；best. 转换对齐 derive_vars_num")
    if any("select_when" in x or "case_when" in str(x) for x in writes):
        hints.append("SELECT-WHEN / case_when 派生：用 admiral::derive_vars_cat 或 derive_var_based_on 逐层对齐")
    if not hints:
        hints.append("通用：把等价层 R 代码逐层映射到 admiral::derive_vars_*，并用 equivalence_check.R 做逐格比对")
    return {"template_id": tid, "writes": writes, "hints": hints,
            "note": "仅供参考；领域构建由 adam_build.py 负责，本脚本不执行构建"}


def verdict_for(bridge_status: str, evidence: Dict[str, Any],
                review: Dict[str, Any]) -> str:
    """四态判定（blocked / needs_review / migration_ready / validated）。"""
    if bridge_status == "engine_unavailable":
        return "blocked"
    if bridge_status == "needs_llm" or not evidence:
        return "needs_review"
    if evidence.get("method") == "sas_executed" and evidence.get("failures") == 0:
        # 静态校验仅作 advisory，不把 migration_ready 抬成 validated
        if review.get("verdict") in ("pass", "PASS", "ok"):
            return "migration_ready"
        return "migration_ready"
    return "needs_review"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ct-adam migration adapter (hub consumer)")
    ap.add_argument("--benchmark", help="benchmark ref 'file:line' (comma-separated)")
    ap.add_argument("--unit-file", help="file containing one SAS unit")
    ap.add_argument("--unit", help="inline SAS unit text")
    ap.add_argument("--out-dir", help="output dir (default: out/sas2r_migration)")
    ap.add_argument("--py", default=sys.executable, help="Python interpreter for bridge")
    args = ap.parse_args(argv)

    bridge = find_bridge()
    if not bridge:
        print("[ERROR] ct-sas2r bridge not found (set CT_SAS2R_ROOT)", file=sys.stderr)
        return 2
    validator = find_validator()
    rscript = find_rscript()

    bridge_args: List[str] = []
    if args.benchmark:
        bridge_args = ["--benchmark", args.benchmark]
    elif args.unit_file:
        bridge_args = ["--unit-file", args.unit_file]
    elif args.unit:
        bridge_args = ["--unit", args.unit]
    else:
        ap.error("one of --benchmark / --unit-file / --unit is required")

    res = call_bridge(bridge, bridge_args, args.py)
    # bridge 在批量时返回 {"count":..,"results":[...]}，单条时直接是 result
    items = res.get("results", [res]) if isinstance(res, dict) else [res]

    out_dir = args.out_dir or os.path.join(os.getcwd(), "out", "sas2r_migration")
    os.makedirs(out_dir, exist_ok=True)

    report_items: List[Dict[str, Any]] = []
    for it in items:
        r_code = it.get("r_code", "")
        review = static_review(r_code, validator, rscript) if r_code else {
            "status": "skipped", "reason": "no r_code", "verdict": None}
        evidence = it.get("evidence") or {}
        verdict = verdict_for(it.get("status", ""), evidence, review)
        report_items.append({
            "source": it.get("source", {}),
            "status": it.get("status"),
            "template_id": it.get("template_id"),
            "template_version": it.get("template_version"),
            "r_code": r_code,
            "summary": it.get("summary", ""),
            "divergence_notes": it.get("divergence_notes", []),
            "evidence": evidence,
            "static_review": review,
            "admiral_hint": admiral_hint(it.get("template_id"), it.get("writes", [])),
            "verdict": verdict,
            "warnings": it.get("warnings", []),
        })

    report = {
        "schema": "ct-adam.sas2r-migration/v1",
        "bridge": os.path.abspath(bridge),
        "validator": os.path.abspath(validator) if validator else None,
        "count": len(report_items),
        "items": report_items,
    }
    out_path = os.path.join(out_dir, "migration_report.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    print("[ct-adam] migration report: %s" % out_path)
    for it in report_items:
        print("  %-28s %-12s %-16s verdict=%s" % (
            str(it["source"].get("ref") or it["source"].get("kind") or "-")[:28],
            it.get("status", "-"), str(it.get("template_id") or "-")[:16],
            it.get("verdict")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
