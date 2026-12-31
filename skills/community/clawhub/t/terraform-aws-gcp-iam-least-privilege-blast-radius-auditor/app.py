#!/usr/bin/env python3
"""
Terraform, AWS & GCP IAM Least-Privilege Auditor
Zero-dependency, 100% offline Python 3.10+ Cloud Security & IAM Blast-Radius engine.
Audits AWS/GCP/Terraform IAM policies, trust relationships, storage ACLs, and key hygiene
against 6 deterministic rules (IAM-001 to IAM-006) with Markdown and JSON reports.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import pathlib
import sys
import tempfile
from typing import Any, Dict, List, Optional, Set

ESCALATION_ACTIONS: Set[str] = {
    "iam:passrole",
    "iam:attachrolepolicy",
    "iam:attachuserpolicy",
    "iam:putrolepolicy",
    "iam:putuserpolicy",
    "iam:createpolicyversion",
    "iam:updateassumerolepolicy",
    "iam.serviceaccountkeys.create",
    "roles/iam.securityadmin",
    "roles/iam.serviceaccounttokenCreator".lower(),
}

PRIMITIVE_ADMIN_ROLES: Set[str] = {
    "roles/owner",
    "administratoraccess",
}


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_inventory() -> Dict[str, Any]:
    return {
        "environment_name": "Acme Production Multi-Cloud (AWS + GCP)",
        "principals": [
            {
                "name": "ci-deploy-bot",
                "cloud": "aws",
                "type": "iam_role",
                "has_permission_boundary": False,
                "access_key_age_days": 145,
                "days_since_last_used": 2,
                "trust_policy": {
                    "principal": "*",
                    "external_id_required": False,
                    "mfa_required": False,
                },
                "statements": [
                    {"effect": "Allow", "actions": ["*"], "resources": ["*"]},
                    {"effect": "Allow", "actions": ["iam:PassRole", "lambda:CreateFunction"], "resources": ["*"]},
                ],
            },
            {
                "name": "legacy-analytics-sa",
                "cloud": "gcp",
                "type": "service_account",
                "has_permission_boundary": False,
                "access_key_age_days": 0,
                "days_since_last_used": 95,
                "trust_policy": {
                    "principal": "serviceAccount:analytics@acme.iam.gserviceaccount.com",
                    "external_id_required": True,
                    "mfa_required": True,
                },
                "statements": [
                    {"effect": "Allow", "actions": ["roles/owner"], "resources": ["projects/acme-prod"]},
                ],
            },
            {
                "name": "app-readonly-worker",
                "cloud": "aws",
                "type": "iam_role",
                "has_permission_boundary": True,
                "access_key_age_days": 0,
                "days_since_last_used": 1,
                "trust_policy": {
                    "principal": "arn:aws:iam::123456789012:root",
                    "external_id_required": True,
                    "mfa_required": True,
                },
                "statements": [
                    {"effect": "Allow", "actions": ["s3:GetObject"], "resources": ["arn:aws:s3:::acme-app-assets/*"]},
                ],
            },
        ],
        "storage_buckets": [
            {"name": "acme-customer-exports", "cloud": "aws", "public_access_blocked": False, "public_members": ["allUsers"]},
            {"name": "acme-app-assets", "cloud": "aws", "public_access_blocked": True, "public_members": []},
        ],
    }


def analyze_iam(data: Dict[str, Any]) -> Dict[str, Any]:
    env_name = str(data.get("environment_name", "Unnamed Cloud Environment"))
    principals: List[Dict[str, Any]] = data.get("principals", [])
    buckets: List[Dict[str, Any]] = data.get("storage_buckets", [])

    wildcard_admins: List[str] = []
    escalation_principals: List[str] = []
    unsafe_trusts: List[str] = []
    stale_keys: List[str] = []
    unused_or_unbounded: List[str] = []

    principal_matrix: List[Dict[str, Any]] = []

    for p in principals:
        p_name = str(p.get("name", "unnamed_principal")).strip()
        cloud = str(p.get("cloud", "aws")).lower().strip()
        p_type = str(p.get("type", "iam_role")).strip()
        has_boundary = bool(p.get("has_permission_boundary", False))
        key_age = int(p.get("access_key_age_days") or 0)
        unused_days = int(p.get("days_since_last_used") or 0)
        trust = p.get("trust_policy", {}) or {}
        statements: List[Dict[str, Any]] = p.get("statements", [])

        is_admin = False
        has_escalation = False
        high_priv = False

        for st in statements:
            effect = str(st.get("effect", "Allow")).lower().strip()
            if effect != "allow":
                continue
            actions = [str(a).lower().strip() for a in st.get("actions", [])]
            resources = [str(r).strip() for r in st.get("resources", [])]

            has_wildcard_res = any(r == "*" or r.endswith(":*") for r in resources)
            has_wildcard_act = any(a in ("*", "*:*") for a in actions)
            has_prim_admin = any(a in PRIMITIVE_ADMIN_ROLES for a in actions)

            if (has_wildcard_act and has_wildcard_res) or has_prim_admin:
                is_admin = True
                high_priv = True
            if any(a in ESCALATION_ACTIONS for a in actions) or any(a.startswith("iam:*") for a in actions):
                has_escalation = True
                high_priv = True

        if is_admin:
            wildcard_admins.append(f"{p_name} ({cloud.upper()})")
        if has_escalation and not has_boundary:
            escalation_principals.append(f"{p_name} ({cloud.upper()})")

        t_princ = str(trust.get("principal", "")).strip()
        ext_id = bool(trust.get("external_id_required", True))
        mfa_req = bool(trust.get("mfa_required", True))
        if t_princ == "*" or (not ext_id and not mfa_req):
            reason = "Principal='*'" if t_princ == "*" else "missing ExternalId & MFA condition"
            unsafe_trusts.append(f"{p_name} ({reason})")

        if key_age > 90:
            stale_keys.append(f"{p_name} ({key_age}d)")

        if high_priv and (not has_boundary or unused_days > 60):
            why = []
            if not has_boundary:
                why.append("no permission boundary")
            if unused_days > 60:
                why.append(f"unused {unused_days}d")
            unused_or_unbounded.append(f"{p_name} ({', '.join(why)})")

        if is_admin:
            blast = "CRITICAL"
        elif has_escalation or t_princ == "*":
            blast = "HIGH"
        elif key_age > 90 or unused_days > 60:
            blast = "MEDIUM"
        else:
            blast = "LOW"

        principal_matrix.append(
            {
                "name": p_name,
                "cloud": cloud.upper(),
                "type": p_type,
                "blast_radius": blast,
                "is_wildcard_admin": is_admin,
                "has_escalation_path": has_escalation,
                "has_permission_boundary": has_boundary,
                "access_key_age_days": key_age,
                "days_since_last_used": unused_days,
            }
        )

    # Check storage buckets
    public_buckets: List[str] = []
    for b in buckets:
        b_name = str(b.get("name", "unnamed_bucket")).strip()
        blocked = bool(b.get("public_access_blocked", True))
        pub_members = [str(m) for m in b.get("public_members", []) if str(m).strip()]
        if not blocked or any(m.lower() in ("allusers", "allauthenticatedusers", "*") for m in pub_members):
            public_buckets.append(b_name)

    # 6 IAM Security Rules (IAM-001 to IAM-006)
    findings: List[Finding] = []

    if wildcard_admins:
        findings.append(
            Finding(
                rule_id="IAM-001",
                severity="CRITICAL",
                penalty=25,
                title="Wildcard Administrator Access Granted",
                detail=f"Principals hold unrestricted admin (*:* / roles/owner) permissions: {', '.join(wildcard_admins)}.",
                recommendation="Replace wildcard/primitive roles with scoped service-specific actions and explicit resource ARNs.",
            )
        )

    if escalation_principals:
        findings.append(
            Finding(
                rule_id="IAM-002",
                severity="HIGH",
                penalty=15,
                title="Privilege Escalation Permissions Without Boundary",
                detail=f"Principals carry escalation actions (e.g., iam:PassRole, AttachRolePolicy) without a permission boundary: {', '.join(escalation_principals)}.",
                recommendation="Restrict iam:PassRole to explicit role ARNs and attach a mandatory IAM Permission Boundary.",
            )
        )

    if unsafe_trusts:
        findings.append(
            Finding(
                rule_id="IAM-003",
                severity="HIGH",
                penalty=15,
                title="Overly Permissive Role Trust / Confused-Deputy Risk",
                detail=f"Unsafe trust policies detected: {', '.join(unsafe_trusts)}.",
                recommendation="Scope trust Principal to explicit account/OIDC ARNs and require sts:ExternalId or aws:MultiFactorAuthPresent.",
            )
        )

    if public_buckets:
        findings.append(
            Finding(
                rule_id="IAM-004",
                severity="MEDIUM",
                penalty=10,
                title="Publicly Exposed Cloud Storage Bucket",
                detail=f"Storage buckets lack Public Access Block or grant allUsers/public access: {', '.join(public_buckets)}.",
                recommendation="Enable S3 Block Public Access / GCS uniform bucket-level access and remove allUsers bindings immediately.",
            )
        )

    if stale_keys:
        findings.append(
            Finding(
                rule_id="IAM-005",
                severity="MEDIUM",
                penalty=10,
                title="Long-Lived Static Access Keys (>90 Days)",
                detail=f"Static credentials exceed 90-day rotation limit: {', '.join(stale_keys)}.",
                recommendation="Migrate CI/CD and workloads to short-lived OIDC Workload Identity Federation and revoke static keys.",
            )
        )

    if unused_or_unbounded:
        findings.append(
            Finding(
                rule_id="IAM-006",
                severity="LOW",
                penalty=5,
                title="Unused or Unbounded High-Privilege Principals",
                detail=f"High-privilege identities missing permission boundaries or idle >60 days: {', '.join(unused_or_unbounded)}.",
                recommendation="Decommission idle roles/service accounts and enforce permission boundaries across all automation identities.",
            )
        )

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (Zero-Trust Least-Privilege Posture)"
    elif score >= 75:
        grade = "B (Solid IAM — Minor Hygiene Gaps)"
    elif score >= 55:
        grade = "C (Elevated Blast-Radius Exposure)"
    else:
        grade = "D (Critical Privilege Escalation & Admin Risk)"

    return {
        "environment_name": env_name,
        "least_privilege_score": score,
        "grade": grade,
        "summary": {
            "total_principals": len(principal_matrix),
            "critical_blast_principals": sum(1 for x in principal_matrix if x["blast_radius"] == "CRITICAL"),
            "high_blast_principals": sum(1 for x in principal_matrix if x["blast_radius"] == "HIGH"),
            "public_buckets_count": len(public_buckets),
            "stale_keys_count": len(stale_keys),
        },
        "principals": principal_matrix,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# Terraform, AWS & GCP IAM Least-Privilege Audit — {report['environment_name']}",
        "",
        f"**Least-Privilege Security Score:** `{report['least_privilege_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Cloud IAM Posture Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total Principals Audited | {s['total_principals']} |",
        f"| CRITICAL Blast-Radius Principals | {s['critical_blast_principals']} |",
        f"| HIGH Blast-Radius Principals | {s['high_blast_principals']} |",
        f"| Public Storage Buckets | {s['public_buckets_count']} |",
        f"| Stale Static Keys (>90d) | {s['stale_keys_count']} |",
        "",
        "## 2. Principal Blast-Radius Matrix",
        "| Principal | Cloud | Type | Blast Radius | Wildcard Admin | Escalation Path | Boundary | Key Age (d) |",
        "| --- | --- | --- | --- | --- | --- | --- | ---: |",
    ]
    for p in report["principals"]:
        lines.append(
            f"| `{p['name']}` | {p['cloud']} | `{p['type']}` | **{p['blast_radius']}** | "
            f"{'YES' if p['is_wildcard_admin'] else 'No'} | {'YES' if p['has_escalation_path'] else 'No'} | "
            f"{'Yes' if p['has_permission_boundary'] else 'NO'} | {p['access_key_age_days']} |"
        )

    lines.extend(["", "## 3. IAM Security Findings (`IAM-001` to `IAM-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero IAM least-privilege or blast-radius violations detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Terraform, AWS & GCP IAM Least-Privilege Auditor...")
    passed = 0

    # Test 1: Clean least-privilege inventory -> 100/100
    t1 = build_sample_inventory()
    t1["principals"] = [t1["principals"][2]]  # Only app-readonly-worker
    t1["storage_buckets"] = [t1["storage_buckets"][1]]  # Only private bucket
    r1 = analyze_iam(t1)
    assert r1["least_privilege_score"] == 100, f"Expected 100, got {r1['least_privilege_score']} ({r1['findings']})"
    assert r1["principals"][0]["blast_radius"] == "LOW"
    passed += 1
    print("  [PASS] Test 1: Least-privilege AWS role & private bucket score 100/100 (LOW blast radius)")

    # Test 2: Full sample catches all 6 IAM rules (IAM-001 to IAM-006)
    r2 = analyze_iam(build_sample_inventory())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"IAM-001", "IAM-002", "IAM-003", "IAM-004", "IAM-005", "IAM-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["least_privilege_score"] == 20
    passed += 1
    print("  [PASS] Test 2: All 6 cloud IAM security rules (IAM-001 to IAM-006) detected accurately")

    # Test 3: Blast-radius classification check
    assert r2["summary"]["critical_blast_principals"] == 2
    assert r2["summary"]["public_buckets_count"] == 1
    passed += 1
    print("  [PASS] Test 3: CRITICAL blast-radius & public storage bucket counts verified")

    # Test 4: Deny statements are NOT falsely flagged as Allow admin grants
    t4 = {
        "environment_name": "Deny Guard Test",
        "principals": [
            {
                "name": "guarded-role",
                "cloud": "aws",
                "type": "iam_role",
                "has_permission_boundary": True,
                "access_key_age_days": 0,
                "days_since_last_used": 5,
                "trust_policy": {"principal": "arn:aws:iam::111122223333:root", "external_id_required": True, "mfa_required": True},
                "statements": [{"effect": "Deny", "actions": ["*"], "resources": ["*"]}],
            }
        ],
        "storage_buckets": [],
    }
    r4 = analyze_iam(t4)
    assert r4["least_privilege_score"] == 100
    passed += 1
    print("  [PASS] Test 4: Explicit Deny *:* guardrails are not falsely flagged")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "iam_audit_report.md"
        js_p = tmp / "iam_audit_report.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "Principal Blast-Radius Matrix" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["least_privilege_score"] == 20
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON audit report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Terraform, AWS & GCP IAM Least-Privilege Auditor (100% Offline)"
    )
    parser.add_argument("--input", type=str, help="Path to input IAM inventory JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample IAM inventory JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_inventory(), indent=2), encoding="utf-8")
        print(f"Sample IAM inventory written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_iam(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"IAM audit complete: {report['environment_name']} | Least-Privilege Score: {report['least_privilege_score']}/100 ({report['grade']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
