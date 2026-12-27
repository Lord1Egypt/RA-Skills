#!/usr/bin/env python3
"""
CI-Guard — Local-First GitHub Actions Security & Cost Auditor (Zero Dependencies)

Audits .github/workflows/*.yml|*.yaml files offline for:
  - GHA-001 (CRITICAL): Untrusted ${{ github.event.* }} interpolation inside `run:` (script injection!)
  - GHA-002 (CRITICAL): Overly permissive `permissions: write-all`
  - GHA-003 (HIGH): Unpinned third-party action (`uses: owner/repo@main` or `@master`)
  - GHA-004 (MEDIUM): Job missing `timeout-minutes` (runaway CI billing risk)
  - GHA-005 (MEDIUM): Missing dependency caching (`cache:` or `actions/cache`) on Node/Python setups

Usage:
  python scripts/gha_audit.py --path .
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

INJECTION_RE = re.compile(r"\$\{\{\s*github\.event\.(?:issue|pull_request|comment|head_commit|discussion)\.[^}]*(?:title|body|message|name|ref)[^}]*\}\}", re.IGNORECASE)
UNPINNED_USES_RE = re.compile(r"uses:\s*([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)@(main|master|latest)\b", re.IGNORECASE)
WRITE_ALL_RE = re.compile(r"permissions\s*:\s*write-all\b", re.IGNORECASE)

PENALTIES = {"CRITICAL": 25, "HIGH": 12, "MEDIUM": 6}
ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}


def audit_github_actions(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Path not found: {root}")

    wf_files: List[Path] = []
    gh_dir = root / ".github" / "workflows"
    if gh_dir.exists():
        wf_files = sorted(list(gh_dir.glob("*.yml")) + list(gh_dir.glob("*.yaml")))
    else:
        for p in root.rglob("*.yml"):
            if ".git" not in p.parts and "node_modules" not in p.parts and ("workflow" in str(p).lower() or "jobs:" in p.read_text(encoding="utf-8", errors="ignore")[:500]):
                wf_files.append(p)
        for p in root.rglob("*.yaml"):
            if ".git" not in p.parts and "node_modules" not in p.parts and ("workflow" in str(p).lower() or "jobs:" in p.read_text(encoding="utf-8", errors="ignore")[:500]):
                wf_files.append(p)

    findings: List[Dict[str, Any]] = []

    for wf in wf_files:
        rel = wf.relative_to(root).as_posix()
        text = wf.read_text(encoding="utf-8", errors="ignore")
        lines = text.splitlines()

        has_timeout = "timeout-minutes" in text
        has_setup_lang = ("setup-node" in text) or ("setup-python" in text)
        has_cache = ("cache:" in text) or ("actions/cache" in text)

        for lineno, line in enumerate(lines, start=1):
            if INJECTION_RE.search(line):
                findings.append({
                    "rule_id": "GHA-001",
                    "severity": "CRITICAL",
                    "file": rel,
                    "line": lineno,
                    "issue": "Potential GitHub Actions script injection via untrusted github.event.* interpolation.",
                    "fix": "Pass untrusted event values via an `env:` variable instead of direct `${{ ... }}` inside `run:`.",
                })
            if WRITE_ALL_RE.search(line):
                findings.append({
                    "rule_id": "GHA-002",
                    "severity": "CRITICAL",
                    "file": rel,
                    "line": lineno,
                    "issue": "Workflow grants `permissions: write-all` (violates least privilege).",
                    "fix": "Set top-level `permissions: { contents: read }` and grant minimal scopes per job.",
                })
            m = UNPINNED_USES_RE.search(line)
            if m:
                findings.append({
                    "rule_id": "GHA-003",
                    "severity": "HIGH",
                    "file": rel,
                    "line": lineno,
                    "issue": f"Action '{m.group(1)}@{m.group(2)}' pinned to mutable branch (supply-chain risk).",
                    "fix": f"Pin '{m.group(1)}' to a full 40-character commit SHA or explicit release tag.",
                })

        if not has_timeout:
            findings.append({
                "rule_id": "GHA-004",
                "severity": "MEDIUM",
                "file": rel,
                "line": 1,
                "issue": "Workflow missing `timeout-minutes` (hung jobs can burn up to 6 hours of runner minutes).",
                "fix": "Add `timeout-minutes: 15` (or appropriate bound) to every job.",
            })
        if has_setup_lang and not has_cache:
            findings.append({
                "rule_id": "GHA-005",
                "severity": "MEDIUM",
                "file": rel,
                "line": 1,
                "issue": "Node/Python setup detected without dependency caching (slower CI & higher cost).",
                "fix": "Add `cache: 'npm'` or `cache: 'pip'` to setup-node / setup-python.",
            })

    findings.sort(key=lambda x: (ORDER.get(x["severity"], 9), x["file"], x["line"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in ("CRITICAL", "HIGH", "MEDIUM")}
    score = max(0, 100 - sum(counts[k] * PENALTIES[k] for k in counts))
    verdict = "BLOCK_PIPELINE" if (counts["CRITICAL"] > 0 or score < 60) else ("HARDEN_WORKFLOWS" if (counts["HIGH"] > 0 or score < 85) else "CI_SECURE_AND_LEAN")

    return {
        "target": str(root),
        "workflows_scanned": len(wf_files),
        "ci_safety_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:40],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="CI-Guard — GitHub Actions Security & Cost Auditor")
    parser.add_argument("--path", default=".", help="Repository path to audit")
    args = parser.parse_args()
    try:
        report = audit_github_actions(args.path)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
