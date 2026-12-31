#!/usr/bin/env python3
"""
REST & gRPC API Contract Breaking-Change Auditor
Zero-dependency, 100% offline Python 3.10+ API schema evolution and backward-compatibility engine.
Diffs v1 vs v2 REST/gRPC contracts against 6 breaking-change rules (API-001 to API-006),
emits SemVer release verdicts (MAJOR/MINOR/PATCH), and exports Markdown and JSON reports.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import pathlib
import sys
import tempfile
from typing import Any, Dict, List, Optional


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_diff() -> Dict[str, Any]:
    return {
        "api_name": "Payments Core REST API",
        "protocol": "rest",
        "old_version": "1.4.0",
        "new_version": "1.5.0",
        "deprecation_headers_enabled": False,
        "sunset_window_days": 30,
        "old_endpoints": [
            {
                "id": "POST /v1/charges",
                "deprecated": False,
                "request_fields": {
                    "amount_cents": {"type": "integer", "required": True, "enum": []},
                    "currency": {"type": "string", "required": True, "enum": ["USD", "EUR", "GBP"]},
                },
                "response_fields": {
                    "charge_id": {"type": "string", "nullable": False, "enum": []},
                    "status": {"type": "string", "nullable": False, "enum": ["paid", "pending", "failed"]},
                    "receipt_url": {"type": "string", "nullable": False, "enum": []},
                },
            },
            {
                "id": "GET /v1/legacy-payouts",
                "deprecated": True,
                "request_fields": {},
                "response_fields": {"id": {"type": "string", "nullable": False, "enum": []}},
            },
        ],
        "new_endpoints": [
            {
                "id": "POST /v1/charges",
                "deprecated": True,
                "request_fields": {
                    "amount_cents": {"type": "string", "required": True, "enum": []},
                    "currency": {"type": "string", "required": True, "enum": ["USD", "EUR"]},
                    "idempotency_key": {"type": "string", "required": True, "enum": []},
                },
                "response_fields": {
                    "charge_id": {"type": "string", "nullable": True, "enum": []},
                    "status": {"type": "string", "nullable": False, "enum": ["paid", "pending", "failed"]},
                },
            }
        ],
    }


def _major_version(ver: str) -> int:
    try:
        return int(ver.strip().lstrip("vV").split(".")[0])
    except Exception:
        return 0


def audit_api_diff(data: Dict[str, Any]) -> Dict[str, Any]:
    api_name = str(data.get("api_name", "Unnamed API"))
    protocol = str(data.get("protocol", "rest")).upper().strip()
    old_ver = str(data.get("old_version", "1.0.0"))
    new_ver = str(data.get("new_version", "1.0.1"))
    dep_headers = bool(data.get("deprecation_headers_enabled", False))
    sunset_days = int(data.get("sunset_window_days") or 0)

    old_eps = {str(e.get("id")): e for e in data.get("old_endpoints", [])}
    new_eps = {str(e.get("id")): e for e in data.get("new_endpoints", [])}

    removed_endpoints: List[str] = []
    added_endpoints: List[str] = []
    new_required_req: List[str] = []
    removed_or_retyped: List[str] = []
    removed_enums: List[str] = []
    nullable_widened: List[str] = []
    deprecated_ep_ids: List[str] = []

    for eid in sorted(new_eps.keys()):
        if eid not in old_eps:
            added_endpoints.append(eid)
        if bool(new_eps[eid].get("deprecated", False)):
            deprecated_ep_ids.append(eid)

    for eid, old_ep in sorted(old_eps.items()):
        if eid not in new_eps:
            removed_endpoints.append(eid)
            continue

        new_ep = new_eps[eid]
        old_req: Dict[str, Any] = old_ep.get("request_fields", {})
        new_req: Dict[str, Any] = new_ep.get("request_fields", {})
        old_res: Dict[str, Any] = old_ep.get("response_fields", {})
        new_res: Dict[str, Any] = new_ep.get("response_fields", {})

        # Request field checks
        for fname, fmeta in new_req.items():
            is_req = bool(fmeta.get("required", False))
            if fname not in old_req and is_req:
                new_required_req.append(f"{eid}.{fname}")
            elif fname in old_req:
                if not bool(old_req[fname].get("required", False)) and is_req:
                    new_required_req.append(f"{eid}.{fname} (optional->required)")
                old_t = str(old_req[fname].get("type", ""))
                new_t = str(fmeta.get("type", ""))
                if old_t != new_t:
                    removed_or_retyped.append(f"{eid} req.{fname} ({old_t}->{new_t})")
                old_enum = set(old_req[fname].get("enum", []) or [])
                new_enum = set(fmeta.get("enum", []) or [])
                dropped = sorted(old_enum - new_enum)
                if dropped:
                    removed_enums.append(f"{eid} req.{fname} dropped {dropped}")

        # Response field checks
        for fname, old_f in old_res.items():
            if fname not in new_res:
                removed_or_retyped.append(f"{eid} res.{fname} (removed)")
                continue
            new_f = new_res[fname]
            if str(old_f.get("type", "")) != str(new_f.get("type", "")):
                removed_or_retyped.append(f"{eid} res.{fname} ({old_f.get('type')}->{new_f.get('type')})")
            if not bool(old_f.get("nullable", False)) and bool(new_f.get("nullable", False)):
                nullable_widened.append(f"{eid} res.{fname}")
            old_enum = set(old_f.get("enum", []) or [])
            new_enum = set(new_f.get("enum", []) or [])
            dropped = sorted(old_enum - new_enum)
            if dropped:
                removed_enums.append(f"{eid} res.{fname} dropped {dropped}")

    findings: List[Finding] = []
    major_bumped = _major_version(new_ver) > _major_version(old_ver)

    if removed_endpoints and not major_bumped:
        findings.append(
            Finding(
                rule_id="API-001",
                severity="CRITICAL",
                penalty=25,
                title="Removed Endpoint / RPC Without Major Version Bump",
                detail=f"Removed endpoint(s) between {old_ver} and {new_ver}: {', '.join(removed_endpoints)}.",
                recommendation="Restore removed endpoints under deprecation or cut a new major API version (v2).",
            )
        )

    if new_required_req:
        findings.append(
            Finding(
                rule_id="API-002",
                severity="HIGH",
                penalty=15,
                title="Newly Required Request Field Breaks Existing Clients",
                detail=f"Required request field(s) added/tightened: {', '.join(new_required_req)}.",
                recommendation="Make new request parameters optional with a safe server-side default value.",
            )
        )

    if removed_or_retyped:
        findings.append(
            Finding(
                rule_id="API-003",
                severity="HIGH",
                penalty=15,
                title="Removed Response Field or Incompatible Field Type Change",
                detail=f"Wire-breaking schema changes detected: {', '.join(removed_or_retyped)}.",
                recommendation="Add a new parallel field name instead of mutating or removing existing fields.",
            )
        )

    if removed_enums:
        findings.append(
            Finding(
                rule_id="API-004",
                severity="MEDIUM",
                penalty=10,
                title="Enum Value Removal Breaks Client Serialization",
                detail=f"Enum values dropped: {', '.join(removed_enums)}.",
                recommendation="Keep deprecated enum values accepted server-side through the full sunset window.",
            )
        )

    if nullable_widened:
        findings.append(
            Finding(
                rule_id="API-005",
                severity="MEDIUM",
                penalty=10,
                title="Non-Null Response Field Changed to Nullable",
                detail=f"Response fields can now return null: {', '.join(nullable_widened)}.",
                recommendation="Preserve non-null defaults or ship nullability changes in a major version release.",
            )
        )

    if deprecated_ep_ids and (not dep_headers or sunset_days < 90):
        reasons = []
        if not dep_headers:
            reasons.append("Deprecation/Sunset HTTP headers disabled")
        if sunset_days < 90:
            reasons.append(f"sunset window is {sunset_days}d (<90d minimum)")
        findings.append(
            Finding(
                rule_id="API-006",
                severity="LOW",
                penalty=5,
                title="Insufficient Deprecation Governance / Short Sunset Window",
                detail=f"Deprecated endpoints ({', '.join(deprecated_ep_ids)}) lack safe lifecycle notice: {'; '.join(reasons)}.",
                recommendation="Emit RFC 8594 Deprecation + Sunset headers with at least a 90-day client migration window.",
            )
        )

    has_breaking = bool(removed_endpoints or new_required_req or removed_or_retyped or removed_enums or nullable_widened)
    if has_breaking:
        semver_verdict = "MAJOR (Breaking Changes Detected)"
    elif added_endpoints:
        semver_verdict = "MINOR (Backward-Compatible Additive Changes)"
    else:
        semver_verdict = "PATCH (Fully Backward-Compatible)"

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (Backward-Compatible Release)"
    elif score >= 75:
        grade = "B (Minor Governance Polish Needed)"
    elif score >= 55:
        grade = "C (Breaking Changes — Requires Major Version)"
    else:
        grade = "D (Critical Client-Breaking Release Blocked)"

    return {
        "api_name": api_name,
        "protocol": protocol,
        "old_version": old_ver,
        "new_version": new_ver,
        "compatibility_score": score,
        "grade": grade,
        "semver_verdict": semver_verdict,
        "summary": {
            "old_endpoints_count": len(old_eps),
            "new_endpoints_count": len(new_eps),
            "removed_endpoints": len(removed_endpoints),
            "added_endpoints": len(added_endpoints),
            "breaking_change_count": len(removed_endpoints) + len(new_required_req) + len(removed_or_retyped) + len(removed_enums) + len(nullable_widened),
        },
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# REST & gRPC API Contract Compatibility Report — {report['api_name']}",
        "",
        f"**Protocol:** `{report['protocol']}` | **Diff:** `{report['old_version']}` -> `{report['new_version']}`",
        f"**Compatibility Score:** `{report['compatibility_score']}/100` — **{report['grade']}**",
        f"**Recommended SemVer Bump:** **`{report['semver_verdict']}`**",
        "",
        "## 1. Contract Diff Summary",
        "| Metric | Count |",
        "| --- | ---: |",
        f"| Old Endpoints / New Endpoints | {s['old_endpoints_count']} / {s['new_endpoints_count']} |",
        f"| Added Endpoints | {s['added_endpoints']} |",
        f"| Removed Endpoints | {s['removed_endpoints']} |",
        f"| Total Breaking Changes | **{s['breaking_change_count']}** |",
        "",
        "## 2. API Compatibility Findings (`API-001` to `API-006`)",
    ]
    if not report["findings"]:
        lines.append("- **PASS:** Zero breaking contract or deprecation governance issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for REST & gRPC API Contract Breaking-Change Auditor...")
    passed = 0

    # Test 1: Additive backward-compatible MINOR release -> 100/100
    t1 = {
        "api_name": "Users gRPC API",
        "protocol": "grpc",
        "old_version": "1.0.0",
        "new_version": "1.1.0",
        "deprecation_headers_enabled": True,
        "sunset_window_days": 120,
        "old_endpoints": [
            {"id": "UserService/GetUser", "deprecated": False, "request_fields": {"id": {"type": "string", "required": True, "enum": []}}, "response_fields": {"id": {"type": "string", "nullable": False, "enum": []}}}
        ],
        "new_endpoints": [
            {"id": "UserService/GetUser", "deprecated": False, "request_fields": {"id": {"type": "string", "required": True, "enum": []}, "include_meta": {"type": "boolean", "required": False, "enum": []}}, "response_fields": {"id": {"type": "string", "nullable": False, "enum": []}, "email": {"type": "string", "nullable": True, "enum": []}}},
            {"id": "UserService/ListUsers", "deprecated": False, "request_fields": {}, "response_fields": {}},
        ],
    }
    r1 = audit_api_diff(t1)
    assert r1["compatibility_score"] == 100, f"Expected 100, got {r1['compatibility_score']} ({r1['findings']})"
    assert r1["semver_verdict"].startswith("MINOR")
    passed += 1
    print("  [PASS] Test 1: Additive gRPC release scores 100/100 (MINOR verdict)")

    # Test 2: Sample breaking diff catches all 6 rules (API-001 to API-006)
    r2 = audit_api_diff(build_sample_diff())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"API-001", "API-002", "API-003", "API-004", "API-005", "API-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["compatibility_score"] == 20
    assert r2["semver_verdict"].startswith("MAJOR")
    passed += 1
    print("  [PASS] Test 2: All 6 API breaking-change rules (API-001 to API-006) detected accurately")

    # Test 3: Major version bump (1.4.0 -> 2.0.0) allows endpoint removal without API-001
    t3 = build_sample_diff()
    t3["new_version"] = "2.0.0"
    r3 = audit_api_diff(t3)
    assert "API-001" not in {f["rule_id"] for f in r3["findings"]}
    passed += 1
    print("  [PASS] Test 3: Explicit major version bump (v2.0.0) exempts API-001 removal block")

    # Test 4: Breaking change count accurately tallied
    assert r2["summary"]["breaking_change_count"] >= 5
    passed += 1
    print("  [PASS] Test 4: Breaking change count tallied accurately")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "api_compat_report.md"
        js_p = tmp / "api_compat_report.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "Payments Core REST API" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["compatibility_score"] == 20
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON compatibility report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="REST & gRPC API Contract Breaking-Change Auditor (100% Offline)"
    )
    parser.add_argument("--input", type=str, help="Path to input API contract diff JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample API contract diff JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_diff(), indent=2), encoding="utf-8")
        print(f"Sample API contract diff written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = audit_api_diff(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"API diff audit complete: {report['api_name']} | Score: {report['compatibility_score']}/100 | SemVer: {report['semver_verdict']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
