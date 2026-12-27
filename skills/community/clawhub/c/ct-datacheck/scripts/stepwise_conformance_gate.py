#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""逐步 CORE 合规闸门核查（IMP-1225-03）。

源自 CDISC India Day 2026（Pumas-AI）ADNCA 实践：
  - 构建拆多步，每步输出即由 CDISC CORE 按该步规则栈裁决 pass/fail，通过才进下一步；
  - 规则 scope 钉到单步输出（同一规则不得跨步触发），finding 归属引入步骤；
  - skipped / empty 检查按 gap 而非 pass 计入清单；
  - AI 只执行人写 procedure，CORE 是唯一裁决者；每次修复须人工 accept。

纯 stdlib；`--self-test` 输出 SELFTEST OK。
"""
import argparse
import json
import sys

ALLOWED_RESULTS = ("pass", "fail", "empty", "skipped")
GAP_RESULTS = ("empty", "skipped")


def check(config):
    issues = []
    gaps = []
    steps = config.get("steps") or []
    if not steps:
        issues.append("steps_empty")

    if config.get("gate_by") != "CDISC_CORE":
        issues.append("gate_authority_invalid")
    if config.get("ai_role") != "execute_procedure_only":
        issues.append("ai_role_invalid")
    if config.get("human_accept_on_fix") is not True:
        issues.append("human_accept_missing")

    seen_rules = {}
    failed_at = None
    for i, st in enumerate(steps):
        sid = st.get("step") or ("#%d" % i)
        rules = st.get("rules") or []
        if not rules:
            issues.append("rules_empty:%s" % sid)
        for r in rules:
            if r in seen_rules:
                issues.append("rule_not_pinned:%s" % r)
            seen_rules[r] = sid
        res = st.get("result")
        if res not in ALLOWED_RESULTS:
            issues.append("result_invalid:%s" % sid)
            continue
        if res in GAP_RESULTS:
            gaps.append({"step": sid, "gap": res})
            issues.append("gap_not_pass:%s:%s" % (sid, res))
        if res == "fail":
            failed_at = sid
        elif failed_at is not None and i > 0:
            issues.append("failure_propagated:%s" % failed_at)
            failed_at = None  # 只报一次该失败步

    ok = (not issues) and (not gaps)
    return ok, {"issues": issues, "gaps": gaps}


def selftest():
    good = {
        "gate_by": "CDISC_CORE",
        "ai_role": "execute_procedure_only",
        "human_accept_on_fix": True,
        "steps": [
            {"step": "S1", "rules": ["R-001", "R-002"], "result": "pass"},
            {"step": "S2", "rules": ["R-010"], "result": "pass"},
            {"step": "S3", "rules": ["R-020", "R-021"], "result": "pass"},
        ],
    }
    ok, info = check(good)
    assert ok, info

    bad = json.loads(json.dumps(good))
    bad["gate_by"] = "LLM_SELF_REPORT"
    bad["ai_role"] = "decide_and_judge"
    bad["human_accept_on_fix"] = False
    bad["steps"][1]["rules"] = ["R-001"]           # 跨步重复 => 未钉引
    bad["steps"][1]["result"] = "skipped"           # 空检查按 gap
    ok2, info2 = check(bad)
    assert not ok2
    for token in ("gate_authority_invalid", "ai_role_invalid", "human_accept_missing",
                  "rule_not_pinned:R-001", "gap_not_pass:S2:skipped"):
        assert token in info2["issues"], (token, info2)
    assert {"step": "S2", "gap": "skipped"} in info2["gaps"]

    bad2 = json.loads(json.dumps(good))
    bad2["steps"][1]["result"] = "fail"
    ok3, info3 = check(bad2)
    assert not ok3
    assert "failure_propagated:S2" in info3["issues"]

    bad3 = json.loads(json.dumps(good))
    bad3["steps"][2]["result"] = "empty"
    ok4, info4 = check(bad3)
    assert not ok4
    assert {"step": "S3", "gap": "empty"} in info4["gaps"]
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
