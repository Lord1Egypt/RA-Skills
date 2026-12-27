#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""十类临床试验数据质量问题 × 三层电子化核查与 ALCOA+ 人机边界（IMP-1224-02）。

纯 stdlib；`--self-test` 输出 SELFTEST OK。
"""
import argparse
import json
import sys

DQ_CLASSES = (
    "critical_missing",
    "out_of_range",
    "logical_contradiction",
    "visit_window_violation",
    "unit_inconsistency",
    "terminology_inconsistency",
    "source_data_discrepancy",
    "duplicate_record",
    "date_error",
    "query_backlog",
)
TIERS = ("entry_realtime_validation", "periodic_batch_cross_table", "human_medical_review")
ALCOA_BOUNDARY = (
    "nd_na_standard_options",
    "hard_error_vs_clinical_warning_split",
    "ai_suggest_or_draft_query_only",
    "no_direct_db_mutation",
    "authorized_review_confirm",
    "traceable_log",
    "prelock_self_check",
)


def check(spec):
    issues = []
    covered = set(spec.get("dq_classes_covered") or [])
    for k in DQ_CLASSES:
        if k not in covered:
            issues.append("dq_class_uncovered:%s" % k)
    tiers = spec.get("check_tiers") or {}
    for t in TIERS:
        if tiers.get(t) is not True:
            issues.append("tier_missing:%s" % t)
    boundary = spec.get("alcoa_boundary") or {}
    for k in ALCOA_BOUNDARY:
        if boundary.get(k) is not True:
            issues.append("boundary_missing:%s" % k)
    roles = spec.get("role_attribution") or {}
    for k in ("dm", "investigator", "cra", "medical_monitor", "sponsor"):
        if not roles.get(k):
            issues.append("role_missing:%s" % k)
    return (not issues), {"issues": issues}


def selftest():
    good = {
        "dq_classes_covered": list(DQ_CLASSES),
        "check_tiers": {k: True for k in TIERS},
        "alcoa_boundary": {k: True for k in ALCOA_BOUNDARY},
        "role_attribution": {k: "assigned" for k in ("dm", "investigator", "cra", "medical_monitor", "sponsor")},
    }
    ok, info = check(good)
    assert ok, info
    bad = json.loads(json.dumps(good))
    bad["dq_classes_covered"].remove("query_backlog")
    bad["check_tiers"]["periodic_batch_cross_table"] = False
    bad["alcoa_boundary"]["no_direct_db_mutation"] = False
    bad["role_attribution"].pop("medical_monitor")
    ok2, info2 = check(bad)
    assert not ok2, info2
    assert "dq_class_uncovered:query_backlog" in info2["issues"]
    assert "tier_missing:periodic_batch_cross_table" in info2["issues"]
    assert "boundary_missing:no_direct_db_mutation" in info2["issues"]
    assert "role_missing:medical_monitor" in info2["issues"]
    print("SELFTEST OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="JSON spec path")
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
