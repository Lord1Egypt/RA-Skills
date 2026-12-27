#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qc_independence_guard.py —— AI 辅助 ADaM 生产的独立 QC 护栏静态核查。

来源：PHUSE US Connect 2026 ML12（GSK）+ 行业综述转述的 Merck 自动化 QC 基准教训（IMP-1216-03）。
三件套：
  1. 人员独立：QC 程序员 != 生产程序员，且 QC 不得复用生产侧产物
     （脚手架 / 代码片段 / 提示与响应历史 / 调试日志）。
  2. 输入边界：推导程序只允许吃「规格 + 许可源输入（SDTM）」；
     参考输出（如已验证 ADSL）只能在比对阶段出现——禁止在推导阶段读参考输出反推分组
     （Merck 案例：生成 QC 程序读参考 ADSL 反推站点分组，匹配率 97.1–100% 因此失去独立性含义）。
  3. 人工签收：AI 产物须经 HITL 签收并留版本/审计记录。

输入为一个 dict（见 --input），返回 {"pass": bool, "violations": [...]}。
`--self-test` 覆盖违规场景与干净场景。
"""
import argparse
import json
import sys

PRODUCTION_ARTIFACTS = {
    "production_code", "production_scaffold", "prompt_history",
    "response_history", "debug_log", "production_spec_notes",
}
COMPARISON_STAGE_INPUTS = {"reference_output", "reference_dataset", "adsl_reference", "gold_standard"}


def check(config):
    v = []
    prod = str(config.get("production_programmer") or "").strip()
    qc = str(config.get("qc_programmer") or "").strip()
    if not prod or not qc:
        v.append(("missing_role", "必须同时登记生产程序员与 QC 程序员"))
    elif prod.lower() == qc.lower():
        v.append(("role_not_independent", "QC 程序员与生产程序员为同一人"))

    reused = set(str(x) for x in (config.get("qc_reuses") or []))
    bad = sorted(reused & PRODUCTION_ARTIFACTS)
    if bad:
        v.append(("reuses_production_artifacts", "QC 复用了生产侧产物：" + ", ".join(bad)))

    derivation_inputs = set(str(x) for x in (config.get("derivation_inputs") or []))
    leaked = sorted(derivation_inputs & COMPARISON_STAGE_INPUTS)
    if leaked:
        v.append(("reference_input_in_derivation",
                  "推导阶段读取了参考输出（只能用于最终比对）：" + ", ".join(leaked)))

    allowed = set(str(x) for x in (config.get("allowed_source_inputs") or []))
    unknown = sorted(derivation_inputs - COMPARISON_STAGE_INPUTS - {"spec"} - allowed)
    if unknown:
        v.append(("unapproved_input", "推导阶段出现未许可输入：" + ", ".join(unknown)))

    if not config.get("hitl_signoff"):
        v.append(("missing_hitl_signoff", "AI 产物缺少人工签收（HITL）"))
    if not (config.get("version_control") and config.get("audit_log")):
        v.append(("missing_audit_trail", "缺少版本控制或审计日志"))

    comparison_inputs = set(str(x) for x in (config.get("comparison_inputs") or []))
    if not (comparison_inputs & COMPARISON_STAGE_INPUTS):
        v.append(("missing_comparison_guard",
                  "比对阶段未显式登记参考输出（无法证明比对是独立核对）"))
    return {"pass": len(v) == 0, "violations": [{"code": c, "hint": h} for c, h in v]}


def _selftest():
    good = {
        "production_programmer": "p1", "qc_programmer": "qc2",
        "qc_reuses": [], "derivation_inputs": ["spec", "sdtm"], "allowed_source_inputs": ["sdtm"],
        "comparison_inputs": ["reference_output"],
        "hitl_signoff": True, "version_control": True, "audit_log": True,
    }
    assert check(good)["pass"], check(good)

    bad = dict(good)
    bad.update({
        "qc_programmer": "p1",
        "qc_reuses": ["production_code", "prompt_history"],
        "derivation_inputs": ["spec", "sdtm", "adsl_reference"],
        "hitl_signoff": False,
    })
    res = check(bad)
    codes = {x["code"] for x in res["violations"]}
    assert not res["pass"]
    for c in ("role_not_independent", "reuses_production_artifacts",
              "reference_input_in_derivation", "missing_hitl_signoff"):
        assert c in codes, (c, codes)
    print("SELFTEST OK")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Independent QC guardrail check for AI-assisted ADaM programming")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--input", help="JSON config file")
    args = ap.parse_args(argv)
    if args.self_test:
        _selftest()
        return 0
    if not args.input:
        ap.print_help()
        return 2
    with open(args.input, encoding="utf-8") as f:
        cfg = json.load(f)
    res = check(cfg)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
