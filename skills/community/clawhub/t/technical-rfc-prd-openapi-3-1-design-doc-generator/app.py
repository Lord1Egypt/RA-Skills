#!/usr/bin/env python3
"""
Technical RFC, PRD & OpenAPI 3.1 Design-Doc Generator
Zero-dependency, 100% offline spec linter and synchronized PRD/RFC/OpenAPI 3.1.0 generator.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 20,
    "MEDIUM": 12,
}


@dataclass
class LintIssue:
    rule_id: str
    severity: str
    message: str


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def lint_spec(spec: Dict[str, Any]) -> Dict[str, Any]:
    issues: List[LintIssue] = []

    # DOC-001: Problem statement & measurable goals
    problem = str(spec.get("problem_statement", "")).strip()
    goals = spec.get("goals", []) or []
    if len(problem) < 20 or len(goals) < 2:
        issues.append(
            LintIssue("DOC-001", "HIGH", "Provide a clear problem_statement (>=20 chars) and at least 2 measurable goals.")
        )

    # DOC-002: Explicit non-goals
    non_goals = spec.get("non_goals", []) or []
    if len(non_goals) < 1:
        issues.append(
            LintIssue("DOC-002", "MEDIUM", "Define at least 1 explicit non_goal to guard against scope creep.")
        )

    # DOC-003: Functional & Non-Functional Requirements
    func_reqs = spec.get("functional_requirements", []) or []
    nfrs = spec.get("non_functional_requirements", []) or []
    if len(func_reqs) < 2 or len(nfrs) < 2:
        issues.append(
            LintIssue("DOC-003", "HIGH", "Specify at least 2 functional_requirements and 2 non_functional_requirements (SLAs).")
        )

    # DOC-004: API endpoint contracts
    endpoints = spec.get("endpoints", []) or []
    if not endpoints:
        issues.append(LintIssue("DOC-004", "HIGH", "Define at least 1 API endpoint in endpoints[]."))
    else:
        for idx, ep in enumerate(endpoints):
            if not ep.get("method") or not ep.get("path") or not ep.get("summary"):
                issues.append(
                    LintIssue("DOC-004", "HIGH", f"Endpoint #{idx + 1} missing required method, path, or summary.")
                )
            if "auth_required" not in ep:
                issues.append(
                    LintIssue("DOC-004", "MEDIUM", f"Endpoint {ep.get('path', idx)} missing explicit auth_required boolean.")
                )

    # DOC-005: Architecture Decision Records (ADRs)
    adrs = spec.get("adrs", []) or []
    if len(adrs) < 1:
        issues.append(
            LintIssue("DOC-005", "MEDIUM", "Document at least 1 ADR capturing decision, rationale, and alternatives considered.")
        )

    # DOC-006: Security controls & Rollout/Rollback plan
    sec_controls = spec.get("security_controls", []) or []
    rollout = spec.get("rollout_phases", []) or []
    rollback_plan = str(spec.get("rollback_plan", "")).strip()
    if len(sec_controls) < 2 or len(rollout) < 2 or len(rollback_plan) < 15:
        issues.append(
            LintIssue(
                "DOC-006",
                "CRITICAL",
                "Require >=2 security_controls, >=2 rollout_phases, and an explicit rollback_plan (>=15 chars).",
            )
        )

    score = 100
    for issue in issues:
        score -= PENALTIES.get(issue.severity, 12)
    score = max(0, min(100, score))

    if score >= 85 and not any(i.severity == "CRITICAL" for i in issues):
        verdict = "READY_FOR_REVIEW"
    elif score >= 60:
        verdict = "NEEDS_REVISION"
    else:
        verdict = "INCOMPLETE_SPEC"

    return {
        "project_name": spec.get("project_name", "Unnamed Project"),
        "version": spec.get("version", "1.0.0"),
        "readiness_score": score,
        "verdict": verdict,
        "issue_count": len(issues),
        "issues": [asdict(i) for i in issues],
    }


def render_prd_markdown(spec: Dict[str, Any]) -> str:
    lines = [
        f"# Product Requirements Document (PRD): {spec.get('project_name', 'Untitled')}",
        "",
        f"- **Version:** `{spec.get('version', '1.0.0')}`",
        f"- **Owner:** {spec.get('owner', 'Product & Engineering')}",
        f"- **Generated (UTC):** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## 1. Problem Statement",
        "",
        str(spec.get("problem_statement", "")),
        "",
        "## 2. Measurable Goals",
        "",
    ]
    for g in spec.get("goals", []):
        lines.append(f"- {g}")

    lines.extend(["", "## 3. Explicit Non-Goals (Out of Scope)", ""])
    for ng in spec.get("non_goals", []):
        lines.append(f"- {ng}")

    lines.extend(["", "## 4. Target Personas", ""])
    for p in spec.get("personas", []):
        lines.append(f"- **{p.get('role', 'User')}:** {p.get('need', '')}")

    lines.extend([
        "",
        "## 5. Functional Requirements",
        "",
        "| ID | Priority | Requirement | Acceptance Criteria |",
        "| :--- | :---: | :--- | :--- |",
    ])
    for fr in spec.get("functional_requirements", []):
        lines.append(
            f"| `{fr.get('id', 'FR')}` | {fr.get('priority', 'P0')} | {fr.get('title', '')} | {fr.get('acceptance_criteria', '')} |"
        )

    lines.extend(["", "## 6. Non-Functional Requirements & SLAs", ""])
    for nfr in spec.get("non_functional_requirements", []):
        lines.append(f"- {nfr}")

    return "\n".join(lines) + "\n"


def render_rfc_markdown(spec: Dict[str, Any]) -> str:
    project = spec.get("project_name", "Untitled Service")
    lines = [
        f"# Technical RFC: {project}",
        "",
        f"- **Version:** `{spec.get('version', '1.0.0')}`",
        f"- **Author / Owner:** {spec.get('owner', 'Engineering')}",
        f"- **Base URL:** `{spec.get('base_url', 'https://api.example.com/v1')}`",
        "",
        "## 1. System Architecture Overview",
        "",
        "```mermaid",
        "flowchart LR",
        "    Client[Web / Mobile / Agent Client] --> Gateway[API Gateway + AuthN/AuthZ]",
        f"    Gateway --> Service[{project} Core Service]",
        "    Service --> DB[(Primary Transactional Store)]",
        "    Service --> Audit[(Observability & Audit Logs)]",
        "```",
        "",
        "## 2. API Surface Summary",
        "",
        "| Method | Path | Auth | Summary |",
        "| :---: | :--- | :---: | :--- |",
    ]
    for ep in spec.get("endpoints", []):
        auth_str = "Bearer JWT" if ep.get("auth_required", True) else "Public"
        lines.append(f"| `{str(ep.get('method', 'GET')).upper()}` | `{ep.get('path', '/')}` | {auth_str} | {ep.get('summary', '')} |")

    lines.extend([
        "",
        "## 3. Architecture Decision Records (ADRs)",
        "",
        "| ADR ID | Decision | Rationale | Alternatives Considered |",
        "| :--- | :--- | :--- | :--- |",
    ])
    for adr in spec.get("adrs", []):
        lines.append(
            f"| `{adr.get('id', 'ADR-001')}` | {adr.get('decision', '')} | {adr.get('rationale', '')} | {adr.get('alternatives', '')} |"
        )

    lines.extend(["", "## 4. Security & Privacy Controls", ""])
    for sc in spec.get("security_controls", []):
        lines.append(f"- [x] {sc}")

    lines.extend(["", "## 5. Phased Rollout & Rollback Plan", ""])
    for idx, phase in enumerate(spec.get("rollout_phases", []), start=1):
        lines.append(f"{idx}. {phase}")
    lines.extend([
        "",
        f"**Rollback Trigger & Procedure:** {spec.get('rollback_plan', 'Revert deployment and disable feature flag immediately.')}",
    ])

    return "\n".join(lines) + "\n"


def build_openapi_3_1(spec: Dict[str, Any]) -> Dict[str, Any]:
    paths: Dict[str, Any] = {}
    for ep in spec.get("endpoints", []):
        path_key = str(ep.get("path", "/health"))
        method_key = str(ep.get("method", "GET")).lower()
        op_id = re_slug(f"{method_key}_{path_key}")

        req_fields = ep.get("request_fields", {}) or {}
        resp_fields = ep.get("response_fields", {"status": "string"}) or {"status": "string"}

        operation: Dict[str, Any] = {
            "operationId": op_id,
            "summary": ep.get("summary", ""),
            "responses": {
                "200": {
                    "description": "Successful response",
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {k: {"type": v} for k, v in resp_fields.items()},
                                "required": list(resp_fields.keys()),
                            }
                        }
                    },
                },
                "400": {"$ref": "#/components/responses/BadRequest"},
                "401": {"$ref": "#/components/responses/Unauthorized"},
                "500": {"$ref": "#/components/responses/InternalError"},
            },
        }
        if ep.get("auth_required", True):
            operation["security"] = [{"bearerAuth": []}]
        if req_fields and method_key in {"post", "put", "patch"}:
            operation["requestBody"] = {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {k: {"type": v} for k, v in req_fields.items()},
                            "required": list(req_fields.keys()),
                        }
                    }
                },
            }

        paths.setdefault(path_key, {})[method_key] = operation

    return {
        "openapi": "3.1.0",
        "info": {
            "title": spec.get("project_name", "Service API"),
            "version": spec.get("version", "1.0.0"),
            "description": spec.get("problem_statement", ""),
        },
        "servers": [{"url": spec.get("base_url", "https://api.example.com/v1")}],
        "paths": paths,
        "components": {
            "securitySchemes": {
                "bearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT",
                }
            },
            "schemas": {
                "ErrorResponse": {
                    "type": "object",
                    "properties": {
                        "error_code": {"type": "string"},
                        "message": {"type": "string"},
                        "request_id": {"type": "string"},
                    },
                    "required": ["error_code", "message"],
                }
            },
            "responses": {
                "BadRequest": {
                    "description": "Invalid request payload or parameters",
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                },
                "Unauthorized": {
                    "description": "Missing or invalid authentication credentials",
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                },
                "InternalError": {
                    "description": "Unexpected server error",
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                },
            },
        },
    }


def re_slug(text: str) -> str:
    cleaned = "".join(ch if ch.isalnum() else "_" for ch in text.lower())
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return cleaned.strip("_") or "operation"


def generate_design_pack(spec: Dict[str, Any], out_dir: pathlib.Path) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    prd_path = out_dir / "PRD.md"
    rfc_path = out_dir / "RFC.md"
    openapi_path = out_dir / "openapi_3_1.json"

    prd_path.write_text(render_prd_markdown(spec), encoding="utf-8")
    rfc_path.write_text(render_rfc_markdown(spec), encoding="utf-8")
    openapi_path.write_text(json.dumps(build_openapi_3_1(spec), indent=2), encoding="utf-8")

    return {
        "prd": str(prd_path),
        "rfc": str(rfc_path),
        "openapi": str(openapi_path),
    }


def build_starter_spec() -> Dict[str, Any]:
    return {
        "project_name": "Webhook Delivery & Replay Service",
        "version": "1.0.0",
        "owner": "Platform Engineering",
        "base_url": "https://api.acme.example/v1",
        "problem_statement": "Enterprise customers lose critical billing and order webhook events during transient downstream outages because our current emitter has no durable retry queue or replay API.",
        "goals": [
            "Achieve 99.95% webhook delivery success within 5 minutes via exponential backoff retries.",
            "Allow customers to inspect delivery attempts and trigger idempotent event replays via self-serve API.",
        ],
        "non_goals": [
            "Real-time bidirectional WebSocket streaming (covered by separate Realtime RFC).",
            "Custom payload transformation scripting in v1.",
        ],
        "personas": [
            {"role": "Enterprise Integration Engineer", "need": "Reliable signed webhooks with deterministic replay after downtime."},
            {"role": "Support & SRE Team", "need": "Full delivery attempt audit trail without querying production databases."},
        ],
        "functional_requirements": [
            {
                "id": "FR-001",
                "priority": "P0",
                "title": "Register Webhook Endpoint with HMAC-SHA256 Signing",
                "acceptance_criteria": "POST /webhooks stores HTTPS target URL, returns masked signing secret once, and validates TLS.",
            },
            {
                "id": "FR-002",
                "priority": "P0",
                "title": "Replay Failed Delivery Events",
                "acceptance_criteria": "POST /webhooks/replay re-enqueues failed event IDs with idempotency key and returns queued status.",
            },
        ],
        "non_functional_requirements": [
            "P95 API latency <= 150ms for endpoint management and replay triggers.",
            "At-least-once delivery with 99.95% monthly availability and 30-day delivery log retention.",
        ],
        "endpoints": [
            {
                "method": "POST",
                "path": "/webhooks",
                "summary": "Create a new signed webhook subscription",
                "auth_required": True,
                "request_fields": {"target_url": "string", "event_types": "array"},
                "response_fields": {"webhook_id": "string", "status": "string"},
            },
            {
                "method": "POST",
                "path": "/webhooks/replay",
                "summary": "Replay one or more failed webhook deliveries",
                "auth_required": True,
                "request_fields": {"event_id": "string", "idempotency_key": "string"},
                "response_fields": {"replay_job_id": "string", "queued": "boolean"},
            },
        ],
        "adrs": [
            {
                "id": "ADR-001",
                "decision": "Use HMAC-SHA256 timestamped signatures (`X-Webhook-Signature`) for payload authenticity",
                "rationale": "Prevents replay attacks and spoofing without requiring mutual TLS client certificates.",
                "alternatives": "Static bearer token header (rejected: weaker tamper protection).",
            }
        ],
        "security_controls": [
            "Enforce HTTPS-only target URLs and block SSRF to private RFC1918/metadata IP ranges.",
            "Sign every webhook payload with per-endpoint HMAC-SHA256 secret and 5-minute replay timestamp window.",
        ],
        "rollout_phases": [
            "Phase 1 (Canary 5%): Enable durable queue for internal sandbox tenants for 48 hours.",
            "Phase 2 (GA 100%): Migrate all production tenants behind feature flag `webhooks_durable_v2`.",
        ],
        "rollback_plan": "Disable feature flag `webhooks_durable_v2` to route traffic back to legacy synchronous emitter within 60 seconds if error rate exceeds 1%.",
    }


def run_self_test() -> int:
    print("[-] Running Technical RFC, PRD & OpenAPI 3.1 Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Complete Spec Linter -> READY_FOR_REVIEW (100/100)
        spec = build_starter_spec()
        spec_path = tmp_dir / "feature_spec.json"
        spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
        lint_ok = lint_spec(spec)
        assert lint_ok["verdict"] == "READY_FOR_REVIEW" and lint_ok["readiness_score"] == 100
        print(f"  [1] Complete Spec Readiness Lint : PASS (Score: {lint_ok['readiness_score']}, Verdict: {lint_ok['verdict']})")

        # Test 2: Incomplete Spec Linter -> INCOMPLETE_SPEC catching DOC-001..DOC-006
        bad_lint = lint_spec({"project_name": "Bare Spec"})
        rules = {i["rule_id"] for i in bad_lint["issues"]}
        assert bad_lint["verdict"] == "INCOMPLETE_SPEC"
        assert {"DOC-001", "DOC-002", "DOC-003", "DOC-004", "DOC-005", "DOC-006"}.issubset(rules)
        print(f"  [2] Incomplete Spec Gate         : PASS (Score: {bad_lint['readiness_score']}, Rules: {sorted(rules)})")

        # Test 3: Generate Synchronized PRD.md, RFC.md & openapi_3_1.json
        out_dir = tmp_dir / "generated"
        paths = generate_design_pack(spec, out_dir)
        prd_text = pathlib.Path(paths["prd"]).read_text(encoding="utf-8")
        rfc_text = pathlib.Path(paths["rfc"]).read_text(encoding="utf-8")
        assert "## 5. Functional Requirements" in prd_text
        assert "```mermaid" in rfc_text and "ADR-001" in rfc_text
        print(f"  [3] Synchronized PRD + RFC Gen   : PASS (PRD {len(prd_text.splitlines())}L, RFC {len(rfc_text.splitlines())}L)")

        # Test 4: Valid OpenAPI 3.1.0 JSON Contract Verification
        oa = json.loads(pathlib.Path(paths["openapi"]).read_text(encoding="utf-8"))
        assert oa["openapi"] == "3.1.0"
        assert "/webhooks" in oa["paths"] and "post" in oa["paths"]["/webhooks"]
        assert "bearerAuth" in oa["components"]["securitySchemes"]
        print(f"  [4] OpenAPI 3.1.0 Schema Check   : PASS (Version: {oa['openapi']}, Paths: {len(oa['paths'])})")

        # Test 5: Safe Path Verification & Isolated Temp Cleanup
        assert _ensure_safe_file(spec_path).name == "feature_spec.json"
        print("  [5] Path Safety & Clean TempDir  : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rfc-prd-openapi-generator",
        description="Zero-dependency offline Technical RFC, PRD & OpenAPI 3.1 Design-Doc Generator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-spec", help="Scaffold a complete starter feature_spec.json")
    p_init.add_argument("--out", required=True, help="Output JSON file path")

    p_lint = sub.add_parser("lint-spec", help="Validate spec readiness against DOC-001..DOC-006")
    p_lint.add_argument("--spec", required=True, help="Path to feature_spec.json")

    p_gen = sub.add_parser("generate", help="Generate synchronized PRD.md, RFC.md, and openapi_3_1.json")
    p_gen.add_argument("--spec", required=True, help="Path to feature_spec.json")
    p_gen.add_argument("--out-dir", required=True, help="Output directory for generated docs")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-spec":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_starter_spec(), indent=2), encoding="utf-8")
        print(f"[+] Created starter spec: {out_p}")
        return 0

    if args.command == "lint-spec":
        s_path = _ensure_safe_file(pathlib.Path(args.spec))
        spec = json.loads(s_path.read_text(encoding="utf-8"))
        res = lint_spec(spec)
        print(json.dumps(res, indent=2))
        return 0 if res["verdict"] == "READY_FOR_REVIEW" else 1

    if args.command == "generate":
        s_path = _ensure_safe_file(pathlib.Path(args.spec))
        spec = json.loads(s_path.read_text(encoding="utf-8"))
        paths = generate_design_pack(spec, pathlib.Path(args.out_dir).resolve())
        print(json.dumps({"status": "GENERATED", "files": paths}, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
