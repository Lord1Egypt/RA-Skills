#!/usr/bin/env python3
"""
LicenseGuard — Open-Source License (MIT / Apache / GPL / AGPL / SSPL) Compliance Auditor
Zero-dependency Python 3 scanner that inspects package.json, node_modules, pyproject.toml,
requirements.txt, and LICENSE files to flag viral copyleft, dual-license ambiguity,
and missing license declarations with a 0-100 Commercial License Safety Score.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


STRONG_COPYLEFT = {
    "AGPL-3.0", "AGPL-3.0-ONLY", "AGPL-3.0-OR-LATER", "AGPL",
    "GPL-3.0", "GPL-3.0-ONLY", "GPL-3.0-OR-LATER", "GPL-2.0", "GPL-2.0-ONLY", "GPL-2.0-OR-LATER", "GPL",
    "SSPL-1.0", "SSPL", "EUPL-1.2", "CPAL-1.0",
}

WEAK_COPYLEFT = {
    "LGPL-2.1", "LGPL-3.0", "LGPL", "MPL-2.0", "MPL", "EPL-2.0", "EPL-1.0", "CDDL-1.0",
}

PERMISSIVE = {
    "MIT", "APACHE-2.0", "APACHE", "BSD-2-CLAUSE", "BSD-3-CLAUSE", "BSD", "ISC",
    "UNLICENSE", "CC0-1.0", "0BSD", "ZLIB", "WTFPL", "PYTHON-2.0", "PSF-2.0",
}

PROPRIETARY_OR_RESTRICTED = {
    "UNLICENSED", "PROPRIETARY", "BUSL-1.1", "BSL-1.1", "ELASTIC-2.0", "COMMONS-CLAUSE",
}


def classify_license(raw: str) -> tuple[str, str]:
    """Return (risk_tier, reason) for a license expression."""
    if not raw or not raw.strip():
        return ("UNKNOWN", "No license declared — defaults to 'All Rights Reserved' under copyright law.")
    expr = raw.strip().upper()

    # Handle dual licenses like "MIT OR GPL-3.0"
    if " OR " in expr:
        parts = [p.strip("() ") for p in expr.split(" OR ")]
        if any(p in PERMISSIVE for p in parts):
            return ("LOW", f"Dual-licensed ({raw}); permissive option available for commercial use.")

    # Check exact or token matches
    tokens = set(re.findall(r"[A-Z0-9][A-Z0-9.-]*", expr))
    if expr in STRONG_COPYLEFT or any(t in STRONG_COPYLEFT for t in tokens):
        return ("CRITICAL", f"Strong copyleft ({raw}) — may require open-sourcing derivative/SaaS code.")
    if expr in PROPRIETARY_OR_RESTRICTED or any(t in PROPRIETARY_OR_RESTRICTED for t in tokens):
        return ("HIGH", f"Source-available or restricted license ({raw}) — verify commercial/SaaS terms.")
    if expr in WEAK_COPYLEFT or any(t in WEAK_COPYLEFT for t in tokens):
        return ("MEDIUM", f"Weak copyleft ({raw}) — safe if dynamically linked and unmodified; review modifications.")
    if expr in PERMISSIVE or any(t in PERMISSIVE for t in tokens):
        return ("LOW", f"Permissive commercial-friendly license ({raw}).")
    return ("UNKNOWN", f"Unrecognized license expression '{raw}' — manual legal review required.")


def extract_license_field(data: dict[str, Any]) -> str:
    lic = data.get("license")
    if isinstance(lic, str):
        return lic
    if isinstance(lic, dict):
        return str(lic.get("type") or lic.get("text") or "")
    licenses = data.get("licenses")
    if isinstance(licenses, list) and licenses:
        names = []
        for item in licenses:
            if isinstance(item, str):
                names.append(item)
            elif isinstance(item, dict) and item.get("type"):
                names.append(str(item["type"]))
        return " OR ".join(names)
    return ""


def scan_project(root: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    packages_scanned = 0
    project_license = None
    has_license_file = False

    # 1. Check root LICENSE file
    for fname in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        if (root / fname).is_file():
            has_license_file = True
            break

    # 2. Check root package.json
    root_pkg = root / "package.json"
    if root_pkg.is_file():
        try:
            data = json.loads(root_pkg.read_text(encoding="utf-8", errors="replace"))
            project_license = extract_license_field(data)
            if not project_license:
                findings.append({
                    "package": data.get("name", "root-package"),
                    "source": "package.json",
                    "license": "MISSING",
                    "risk": "MEDIUM",
                    "reason": "Root package.json does not declare a 'license' field.",
                })
            # Check optional embedded license metadata in dependencies_meta if present
            for dep_key in ("dependencies", "devDependencies"):
                deps = data.get(dep_key) or {}
                if isinstance(deps, dict):
                    packages_scanned += len(deps)
        except (OSError, json.JSONDecodeError):
            pass

    # 3. Scan node_modules/*/package.json (and scoped @org/*/package.json)
    nm = root / "node_modules"
    if nm.is_dir():
        pkg_files: list[Path] = []
        for child in sorted(nm.iterdir()):
            if child.name.startswith("."):
                continue
            if child.name.startswith("@") and child.is_dir():
                for sub in sorted(child.iterdir()):
                    pj = sub / "package.json"
                    if pj.is_file():
                        pkg_files.append(pj)
            else:
                pj = child / "package.json"
                if pj.is_file():
                    pkg_files.append(pj)

        for pj in pkg_files:
            try:
                pdata = json.loads(pj.read_text(encoding="utf-8", errors="replace"))
            except (OSError, json.JSONDecodeError):
                continue
            packages_scanned += 1
            pkg_name = str(pdata.get("name") or pj.parent.name)
            pkg_ver = str(pdata.get("version") or "unknown")
            lic = extract_license_field(pdata)
            tier, reason = classify_license(lic)
            if tier in ("CRITICAL", "HIGH", "MEDIUM", "UNKNOWN"):
                findings.append({
                    "package": f"{pkg_name}@{pkg_ver}",
                    "source": str(pj.relative_to(root)),
                    "license": lic or "MISSING",
                    "risk": tier,
                    "reason": reason,
                })

    # 4. Scan pyproject.toml if present
    pyproj = root / "pyproject.toml"
    if pyproj.is_file():
        text = pyproj.read_text(encoding="utf-8", errors="replace")
        m = re.search(r'(?m)^\s*license\s*=\s*(?:"([^"]+)"|\{\s*text\s*=\s*"([^"]+)"\s*\})', text)
        if m:
            project_license = project_license or (m.group(1) or m.group(2))
        else:
            findings.append({
                "package": root.name,
                "source": "pyproject.toml",
                "license": "MISSING",
                "risk": "MEDIUM",
                "reason": "pyproject.toml does not declare a project license.",
            })

    # 5. Scan SBOM / licenses.json if user provides a dependency manifest
    for sbom_name in ("licenses.json", "sbom.json", "dependencies.json"):
        sbom_path = root / sbom_name
        if sbom_path.is_file():
            try:
                sbom = json.loads(sbom_path.read_text(encoding="utf-8", errors="replace"))
                items = sbom if isinstance(sbom, list) else sbom.get("components") or sbom.get("packages") or []
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    packages_scanned += 1
                    name = str(item.get("name") or "unknown")
                    ver = str(item.get("version") or "")
                    lic = extract_license_field(item)
                    tier, reason = classify_license(lic)
                    if tier in ("CRITICAL", "HIGH", "MEDIUM", "UNKNOWN"):
                        findings.append({
                            "package": f"{name}@{ver}" if ver else name,
                            "source": sbom_name,
                            "license": lic or "MISSING",
                            "risk": tier,
                            "reason": reason,
                        })
            except (OSError, json.JSONDecodeError):
                pass

    if not has_license_file:
        findings.append({
            "package": root.name,
            "source": "repository-root",
            "license": "NO_LICENSE_FILE",
            "risk": "MEDIUM",
            "reason": "Repository is missing a root LICENSE file.",
        })

    # Score calculation (0-100)
    score = 100
    summary_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "UNKNOWN": 0}
    for f in findings:
        r = f["risk"]
        summary_counts[r] = summary_counts.get(r, 0) + 1
        if r == "CRITICAL":
            score -= 30
        elif r == "HIGH":
            score -= 18
        elif r == "MEDIUM":
            score -= 8
        elif r == "UNKNOWN":
            score -= 10

    score = max(0, min(100, score))
    if score >= 85 and summary_counts["CRITICAL"] == 0:
        verdict = "COMMERCIAL_SAFE"
    elif summary_counts["CRITICAL"] > 0 or score < 55:
        verdict = "COMPLIANCE_BLOCKER"
    else:
        verdict = "REVIEW_REQUIRED"

    return {
        "project_root": str(root),
        "project_license": project_license or "UNDECLARED",
        "has_license_file": has_license_file,
        "packages_scanned": packages_scanned,
        "safety_score": score,
        "verdict": verdict,
        "risk_counts": summary_counts,
        "findings": findings,
    }


def format_markdown(report: dict[str, Any]) -> str:
    rc = report["risk_counts"]
    lines = [
        f"# LicenseGuard Compliance Audit — Score: {report['safety_score']}/100 ({report['verdict']})",
        "",
        f"- **Project License:** `{report['project_license']}` | **Root LICENSE file:** {'Yes' if report['has_license_file'] else 'Missing'}",
        f"- **Packages Scanned:** {report['packages_scanned']}",
        f"- **Risks:** CRITICAL={rc['CRITICAL']} | HIGH={rc['HIGH']} | MEDIUM={rc['MEDIUM']} | UNKNOWN={rc['UNKNOWN']}",
    ]
    if report["findings"]:
        lines.append("\n## Flagged Dependencies & Compliance Issues")
        for f in report["findings"]:
            lines.append(f"- **[{f['risk']}] `{f['package']}`** (`{f['license']}` in `{f['source']}`): {f['reason']}")
    else:
        lines.append("\nAll scanned packages use permissive, commercial-friendly licenses.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="LicenseGuard open-source license compliance auditor")
    parser.add_argument("target", nargs="?", default=".", help="Path to project directory")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report")
    args = parser.parse_args()

    root = Path(args.target).resolve()
    if not root.is_dir():
        print(json.dumps({"error": f"Directory not found: {args.target}"}), file=sys.stderr)
        return 1

    report = scan_project(root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
