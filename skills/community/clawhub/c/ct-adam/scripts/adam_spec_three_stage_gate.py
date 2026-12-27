#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ADaM 规格验证 -> SAS 代码生成 -> 代码整编 三阶段治理闸门（IMP-1225-02）。

源自 Takeda PharmaSUG 2026 AI-125（Bedrock/Claude 三阶段）：
  - Phase1 规格验证：推导逻辑校验、歧义/不一致标注、给改进建议 -> validated spec；
  - Phase2 逐变量生成 SAS 片段并回写 Excel；Phase2b 代码整编去重/重构/合并重复步骤；
  - 工程控制：JSON-safe 解析 + fallback、自适应分块防截断、SAS 风格日志留痕、限速；
  - 治理原则：验证与生成解耦，规格批准（歧义闭合）后方可编码。

纯 stdlib；`--self-test` 输出 SELFTEST OK。
"""
import argparse
import json
import sys

STAGE_ORDER = ["spec_validation", "code_generation", "code_polish"]
REQUIRED_CONTROLS = (
    "json_safe_parsing",
    "json_fallback",
    "adaptive_chunking",
    "sas_style_log",
    "rate_limit_sleep",
    "excel_backwrite",
)


def check(config):
    issues = []
    order = config.get("stage_order") or []
    if [str(x) for x in order] != STAGE_ORDER:
        issues.append("stage_order_invalid")

    controls = config.get("controls") or {}
    for k in REQUIRED_CONTROLS:
        if controls.get(k) is not True:
            issues.append("control_missing:%s" % k)

    items = config.get("spec_items") or []
    if not items:
        issues.append("spec_items_empty")
    unresolved = 0
    for it in items:
        var = it.get("variable") or "?"
        if it.get("validated") is not True:
            issues.append("spec_not_validated:%s" % var)
        amb = it.get("ambiguity")
        if amb:
            if it.get("ambiguity_resolved") is not True:
                unresolved += 1
                issues.append("ambiguity_unresolved:%s" % var)

    approved = config.get("spec_approved") is True
    code_generated = config.get("code_generated") is True
    if code_generated and not approved:
        issues.append("generation_before_spec_approval")
    if code_generated and unresolved:
        issues.append("generation_before_ambiguity_closed:%d" % unresolved)

    polished = config.get("code_polished") is True
    if polished and not code_generated:
        issues.append("polish_without_generation")
    if config.get("polish_dedup_applied") is False and polished:
        issues.append("polish_dedup_missing")
    return (not issues), {"issues": issues}


def selftest():
    good = {
        "stage_order": STAGE_ORDER,
        "controls": {k: True for k in REQUIRED_CONTROLS},
        "spec_items": [
            {"variable": "ADSL.AGE", "validated": True, "ambiguity": None},
            {"variable": "ADAE.ASTDT", "validated": True, "ambiguity": "部分日期规则未写明", "ambiguity_resolved": True},
        ],
        "spec_approved": True,
        "code_generated": True,
        "polished": True,
        "code_polished": True,
        "polish_dedup_applied": True,
    }
    ok, info = check(good)
    assert ok, info

    bad = json.loads(json.dumps(good))
    bad["stage_order"] = ["code_generation", "spec_validation", "code_polish"]
    bad["controls"]["adaptive_chunking"] = False
    bad["spec_items"][1]["ambiguity_resolved"] = False
    bad["spec_approved"] = False
    ok2, info2 = check(bad)
    assert not ok2, info2
    for token in ("stage_order_invalid", "control_missing:adaptive_chunking",
                  "ambiguity_unresolved:ADAE.ASTDT", "generation_before_spec_approval"):
        assert token in info2["issues"], (token, info2)

    bad2 = json.loads(json.dumps(good))
    bad2["code_generated"] = False
    bad2["spec_approved"] = False
    bad2["spec_items"][0]["validated"] = False
    ok3, info3 = check(bad2)
    assert not ok3
    assert "spec_not_validated:ADSL.AGE" in info3["issues"]
    assert "polish_without_generation" in info3["issues"]
    assert "generation_before_spec_approval" not in info3["issues"]
    print("SELFTEST OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="JSON config path")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        selftest()
        return
    if not a.input:
        ap.error("--input or --self-test required")
    ok, info = check(json.load(open(a.input, encoding="utf-8")))
    print(json.dumps({"ok": ok, **info}, ensure_ascii=False, indent=2))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
