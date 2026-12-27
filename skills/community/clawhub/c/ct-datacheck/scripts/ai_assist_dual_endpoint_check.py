#!/usr/bin/env python3
"""AI辅助核查双终点口径与风险警示（IMP-1207-02）。

遗留项清缴：delay_adjusted_log_time / strict_coding_coverage / generative_precompute_risk_note / evidence_guided_priority
"""
from __future__ import annotations

import argparse
import json

REQUIRED = ['delay_adjusted_log_time', 'strict_coding_coverage', 'generative_precompute_risk_note', 'evidence_guided_priority']
GUARD_FLAGS = ['precomputed_summary_without_validation']


def check(payload: dict) -> dict:
    """静态核查清单覆盖与闸门条件。"""
    items = payload.get("items", {})
    flags = payload.get("flags", {})
    missing = [k for k in REQUIRED if not items.get(k)]
    violations = []
    for key in GUARD_FLAGS:
        if flags.get(key, False):
            violations.append("guard_violation:" + key)
    return {
        "required_total": len(REQUIRED),
        "missing": missing,
        "violations": violations,
        "pass": not missing and not violations,
    }


def self_test() -> None:
    good = {"items": {k: True for k in REQUIRED}, "flags": {}}
    r = check(good)
    assert r["pass"] is True, r
    bad = check({"items": {}, "flags": {}})
    assert bad["pass"] is False, bad
    assert len(bad["missing"]) == len(REQUIRED), bad
    if GUARD_FLAGS:
        blocked = check({"items": {k: True for k in REQUIRED},
                         "flags": {GUARD_FLAGS[0]: True}})
        assert blocked["pass"] is False, blocked
        assert "guard_violation:" + GUARD_FLAGS[0] in blocked["violations"], blocked
    print("SELFTEST OK")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="JSON 核查文件路径；省略则运行自测")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.input:
        self_test()
        return
    with open(args.input, encoding="utf-8") as f:
        payload = json.load(f)
    print(json.dumps(check(payload), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
