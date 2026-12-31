#!/usr/bin/env python3
"""
Kubernetes HPA, PDB & Multi-AZ Zero-Downtime Auditor
Zero-dependency, 100% offline Python 3.10+ Kubernetes High-Availability & SRE auditor.
Audits Deployments, HPAs, PodDisruptionBudgets, and multi-AZ spreading configs against
6 deterministic availability rules (K8S-001 to K8S-006) with Markdown/JSON reports.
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


def build_sample_cluster() -> Dict[str, Any]:
    return {
        "cluster_name": "prod-eks-us-east-1",
        "workloads": [
            {
                "name": "checkout-api",
                "namespace": "payments",
                "replicas": 1,
                "has_hpa": True,
                "hpa_min_replicas": 1,
                "hpa_max_replicas": 1,
                "has_cpu_requests": False,
                "has_pdb": False,
                "pdb_min_available": "",
                "has_topology_spread_or_anti_affinity": False,
                "has_readiness_probe": True,
                "has_prestop_hook": False,
                "termination_grace_period_seconds": 15,
                "rolling_max_unavailable": 1,
            },
            {
                "name": "auth-gateway",
                "namespace": "core",
                "replicas": 3,
                "has_hpa": True,
                "hpa_min_replicas": 3,
                "hpa_max_replicas": 12,
                "has_cpu_requests": True,
                "has_pdb": True,
                "pdb_min_available": "2",
                "has_topology_spread_or_anti_affinity": True,
                "has_readiness_probe": True,
                "has_prestop_hook": True,
                "termination_grace_period_seconds": 45,
                "rolling_max_unavailable": 0,
            },
        ],
    }


def analyze_cluster(data: Dict[str, Any]) -> Dict[str, Any]:
    cluster_name = str(data.get("cluster_name", "Unnamed Kubernetes Cluster"))
    workloads: List[Dict[str, Any]] = data.get("workloads", [])

    spof_workloads: List[str] = []
    missing_pdb: List[str] = []
    missing_az: List[str] = []
    broken_hpa: List[str] = []
    drain_gaps: List[str] = []
    short_grace: List[str] = []

    workload_matrix: List[Dict[str, Any]] = []

    for w in workloads:
        name = str(w.get("name", "unnamed")).strip()
        ns = str(w.get("namespace", "default")).strip()
        fq = f"{ns}/{name}"
        replicas = int(w.get("replicas") or 0)
        has_hpa = bool(w.get("has_hpa", False))
        hpa_min = int(w.get("hpa_min_replicas") or replicas)
        hpa_max = int(w.get("hpa_max_replicas") or replicas)
        has_cpu_req = bool(w.get("has_cpu_requests", False))
        has_pdb = bool(w.get("has_pdb", False))
        has_az = bool(w.get("has_topology_spread_or_anti_affinity", False))
        has_ready = bool(w.get("has_readiness_probe", False))
        has_prestop = bool(w.get("has_prestop_hook", False))
        grace = int(w.get("termination_grace_period_seconds") or 0)
        max_unavail = int(w.get("rolling_max_unavailable") or 0)

        eff_min = hpa_min if has_hpa else replicas
        is_spof = eff_min < 2 or (replicas > 0 and max_unavail >= replicas)
        if is_spof:
            spof_workloads.append(f"{fq} (min={eff_min}, maxUnavailable={max_unavail})")
        if not has_pdb:
            missing_pdb.append(fq)
        if not has_az:
            missing_az.append(fq)
        if has_hpa and (not has_cpu_req or hpa_max <= hpa_min):
            why = []
            if not has_cpu_req:
                why.append("missing CPU requests")
            if hpa_max <= hpa_min:
                why.append(f"max({hpa_max})<=min({hpa_min})")
            broken_hpa.append(f"{fq} ({', '.join(why)})")
        if not has_ready or not has_prestop:
            miss = []
            if not has_ready:
                miss.append("readinessProbe")
            if not has_prestop:
                miss.append("preStop hook")
            drain_gaps.append(f"{fq} (missing {' & '.join(miss)})")
        if grace < 30:
            short_grace.append(f"{fq} ({grace}s)")

        ha_ready = (
            (not is_spof)
            and has_pdb
            and has_az
            and has_ready
            and has_prestop
            and grace >= 30
            and (not has_hpa or (has_cpu_req and hpa_max > hpa_min))
        )
        workload_matrix.append(
            {
                "workload": fq,
                "replicas": replicas,
                "hpa_range": f"{hpa_min}-{hpa_max}" if has_hpa else "Disabled",
                "has_pdb": has_pdb,
                "multi_az_spread": has_az,
                "graceful_drain": has_ready and has_prestop,
                "grace_period_s": grace,
                "ha_status": "HA_READY" if ha_ready else "AT_RISK",
            }
        )

    findings: List[Finding] = []

    if spof_workloads:
        findings.append(
            Finding(
                rule_id="K8S-001",
                severity="CRITICAL",
                penalty=25,
                title="Single-Replica SPOF or Unsafe Rolling Update",
                detail=f"Workloads risk complete outage during rollouts or node failures: {', '.join(spof_workloads)}.",
                recommendation="Run >=2 replicas (or HPA minReplicas >=2) and set RollingUpdate maxUnavailable: 0 with maxSurge: 1.",
            )
        )

    if missing_pdb:
        findings.append(
            Finding(
                rule_id="K8S-002",
                severity="HIGH",
                penalty=15,
                title="Missing PodDisruptionBudget (PDB)",
                detail=f"Workloads lack PDB protection during cluster upgrades/node drains: {', '.join(missing_pdb)}.",
                recommendation="Attach a PodDisruptionBudget with minAvailable: 1 (or 50%+) for every production service.",
            )
        )

    if missing_az:
        findings.append(
            Finding(
                rule_id="K8S-003",
                severity="HIGH",
                penalty=15,
                title="Missing Multi-AZ Topology Spread / Anti-Affinity",
                detail=f"Workloads lack zone-spreading constraints: {', '.join(missing_az)}.",
                recommendation="Add topologySpreadConstraints across topology.kubernetes.io/zone with maxSkew: 1.",
            )
        )

    if broken_hpa:
        findings.append(
            Finding(
                rule_id="K8S-004",
                severity="MEDIUM",
                penalty=10,
                title="Misconfigured HorizontalPodAutoscaler (HPA)",
                detail=f"HPAs cannot autoscale reliably: {', '.join(broken_hpa)}.",
                recommendation="Define explicit container resources.requests.cpu and ensure maxReplicas > minReplicas.",
            )
        )

    if drain_gaps:
        findings.append(
            Finding(
                rule_id="K8S-005",
                severity="MEDIUM",
                penalty=10,
                title="Missing Readiness Probe or preStop Graceful Drain",
                detail=f"Pods may drop in-flight traffic during rolling deploys: {', '.join(drain_gaps)}.",
                recommendation="Configure readinessProbe and a preStop sleep (5-10s) so kube-proxy removes endpoints before SIGTERM.",
            )
        )

    if short_grace:
        findings.append(
            Finding(
                rule_id="K8S-006",
                severity="LOW",
                penalty=5,
                title="Short terminationGracePeriodSeconds (<30s)",
                detail=f"Workloads may forcibly SIGKILL active requests: {', '.join(short_grace)}.",
                recommendation="Set terminationGracePeriodSeconds >= 45 to cover preStop sleep plus in-flight request completion.",
            )
        )

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (Multi-AZ Zero-Downtime Production Ready)"
    elif score >= 75:
        grade = "B (Solid HA — Minor Drain/Scaling Gaps)"
    elif score >= 55:
        grade = "C (Elevated Rollout & Node-Drain Downtime Risk)"
    else:
        grade = "D (Critical SPOF & Cluster Availability Exposure)"

    remediation_yaml = (
        "apiVersion: policy/v1\n"
        "kind: PodDisruptionBudget\n"
        "metadata:\n"
        "  name: app-pdb\n"
        "spec:\n"
        "  minAvailable: 1\n"
        "  selector:\n"
        "    matchLabels:\n"
        "      app: checkout-api\n"
        "---\n"
        "# Add inside Deployment spec.template.spec:\n"
        "terminationGracePeriodSeconds: 45\n"
        "topologySpreadConstraints:\n"
        "  - maxSkew: 1\n"
        "    topologyKey: topology.kubernetes.io/zone\n"
        "    whenUnsatisfiable: DoNotSchedule\n"
        "    labelSelector:\n"
        "      matchLabels:\n"
        "        app: checkout-api"
    )

    return {
        "cluster_name": cluster_name,
        "availability_score": score,
        "grade": grade,
        "summary": {
            "total_workloads": len(workload_matrix),
            "ha_ready_count": sum(1 for x in workload_matrix if x["ha_status"] == "HA_READY"),
            "at_risk_count": sum(1 for x in workload_matrix if x["ha_status"] != "HA_READY"),
        },
        "workloads": workload_matrix,
        "remediation_yaml": remediation_yaml,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# Kubernetes HPA, PDB & Multi-AZ Zero-Downtime Audit — {report['cluster_name']}",
        "",
        f"**Cluster Availability Score:** `{report['availability_score']}/100` — **{report['grade']}**",
        f"**Workloads:** `{s['ha_ready_count']}/{s['total_workloads']}` HA-Ready | `{s['at_risk_count']}` At-Risk",
        "",
        "## 1. Workload Availability Matrix",
        "| Workload | Replicas | HPA Range | PDB | Multi-AZ Spread | Graceful Drain | Grace (s) | Status |",
        "| --- | ---: | --- | --- | --- | --- | ---: | --- |",
    ]
    for w in report["workloads"]:
        lines.append(
            f"| `{w['workload']}` | {w['replicas']} | {w['hpa_range']} | "
            f"{'YES' if w['has_pdb'] else 'NO'} | {'YES' if w['multi_az_spread'] else 'NO'} | "
            f"{'YES' if w['graceful_drain'] else 'NO'} | {w['grace_period_s']} | **{w['ha_status']}** |"
        )

    lines.extend(["", "## 2. Kubernetes SRE Findings (`K8S-001` to `K8S-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero Kubernetes HA, PDB, or zero-downtime rollout gaps detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )

    lines.extend(["", "## 3. Recommended Zero-Downtime YAML Snippet", "```yaml", report["remediation_yaml"], "```"])
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Kubernetes HPA, PDB & Multi-AZ Zero-Downtime Auditor...")
    passed = 0

    # Test 1: Clean HA workload scores 100/100
    t1 = build_sample_cluster()
    t1["workloads"] = [t1["workloads"][1]]  # Only auth-gateway
    r1 = analyze_cluster(t1)
    assert r1["availability_score"] == 100, f"Expected 100, got {r1['availability_score']} ({r1['findings']})"
    assert r1["summary"]["ha_ready_count"] == 1
    passed += 1
    print("  [PASS] Test 1: Multi-AZ HA workload with PDB, HPA, & preStop scores 100/100")

    # Test 2: Full sample catches all 6 Kubernetes SRE rules (K8S-001 to K8S-006)
    r2 = analyze_cluster(build_sample_cluster())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"K8S-001", "K8S-002", "K8S-003", "K8S-004", "K8S-005", "K8S-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["availability_score"] == 20
    passed += 1
    print("  [PASS] Test 2: All 6 Kubernetes HA rules (K8S-001 to K8S-006) detected on sample cluster")

    # Test 3: Workload status classification check
    assert r2["summary"]["ha_ready_count"] == 1 and r2["summary"]["at_risk_count"] == 1
    passed += 1
    print("  [PASS] Test 3: Per-workload HA_READY vs AT_RISK classification verified")

    # Test 4: YAML remediation snippet contains PodDisruptionBudget & topologySpreadConstraints
    assert "PodDisruptionBudget" in r2["remediation_yaml"]
    assert "topologySpreadConstraints" in r2["remediation_yaml"]
    passed += 1
    print("  [PASS] Test 4: Zero-downtime PDB & topologySpreadConstraints YAML snippet verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "k8s_ha_audit.md"
        js_p = tmp / "k8s_ha_audit.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "```yaml" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["availability_score"] == 20
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON cluster audit reports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Kubernetes HPA, PDB & Multi-AZ Zero-Downtime Auditor (100% Offline)"
    )
    parser.add_argument("--input", type=str, help="Path to input Kubernetes cluster JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample Kubernetes cluster JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_cluster(), indent=2), encoding="utf-8")
        print(f"Sample Kubernetes cluster written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_cluster(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Kubernetes HA audit complete: {report['cluster_name']} | Availability Score: {report['availability_score']}/100 ({report['grade']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
