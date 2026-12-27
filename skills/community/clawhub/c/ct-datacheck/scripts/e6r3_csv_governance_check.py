#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ICH E6(R3) / CDE 2026 第 44 号 ALCOA++ 计算机化系统核查（IMP-1223-03）。

六检查点 + 变更三问 + AI 预填对账校验与授权复核确认留痕。
纯 stdlib；`--self-test` 输出 SELFTEST OK。
"""
import argparse
import json
import sys

CHECKPOINTS = ("urs_defined", "csv_uat_risk_proportionate", "least_privilege_one_account",
               "audit_trail_immutable", "change_control_before_release", "backup_restore_drill")
CHANGE_QUESTIONS = ("why", "who_approved", "how_verified")


def check(sysinfo):
    issues = []
    cp = sysinfo.get("checkpoints") or {}
    for k in CHECKPOINTS:
        if cp.get(k) is not True:
            issues.append("checkpoint_missing:%s" % k)
    ch = sysinfo.get("change_control") or {}
    for q in CHANGE_QUESTIONS:
        if not ch.get(q):
            issues.append("change_question_missing:%s" % q)
    ai = sysinfo.get("ai_prefill") or {}
    if ai.get("enabled") is True:
        for k in ("reconciliation_check", "authorized_review_confirm", "traceable_log"):
            if ai.get(k) is not True:
                issues.append("ai_prefill_missing:%s" % k)
    if sysinfo.get("alcoa_plus_plus_traceability") is not True:
        issues.append("missing_alcoa_plus_plus_traceability")
    for k in ("critical_quality_factors", "cross_system_reconciliation"):
        if sysinfo.get(k) is not True:
            issues.append("self_check_missing:%s" % k)
    return (not issues), {"issues": issues}


def selftest():
    good = {
        "checkpoints": {k: True for k in CHECKPOINTS},
        "change_control": {"why": "eCRF 版本升级", "who_approved": "变更控制小组", "how_verified": "UAT 回归通过"},
        "ai_prefill": {"enabled": True, "reconciliation_check": True,
                       "authorized_review_confirm": True, "traceable_log": True},
        "alcoa_plus_plus_traceability": True,
        "critical_quality_factors": True,
        "cross_system_reconciliation": True,
    }
    ok, info = check(good)
    assert ok, info
    bad = dict(good)
    bad["checkpoints"] = dict(good["checkpoints"], audit_trail_immutable=False)
    bad["ai_prefill"] = dict(good["ai_prefill"], authorized_review_confirm=False)
    bad["change_control"] = {"why": "范围校验调整"}
    ok2, info2 = check(bad)
    assert not ok2, info2
    assert "checkpoint_missing:audit_trail_immutable" in info2["issues"]
    assert "ai_prefill_missing:authorized_review_confirm" in info2["issues"]
    assert "change_question_missing:who_approved" in info2["issues"]
    print("SELFTEST OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="JSON system spec")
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
