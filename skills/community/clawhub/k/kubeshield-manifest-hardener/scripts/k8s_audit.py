#!/usr/bin/env python3
"""
KubeShield — Local-First Kubernetes Manifest & Pod Security Hardener (Zero Dependencies)

Audits Kubernetes YAML manifests offline for:
  - K8S-001 (CRITICAL): `privileged: true` or `hostNetwork: true` / `hostPID: true`
  - K8S-002 (HIGH): Container image using `:latest` tag
  - K8S-003 (HIGH): Missing `resources.limits` (CPU/memory OOM & noisy-neighbor risk)
  - K8S-004 (HIGH): Missing `runAsNonRoot: true` / `securityContext`
  - K8S-005 (MEDIUM): Missing `livenessProbe` or `readinessProbe`

Usage:
  python scripts/k8s_audit.py --path ./k8s
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

SKIP_DIRS = {".git", "node_modules", ".next", ".venv", "venv"}
LATEST_IMG_RE = re.compile(r"image:\s*[^\s'\"]+:latest\b", re.IGNORECASE)
PRIV_RE = re.compile(r"\b(?:privileged|hostNetwork|hostPID)\s*:\s*true\b", re.IGNORECASE)

PENALTIES = {"CRITICAL": 25, "HIGH": 12, "MEDIUM": 6}
ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}


def audit_k8s(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Path not found: {root}")

    manifests: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            if fname.lower().endswith((".yml", ".yaml")):
                fp = Path(dirpath) / fname
                txt = fp.read_text(encoding="utf-8", errors="ignore")
                if "apiVersion:" in txt and "kind:" in txt:
                    manifests.append(fp)

    findings: List[Dict[str, Any]] = []
    for mf in manifests:
        rel = mf.relative_to(root).as_posix()
        text = mf.read_text(encoding="utf-8", errors="ignore")
        lines = text.splitlines()
        is_workload = any(k in text for k in ("kind: Deployment", "kind: StatefulSet", "kind: DaemonSet", "kind: Pod"))

        for lineno, line in enumerate(lines, start=1):
            if PRIV_RE.search(line):
                findings.append({
                    "rule_id": "K8S-001",
                    "severity": "CRITICAL",
                    "file": rel,
                    "line": lineno,
                    "issue": f"High-privilege pod setting detected: {line.strip()}",
                    "fix": "Set privileged/hostNetwork/hostPID to false unless explicitly required by a system daemon.",
                })
            if LATEST_IMG_RE.search(line):
                findings.append({
                    "rule_id": "K8S-002",
                    "severity": "HIGH",
                    "file": rel,
                    "line": lineno,
                    "issue": "Container image uses mutable `:latest` tag.",
                    "fix": "Pin an immutable semantic version tag or image digest (`@sha256:...`).",
                })

        if is_workload:
            if "limits:" not in text:
                findings.append({"rule_id": "K8S-003", "severity": "HIGH", "file": rel, "line": 1, "issue": "Workload missing `resources.limits` (CPU/memory).", "fix": "Add explicit `resources.requests` and `resources.limits` for cpu & memory."})
            if "runAsNonRoot: true" not in text:
                findings.append({"rule_id": "K8S-004", "severity": "HIGH", "file": rel, "line": 1, "issue": "Workload missing `securityContext.runAsNonRoot: true`.", "fix": "Add `securityContext: { runAsNonRoot: true, allowPrivilegeEscalation: false }`."})
            if "readinessProbe:" not in text or "livenessProbe:" not in text:
                findings.append({"rule_id": "K8S-005", "severity": "MEDIUM", "file": rel, "line": 1, "issue": "Workload missing `livenessProbe` and/or `readinessProbe`.", "fix": "Configure HTTP/TCP readinessProbe and livenessProbe for zero-downtime rollouts."})

    findings.sort(key=lambda x: (ORDER.get(x["severity"], 9), x["file"], x["line"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in ("CRITICAL", "HIGH", "MEDIUM")}
    score = max(0, 100 - sum(counts[k] * PENALTIES[k] for k in counts))
    verdict = "BLOCK_CLUSTER_APPLY" if (counts["CRITICAL"] > 0 or score < 60) else ("HARDEN_MANIFESTS" if (counts["HIGH"] > 0 or score < 85) else "CLUSTER_READY")

    return {
        "target": str(root),
        "manifests_scanned": len(manifests),
        "cluster_readiness_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:40],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="KubeShield — Kubernetes Manifest & Pod Security Hardener")
    parser.add_argument("--path", default=".", help="Path to Kubernetes YAML manifests")
    args = parser.parse_args()
    try:
        report = audit_k8s(args.path)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
