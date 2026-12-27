#!/usr/bin/env python3
"""
OpenAPI-Spec Guard — Local-First OpenAPI 3.x Linter & Breaking-Change Diff Auditor (Zero Dependencies)

Audits local OpenAPI JSON specs (and optional v1 vs v2 breaking-change diffs) offline:
  - API-001 (HIGH): Missing global or per-operation `security` / `securitySchemes`
  - API-002 (HIGH): Operation missing 4xx/5xx error response documentation
  - API-003 (MEDIUM): Operation missing `operationId` or `summary`
  - API-004 (MEDIUM): API server URL uses insecure `http://` (non-localhost)
  - API-005 (CRITICAL, diff mode): Removed endpoint or removed HTTP method between old and new spec

Usage:
  python scripts/openapi_audit.py --spec ./openapi.json
  python scripts/openapi_audit.py --spec ./v2.json --compare-old ./v1.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}
PENALTIES = {"CRITICAL": 25, "HIGH": 12, "MEDIUM": 5}
ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}


def audit_openapi(spec_path: str, old_spec_path: str = "") -> Dict[str, Any]:
    fp = Path(spec_path).resolve()
    if not fp.exists():
        raise FileNotFoundError(f"OpenAPI spec not found: {fp}")

    spec = json.loads(fp.read_text(encoding="utf-8"))
    if not isinstance(spec, dict) or "paths" not in spec:
        raise ValueError("Invalid OpenAPI JSON: missing top-level 'paths' object.")

    findings: List[Dict[str, Any]] = []
    paths = spec.get("paths") or {}
    components = spec.get("components") or {}
    has_security_schemes = bool(components.get("securitySchemes"))
    has_global_sec = bool(spec.get("security"))

    if not has_security_schemes:
        findings.append({
            "rule_id": "API-001",
            "severity": "HIGH",
            "location": "components.securitySchemes",
            "issue": "No securitySchemes defined in OpenAPI spec (authentication contract undocumented).",
            "fix": "Define BearerAuth / APIKeyAuth under components.securitySchemes.",
        })

    for srv in spec.get("servers") or []:
        url = str((srv or {}).get("url", ""))
        if url.startswith("http://") and "localhost" not in url and "127.0.0.1" not in url:
            findings.append({
                "rule_id": "API-004",
                "severity": "MEDIUM",
                "location": f"servers ({url})",
                "issue": f"Non-localhost server URL uses insecure HTTP: {url}",
                "fix": "Use HTTPS (`https://...`) for all staging and production server URLs.",
            })

    ops_checked = 0
    for route, methods in paths.items():
        if not isinstance(methods, dict):
            continue
        for method, op in methods.items():
            if method.lower() not in HTTP_METHODS or not isinstance(op, dict):
                continue
            ops_checked += 1
            loc = f"{method.upper()} {route}"

            if not op.get("operationId") or not op.get("summary"):
                findings.append({
                    "rule_id": "API-003",
                    "severity": "MEDIUM",
                    "location": loc,
                    "issue": "Missing `operationId` or `summary` (hurts SDK generation and docs).",
                    "fix": "Add a unique camelCase `operationId` and concise `summary`.",
                })

            responses = op.get("responses") or {}
            has_error_resp = any(str(code).startswith(("4", "5")) or str(code) == "default" for code in responses)
            if not has_error_resp:
                findings.append({
                    "rule_id": "API-002",
                    "severity": "HIGH",
                    "location": loc,
                    "issue": "No 4xx/5xx error response schemas documented.",
                    "fix": "Document at least 400/401/404 and 500 error response shapes.",
                })

            if not has_global_sec and "security" not in op and method.lower() in {"post", "put", "patch", "delete"}:
                findings.append({
                    "rule_id": "API-001",
                    "severity": "HIGH",
                    "location": loc,
                    "issue": "Mutating endpoint has no declared `security` requirement.",
                    "fix": "Attach a security scheme or explicitly document `security: []` if intentionally public.",
                })

    # Optional v1 vs v2 breaking-change diff
    breaking_changes: List[str] = []
    if old_spec_path:
        old_fp = Path(old_spec_path).resolve()
        old_spec = json.loads(old_fp.read_text(encoding="utf-8"))
        old_paths = old_spec.get("paths") or {}
        for old_route, old_methods in old_paths.items():
            if old_route not in paths:
                msg = f"Removed route: {old_route}"
                breaking_changes.append(msg)
                findings.append({"rule_id": "API-005", "severity": "CRITICAL", "location": old_route, "issue": msg, "fix": "Version the API (/v2/...) or deprecate before removing live routes."})
            elif isinstance(old_methods, dict):
                for m in old_methods:
                    if m.lower() in HTTP_METHODS and m not in (paths.get(old_route) or {}):
                        msg = f"Removed method: {m.upper()} {old_route}"
                        breaking_changes.append(msg)
                        findings.append({"rule_id": "API-005", "severity": "CRITICAL", "location": f"{m.upper()} {old_route}", "issue": msg, "fix": "Keep old method deprecated or release under a new major API version."})

    findings.sort(key=lambda x: (ORDER.get(x["severity"], 9), x["location"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in ("CRITICAL", "HIGH", "MEDIUM")}
    score = max(0, 100 - sum(counts[k] * PENALTIES[k] for k in counts))
    verdict = "BREAKING_OR_UNSAFE" if (counts["CRITICAL"] > 0 or score < 60) else ("NEEDS_SPEC_POLISH" if (counts["HIGH"] > 0 or score < 85) else "API_CONTRACT_READY")

    return {
        "spec_file": str(fp),
        "operations_audited": ops_checked,
        "breaking_changes": breaking_changes,
        "api_contract_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:50],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenAPI-Spec Guard — REST API Linter & Breaking-Change Auditor")
    parser.add_argument("--spec", required=True, help="Path to OpenAPI JSON file")
    parser.add_argument("--compare-old", default="", help="Optional previous OpenAPI JSON to detect breaking changes")
    args = parser.parse_args()
    try:
        report = audit_openapi(args.spec, old_spec_path=args.compare_old)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
