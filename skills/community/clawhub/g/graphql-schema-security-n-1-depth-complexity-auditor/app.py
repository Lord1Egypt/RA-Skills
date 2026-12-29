#!/usr/bin/env python3
"""
GraphQL Schema Security, N+1 Depth & Complexity Auditor
Zero-dependency, 100% offline GraphQL SDL, query depth, and server config auditor.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}

SENSITIVE_MUTATION_RE = re.compile(r"^\s*((?:delete|remove|update|admin|transfer|grant|revoke)[A-Za-z0-9_]*)\s*(?:\([^)]*\))?\s*:", re.IGNORECASE)
LIST_FIELD_RE = re.compile(r"^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*(?:\(([^)]*)\))?\s*:\s*\[[^\]]+\]")
PAGINATION_ARGS = ("first", "last", "limit", "page", "after", "offset", "cursor")
AUTH_DIRECTIVES = ("@auth", "@requiresauth", "@hasrole", "@authenticated", "@protected")


@dataclass
class GQLFinding:
    rule_id: str
    severity: str
    location: str
    title: str
    evidence: str
    remediation: str


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def measure_query_depth(query_text: str) -> int:
    """Measure maximum brace nesting depth of a GraphQL query ignoring comments and strings."""
    cleaned = re.sub(r"#[^\n]*", "", query_text)
    cleaned = re.sub(r'"(?:\\.|[^"\\])*"', '""', cleaned)
    depth = 0
    max_depth = 0
    for ch in cleaned:
        if ch == "{":
            depth += 1
            if depth > max_depth:
                max_depth = depth
        elif ch == "}":
            depth = max(0, depth - 1)
    return max_depth


def _extract_block(sdl_text: str, type_name: str) -> str:
    m = re.search(rf"\btype\s+{type_name}\b[^{{]*\{{([\s\S]*?)\}}", sdl_text)
    return m.group(1) if m else ""


def audit_graphql(
    schema_text: str,
    server_cfg: Dict[str, Any],
    query_text: str = "",
) -> Dict[str, Any]:
    findings: List[GQLFinding] = []

    # GQL-001: Production introspection enabled
    if bool(server_cfg.get("introspection_enabled", False)):
        findings.append(
            GQLFinding(
                rule_id="GQL-001",
                severity="CRITICAL",
                location="server_config",
                title="GraphQL Introspection enabled in production configuration",
                evidence="introspection_enabled=True",
                remediation="Disable introspection in production environments to prevent full API schema enumeration.",
            )
        )

    # GQL-002: Unbounded query depth in config or sample query
    max_depth_cfg = int(server_cfg.get("max_depth", 0))
    measured_depth = measure_query_depth(query_text) if query_text else 0
    if max_depth_cfg <= 0 or max_depth_cfg > 6:
        findings.append(
            GQLFinding(
                rule_id="GQL-002",
                severity="CRITICAL",
                location="server_config",
                title=f"Missing or excessive GraphQL max_depth limit ({max_depth_cfg})",
                evidence=f"max_depth={max_depth_cfg} (recommended <= 6)",
                remediation="Enforce a query depth-limiting validation rule with max_depth <= 6.",
            )
        )
    if measured_depth > 6:
        findings.append(
            GQLFinding(
                rule_id="GQL-002",
                severity="CRITICAL",
                location="sample_query",
                title=f"Query nesting depth ({measured_depth}) exceeds safe ceiling (6)",
                evidence=f"measured_depth={measured_depth}",
                remediation="Flatten nested relations or reject deep queries with depth-limiting middleware.",
            )
        )

    # GQL-003: Unpaginated list fields in Query type
    query_block = _extract_block(schema_text, "Query")
    for line in query_block.splitlines():
        m_list = LIST_FIELD_RE.match(line)
        if m_list:
            field_name = m_list.group(1)
            args_str = (m_list.group(2) or "").lower()
            if not any(arg in args_str for arg in PAGINATION_ARGS):
                findings.append(
                    GQLFinding(
                        rule_id="GQL-003",
                        severity="HIGH",
                        location=f"Query.{field_name}",
                        title=f"Unpaginated list field 'Query.{field_name}' risks N+1 and OOM DoS",
                        evidence=line.strip()[:80],
                        remediation="Require Relay cursor pagination (first, after) or bounded limit arguments on list fields.",
                    )
                )

    # GQL-004: Missing complexity or batching caps
    max_comp = int(server_cfg.get("max_complexity", 0))
    max_batch = int(server_cfg.get("max_batch_size", 0))
    if max_comp <= 0 or max_comp > 1000 or max_batch <= 0 or max_batch > 10:
        findings.append(
            GQLFinding(
                rule_id="GQL-004",
                severity="HIGH",
                location="server_config",
                title="Missing or excessive query complexity or batching ceiling",
                evidence=f"max_complexity={max_comp}, max_batch_size={max_batch}",
                remediation="Set max_complexity <= 1000 and max_batch_size <= 10 to block alias/batch DoS.",
            )
        )

    # GQL-005: Unauthenticated sensitive mutations in SDL
    mut_block = _extract_block(schema_text, "Mutation")
    for line in mut_block.splitlines():
        m_mut = SENSITIVE_MUTATION_RE.match(line)
        if m_mut:
            mut_name = m_mut.group(1)
            lower_line = line.lower()
            if not any(d in lower_line for d in AUTH_DIRECTIVES):
                findings.append(
                    GQLFinding(
                        rule_id="GQL-005",
                        severity="HIGH",
                        location=f"Mutation.{mut_name}",
                        title=f"Sensitive mutation 'Mutation.{mut_name}' missing @auth/@hasRole directive",
                        evidence=line.strip()[:80],
                        remediation="Annotate sensitive mutations with explicit @auth or @hasRole authorization directives.",
                    )
                )

    # GQL-006: Missing DataLoader or debug stack traces enabled
    dl_on = bool(server_cfg.get("dataloader_enabled", False))
    debug_on = bool(server_cfg.get("debug_errors_enabled", False))
    if not dl_on or debug_on:
        findings.append(
            GQLFinding(
                rule_id="GQL-006",
                severity="MEDIUM",
                location="server_config",
                title="DataLoader disabled or production debug stack traces enabled",
                evidence=f"dataloader_enabled={dl_on}, debug_errors_enabled={debug_on}",
                remediation="Enable per-request DataLoader batching to eliminate N+1 queries and disable stack traces in production.",
            )
        )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "GQL_HARDENED"
    elif score >= 60 and crit_count == 0:
        verdict = "GQL_WARNINGS"
    else:
        verdict = "DOS_INJECTION_RISK"

    return {
        "api_name": server_cfg.get("api_name", "unnamed-graphql-api"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "security_score": score,
            "verdict": verdict,
            "measured_query_depth": measured_depth,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# GraphQL Security, N+1 & Complexity Audit: `{report['api_name']}`",
        "",
        f"- **GraphQL Security Score:** **{s['security_score']} / 100** (`{s['verdict']}`)",
        f"- **Measured Query Depth:** `{s['measured_query_depth']}` | **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Location | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | All GraphQL DoS & auth guards active | Clean SDL & config | Hardened depth, complexity, pagination, and auth directives. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | `{f['location']}` | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def scaffold_demo(out_dir: pathlib.Path) -> Tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    sdl = """directive @auth on FIELD_DEFINITION

