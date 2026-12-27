#!/usr/bin/env python3
"""
DepUpgrade — Dependency Upgrade Risk & Breaking-Change Planner
Zero-dependency Python 3 analyzer that inspects package.json, lockfiles, and
requirements.txt locally to flag unpinned wildcard/latest versions, volatile 0.x
dependencies, missing lockfiles, high-blast-radius core framework packages,
and git/URL unpinned installs. Outputs a 0-100 Upgrade Safety Score + staged plan.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


CORE_HIGH_BLAST = {
    "next", "react", "react-dom", "vue", "nuxt", "angular", "svelte", "typescript",
    "webpack", "vite", "tailwindcss", "prisma", "@prisma/client", "mongoose", "sequelize",
    "express", "fastapi", "django", "sqlalchemy", "pydantic", "stripe", "openai",
}

DEPRECATED_PACKAGES = {
    "request": "Use native `fetch`, `undici`, or `axios`.",
    "moment": "Use `date-fns`, `dayjs`, or `luxon`.",
    "tslint": "Migrate to `eslint` with `@typescript-eslint`.",
    "node-sass": "Migrate to Dart `sass`.",
    "create-react-app": "Migrate to `vite` or `next`.",
}


def audit_dependencies(root: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    staged_plan: list[dict[str, str]] = []
    total_deps = 0

    pkg_json = root / "package.json"
    req_txt = root / "requirements.txt"

    if pkg_json.is_file():
        has_lock = any((root / lf).is_file() for lf in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb", "bun.lock"))
        if not has_lock:
            findings.append({
                "rule_id": "DEP-001",
                "severity": "CRITICAL",
                "package": "node-project",
                "version": "N/A",
                "issue": "Missing lockfile (`package-lock.json` / `pnpm-lock.yaml` / `yarn.lock`) — builds are non-reproducible.",
                "fix": "Commit a lockfile and use `npm ci` / `pnpm install --frozen-lockfile` in CI.",
            })

        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError:
            data = {}

        for section in ("dependencies", "devDependencies"):
            deps = data.get(section) or {}
            if not isinstance(deps, dict):
                continue
            for name, spec in deps.items():
                total_deps += 1
                s = str(spec).strip()
                low_name = name.lower()

                if s in ("*", "latest", "next", "canary") or s.startswith(("http://", "https://", "git+", "github:")):
                    findings.append({
                        "rule_id": "DEP-002",
                        "severity": "CRITICAL",
                        "package": name,
                        "version": s,
                        "issue": f"Unpinned floating/URL specifier `{s}` can silently pull breaking or malicious releases.",
                        "fix": f"Pin `{name}` to an exact semver or bounded range (e.g., `~x.y.z`).",
                    })
                elif re.match(r"^[~^]?0\.", s):
                    findings.append({
                        "rule_id": "DEP-003",
                        "severity": "MEDIUM",
                        "package": name,
                        "version": s,
                        "issue": f"Pre-1.0 dependency (`{s}`) — minor bumps frequently contain breaking API changes.",
                        "fix": "Pin exact version and review changelog before every update.",
                    })

                if low_name in DEPRECATED_PACKAGES:
                    findings.append({
                        "rule_id": "DEP-004",
                        "severity": "HIGH",
                        "package": name,
                        "version": s,
                        "issue": f"Deprecated/unmaintained package `{name}` detected.",
                        "fix": DEPRECATED_PACKAGES[low_name],
                    })

                if low_name in CORE_HIGH_BLAST:
                    staged_plan.append({
                        "stage": "Stage 2 — Core Framework (Dedicated PR + Full E2E)",
                        "package": f"{name} ({s})",
                        "guidance": "Upgrade individually in its own PR; read official migration guide and verify build + tests.",
                    })

    if req_txt.is_file():
        for raw in req_txt.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or line.startswith("-"):
                continue
            total_deps += 1
            m = re.match(r"^([A-Za-z0-9_.-]+)(.*)$", line)
            if not m:
                continue
            pkg, spec = m.group(1), m.group(2).strip()
            if not spec:
                findings.append({
                    "rule_id": "DEP-005",
                    "severity": "HIGH",
                    "package": pkg,
                    "version": "UNPINNED",
                    "issue": f"Python package `{pkg}` has no version pin in `requirements.txt`.",
                    "fix": f"Pin `{pkg}==<tested-version>` or bounded range `{pkg}>=x.y,<next_major`.",
                })
            elif ">=" in spec and "<" not in spec and "==" not in spec:
                findings.append({
                    "rule_id": "DEP-006",
                    "severity": "MEDIUM",
                    "package": pkg,
                    "version": spec,
                    "issue": f"Open-ended lower bound `{pkg}{spec}` allows unguarded major-version jumps.",
                    "fix": "Add an upper major bound (e.g., `<3.0`) or pin exact versions in a lockfile.",
                })
            if pkg.lower() in CORE_HIGH_BLAST:
                staged_plan.append({
                    "stage": "Stage 2 — Core Python Framework (Dedicated PR)",
                    "package": f"{pkg} ({spec or 'unpinned'})",
                    "guidance": "Test schema/ORM compatibility and run full pytest suite before merging.",
                })

    penalties = {"CRITICAL": 28, "HIGH": 15, "MEDIUM": 7}
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - sum(counts[k] * penalties[k] for k in counts))

    if score >= 85 and counts["CRITICAL"] == 0:
        verdict = "SAFE_TO_UPGRADE"
    elif counts["CRITICAL"] > 0 or score < 55:
        verdict = "HIGH_UPGRADE_RISK"
    else:
        verdict = "STAGE_UPGRADES_CAREFULLY"

    return {
        "project_root": str(root),
        "total_dependencies": total_deps,
        "upgrade_safety_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:40],
        "staged_rollout_plan": staged_plan[:15],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="DepUpgrade — Dependency Upgrade Risk & Breaking-Change Planner")
    parser.add_argument("target", nargs="?", default=".", help="Path to project directory")
    args = parser.parse_args()

    root = Path(args.target).resolve()
    if not root.is_dir():
        print(json.dumps({"error": f"Directory not found: {args.target}"}), file=sys.stderr)
        return 1

    print(json.dumps(audit_dependencies(root), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
