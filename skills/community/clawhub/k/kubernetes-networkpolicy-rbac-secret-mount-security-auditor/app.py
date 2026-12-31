#!/usr/bin/env python3
"""
Kubernetes NetworkPolicy, RBAC & Secret Security Auditor
Zero-dependency, 100% offline Python 3.10+ CIS/NSA Kubernetes security auditor.
Evaluates RBAC bindings, namespace NetworkPolicies, ServiceAccount token automounts,
and secret injection patterns against 6 deterministic rules (K8SSEC-001 to K8SSEC-006).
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


def build_sample_security_spec() -> Dict[str, Any]:
    return {
        "cluster_name": "prod-gke-eu-west1",
        "namespaces": [
            {"name": "payments", "has_default_deny_ingress": False, "has_default_deny_egress": False},
            {"name": "auth", "has_default_deny_ingress": True, "has_default_deny_egress": True},
        ],
        "rbac_bindings": [
            {
                "name": "payments-api-admin-binding",
                "subject": "ServiceAccount:payments/payments-api",
                "role_name": "cluster-admin",
                "verbs": ["*"],
                "resources": ["*"],
                "cluster_wide": True,
            },
            {
                "name": "debug-helper-binding",
                "subject": "ServiceAccount:payments/debug-worker",
                "role_name": "secret-exec-reader",
                "verbs": ["get", "list", "create"],
                "resources": ["secrets", "pods/exec"],
                "cluster_wide": True,
            },
            {
                "name": "auth-readonly-binding",
                "subject": "ServiceAccount:auth/auth-svc",
                "role_name": "configmap-reader",
                "verbs": ["get"],
                "resources": ["configmaps"],
                "cluster_wide": False,
            },
        ],
        "workloads": [
            {
                "name": "payments-api",
                "namespace": "payments",
                "service_account_name": "default",
                "calls_k8s_api": False,
                "automount_service_account_token": True,
                "secrets_via_env_vars": True,
                "uses_external_secret_csi": False,
            },
            {
                "name": "auth-svc",
                "namespace": "auth",
                "service_account_name": "auth-svc",
                "calls_k8s_api": False,
                "automount_service_account_token": False,
                "secrets_via_env_vars": False,
                "uses_external_secret_csi": True,
            },
        ],
    }


def analyze_k8s_security(data: Dict[str, Any]) -> Dict[str, Any]:
    cluster = str(data.get("cluster_name", "Unnamed Cluster"))
    namespaces: List[Dict[str, Any]] = data.get("namespaces", [])
    rbac_bindings: List[Dict[str, Any]] = data.get("rbac_bindings", [])
    workloads: List[Dict[str, Any]] = data.get("workloads", [])

    wildcard_admin_bindings: List[str] = []
    secret_exec_overgrants: List[str] = []
    unisolated_namespaces: List[str] = []
    unneeded_automounts: List[str] = []
    env_secret_workloads: List[str] = []
    default_sa_workloads: List[str] = []

    for b in rbac_bindings:
        b_name = str(b.get("name", "unnamed-binding"))
        role = str(b.get("role_name", "")).lower().strip()
        verbs = {str(v).lower().strip() for v in b.get("verbs", [])}
        resources = {str(r).lower().strip() for r in b.get("resources", [])}
        cluster_wide = bool(b.get("cluster_wide", False))

        if role == "cluster-admin" or ("*" in verbs and "*" in resources):
            wildcard_admin_bindings.append(f"{b_name} ({role or '*:*'})")
        elif cluster_wide and ({"secrets", "pods/exec"}.intersection(resources)):
            secret_exec_overgrants.append(f"{b_name} ({', '.join(sorted(resources))})")

    for ns in namespaces:
        ns_name = str(ns.get("name", "default"))
        deny_in = bool(ns.get("has_default_deny_ingress", False))
        deny_out = bool(ns.get("has_default_deny_egress", False))
        if not deny_in or not deny_out:
            missing = []
            if not deny_in:
                missing.append("ingress")
            if not deny_out:
                missing.append("egress")
            unisolated_namespaces.append(f"{ns_name} (missing default-deny {' & '.join(missing)})")

    for w in workloads:
        fq = f"{w.get('namespace', 'default')}/{w.get('name', 'workload')}"
        sa = str(w.get("service_account_name", "default")).strip()
        calls_api = bool(w.get("calls_k8s_api", False))
        automount = bool(w.get("automount_service_account_token", True))
        env_secrets = bool(w.get("secrets_via_env_vars", False))

        if automount and not calls_api:
            unneeded_automounts.append(fq)
        if env_secrets:
            env_secret_workloads.append(fq)
        if sa in ("", "default"):
            default_sa_workloads.append(fq)

    findings: List[Finding] = []

    if wildcard_admin_bindings:
        findings.append(
            Finding(
                rule_id="K8SSEC-001",
                severity="CRITICAL",
                penalty=25,
                title="Cluster-Admin or Wildcard RBAC Binding Detected",
                detail=f"Over-privileged RBAC bindings grant full cluster control: {', '.join(wildcard_admin_bindings)}.",
                recommendation="Replace cluster-admin and wildcard '*' verbs/resources with namespace-scoped least-privilege Roles.",
            )
        )

    if unisolated_namespaces:
        findings.append(
            Finding(
                rule_id="K8SSEC-002",
                severity="HIGH",
                penalty=15,
                title="Namespace Missing Default-Deny NetworkPolicy",
                detail=f"Namespaces allow unrestricted pod-to-pod lateral traffic: {', '.join(unisolated_namespaces)}.",
                recommendation="Apply a default-deny-all ingress + egress NetworkPolicy in every namespace and explicitly allowlist required flows.",
            )
        )

    if secret_exec_overgrants:
        findings.append(
            Finding(
                rule_id="K8SSEC-003",
                severity="HIGH",
                penalty=15,
                title="Cluster-Wide Secrets Read or pods/exec Over-Grant",
                detail=f"Bindings expose sensitive cluster secrets or remote pod exec: {', '.join(secret_exec_overgrants)}.",
                recommendation="Scope secret access to specific resourceNames in a single namespace and remove pods/exec from automation accounts.",
            )
        )

    if unneeded_automounts:
        findings.append(
            Finding(
                rule_id="K8SSEC-004",
                severity="MEDIUM",
                penalty=10,
                title="Unnecessary ServiceAccount Token Automount Enabled",
                detail=f"Workloads not calling the Kubernetes API still mount SA tokens: {', '.join(unneeded_automounts)}.",
                recommendation="Set automountServiceAccountToken: false on pod specs and ServiceAccounts that do not query the Kubernetes API.",
            )
        )

    if env_secret_workloads:
        findings.append(
            Finding(
                rule_id="K8SSEC-005",
                severity="MEDIUM",
                penalty=10,
                title="Secrets Injected via Plain Environment Variables",
                detail=f"Workloads expose secrets via env vars (visible in crash dumps/procfs): {', '.join(env_secret_workloads)}.",
                recommendation="Mount secrets as read-only tmpfs volumes or use Secrets Store CSI Driver with short-lived rotation.",
            )
        )

    if default_sa_workloads:
        findings.append(
            Finding(
                rule_id="K8SSEC-006",
                severity="LOW",
                penalty=5,
                title="Workload Uses Default Namespace ServiceAccount",
                detail=f"Workloads run under the shared 'default' ServiceAccount: {', '.join(default_sa_workloads)}.",
                recommendation="Create a dedicated ServiceAccount per microservice to isolate RBAC permissions cleanly.",
            )
        )

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (Zero-Trust Hardened Kubernetes Security)"
    elif score >= 75:
        grade = "B (Solid Posture — Minor Isolation Polish)"
    elif score >= 55:
        grade = "C (Lateral Movement & RBAC Exposure)"
    else:
        grade = "D (Critical Cluster-Admin & Secret Compromise Risk)"

    default_deny_yaml = (
        "apiVersion: networking.k8s.io/v1\n"
        "kind: NetworkPolicy\n"
        "metadata:\n"
        "  name: default-deny-all\n"
        "  namespace: payments\n"
        "spec:\n"
        "  podSelector: {}\n"
        "  policyTypes:\n"
        "    - Ingress\n"
        "    - Egress"
    )

    return {
        "cluster_name": cluster,
        "security_score": score,
        "grade": grade,
        "summary": {
            "namespaces_audited": len(namespaces),
            "unisolated_namespaces": len(unisolated_namespaces),
            "rbac_bindings_audited": len(rbac_bindings),
            "wildcard_admin_bindings": len(wildcard_admin_bindings),
            "workloads_audited": len(workloads),
            "env_secret_workloads": len(env_secret_workloads),
        },
        "default_deny_yaml": default_deny_yaml,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# Kubernetes NetworkPolicy, RBAC & Secret Security Audit — {report['cluster_name']}",
        "",
        f"**Cluster Security Score:** `{report['security_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Security Posture Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Namespaces Audited / Unisolated | {s['namespaces_audited']} / {s['unisolated_namespaces']} |",
        f"| RBAC Bindings Audited / Wildcard Admin | {s['rbac_bindings_audited']} / {s['wildcard_admin_bindings']} |",
        f"| Workloads Audited / Plain Env Secrets | {s['workloads_audited']} / {s['env_secret_workloads']} |",
        "",
        "## 2. CIS / NSA Security Findings (`K8SSEC-001` to `K8SSEC-006`)",
    ]
    if not report["findings"]:
        lines.append("- **PASS:** Zero Kubernetes NetworkPolicy, RBAC, or secret-mount security violations detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )

    lines.extend(["", "## 3. Recommended Default-Deny NetworkPolicy YAML", "```yaml", report["default_deny_yaml"], "```"])
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Kubernetes NetworkPolicy, RBAC & Secret Security Auditor...")
    passed = 0

    # Test 1: Hardened zero-trust namespace + least-privilege RBAC -> 100/100
    t1 = build_sample_security_spec()
    t1["namespaces"] = [t1["namespaces"][1]]
    t1["rbac_bindings"] = [t1["rbac_bindings"][2]]
    t1["workloads"] = [t1["workloads"][1]]
    r1 = analyze_k8s_security(t1)
    assert r1["security_score"] == 100, f"Expected 100, got {r1['security_score']} ({r1['findings']})"
    passed += 1
    print("  [PASS] Test 1: Hardened zero-trust namespace & least-privilege RBAC score 100/100")

    # Test 2: Full sample catches all 6 CIS/NSA rules (K8SSEC-001 to K8SSEC-006)
    r2 = analyze_k8s_security(build_sample_security_spec())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"K8SSEC-001", "K8SSEC-002", "K8SSEC-003", "K8SSEC-004", "K8SSEC-005", "K8SSEC-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["security_score"] == 20
    passed += 1
    print("  [PASS] Test 2: All 6 CIS/NSA security rules (K8SSEC-001 to K8SSEC-006) detected accurately")

    # Test 3: Workload that legitimately calls K8s API is NOT flagged by K8SSEC-004
    t3 = build_sample_security_spec()
    t3["namespaces"] = [t3["namespaces"][1]]
    t3["rbac_bindings"] = [t3["rbac_bindings"][2]]
    t3["workloads"] = [{
        "name": "k8s-operator",
        "namespace": "auth",
        "service_account_name": "operator-sa",
        "calls_k8s_api": True,
        "automount_service_account_token": True,
        "secrets_via_env_vars": False,
        "uses_external_secret_csi": True,
    }]
    r3 = analyze_k8s_security(t3)
    assert r3["security_score"] == 100
    passed += 1
    print("  [PASS] Test 3: Legitimate K8s API operator with mounted SA token not falsely flagged")

    # Test 4: Default-deny YAML snippet verified
    assert "kind: NetworkPolicy" in r2["default_deny_yaml"] and "Egress" in r2["default_deny_yaml"]
    passed += 1
    print("  [PASS] Test 4: Default-Deny ingress+egress NetworkPolicy YAML snippet verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "k8s_security_audit.md"
        js_p = tmp / "k8s_security_audit.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "```yaml" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["security_score"] == 20
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON security audit reports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Kubernetes NetworkPolicy, RBAC & Secret Security Auditor (100% Offline)"
    )
    parser.add_argument("--input", type=str, help="Path to input Kubernetes security spec JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample Kubernetes security spec JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_security_spec(), indent=2), encoding="utf-8")
        print(f"Sample Kubernetes security spec written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_k8s_security(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Kubernetes security audit complete: {report['cluster_name']} | Security Score: {report['security_score']}/100 ({report['grade']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