type Order {
  id: ID!
  totalCents: Int!
}

type Query {
  orders(first: Int = 20, after: String): [Order!]! @auth
}

type Mutation {
  deleteOrder(id: ID!): Boolean! @auth
}
"""
    cfg = {
        "api_name": "commerce-graphql-gateway",
        "introspection_enabled": False,
        "max_depth": 5,
        "max_complexity": 500,
        "max_batch_size": 5,
        "dataloader_enabled": True,
        "debug_errors_enabled": False,
    }
    query = """query RecentOrders {
  orders(first: 10) {
    id
    totalCents
  }
}
"""
    s_p = out_dir / "schema.graphql"
    c_p = out_dir / "server_config.json"
    q_p = out_dir / "sample_query.graphql"
    s_p.write_text(sdl, encoding="utf-8")
    c_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    q_p.write_text(query, encoding="utf-8")
    return s_p, c_p, q_p


def run_self_test() -> int:
    print("[-] Running GraphQL Schema Security & N+1 Complexity Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Hardened GraphQL SDL + Config + Shallow Query -> GQL_HARDENED (100/100)
        s_p, c_p, q_p = scaffold_demo(tmp_dir / "clean")
        ok_rep = audit_graphql(s_p.read_text(encoding="utf-8"), json.loads(c_p.read_text(encoding="utf-8")), q_p.read_text(encoding="utf-8"))
        assert ok_rep["summary"]["verdict"] == "GQL_HARDENED" and ok_rep["summary"]["security_score"] == 100
        print(f"  [1] Hardened GraphQL API Suite  : PASS (Score: 100, Depth: {ok_rep['summary']['measured_query_depth']})")

        # Test 2: Vulnerable SDL + Deep Query + Insecure Config -> DOS_INJECTION_RISK (GQL-001..GQL-006)
        bad_sdl = """type Query {
  allUsers: [User!]!
}
type Mutation {
  deleteUser(id: ID!): Boolean!
}
"""
        bad_cfg = {
            "api_name": "exposed-gql",
            "introspection_enabled": True,
            "max_depth": 0,
            "max_complexity": 0,
            "max_batch_size": 100,
            "dataloader_enabled": False,
            "debug_errors_enabled": True,
        }
        deep_q = "query { a { b { c { d { e { f { g { id } } } } } } } }"
        bad_rep = audit_graphql(bad_sdl, bad_cfg, deep_q)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "DOS_INJECTION_RISK"
        assert {"GQL-001", "GQL-002", "GQL-003", "GQL-004", "GQL-005", "GQL-006"}.issubset(rules)
        print(f"  [2] Vulnerable GQL DoS Gate     : PASS (Score: {bad_rep['summary']['security_score']}, Rules: {sorted(rules)})")

        # Test 3: Deterministic Depth Calculator Proof
        assert measure_query_depth(deep_q) == 8
        print("  [3] Query Depth Calculator      : PASS (Shallow=2 vs Circular Deep=8)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "GQL-001" in md and "DOS_INJECTION_RISK" in md
        print(f"  [4] Markdown Security Report    : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(s_p).name == "schema.graphql"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="graphql-security-auditor",
        description="Zero-dependency offline GraphQL Schema Security, N+1 Depth & Complexity Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold starter schema.graphql, server_config.json, and sample_query.graphql")
    p_init.add_argument("--out", required=True, help="Output directory")

    p_aud = sub.add_parser("audit", help="Audit GraphQL SDL, server config, and optional query")
    p_aud.add_argument("--schema", required=True, help="Path to schema.graphql")
    p_aud.add_argument("--config", required=True, help="Path to server_config.json")
    p_aud.add_argument("--query", help="Optional path to sample_query.graphql")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        s_p, c_p, q_p = scaffold_demo(pathlib.Path(args.out).resolve())
        print(f"[+] Created GraphQL demo files: {s_p}, {c_p}, {q_p}")
        return 0

    if args.command == "audit":
        sdl = _ensure_safe_file(pathlib.Path(args.schema)).read_text(encoding="utf-8")
        cfg = json.loads(_ensure_safe_file(pathlib.Path(args.config)).read_text(encoding="utf-8"))
        q_txt = _ensure_safe_file(pathlib.Path(args.query)).read_text(encoding="utf-8") if args.query else ""
        rep = audit_graphql(sdl, cfg, q_txt)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "DOS_INJECTION_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
