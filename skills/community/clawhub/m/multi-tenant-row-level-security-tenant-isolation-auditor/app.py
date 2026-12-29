#!/usr/bin/env python3
"""
Multi-Tenant Row-Level Security & Tenant-Isolation Auditor
Zero-dependency, 100% offline B2B SaaS PostgreSQL RLS & tenant-isolation static scanner.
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

CREATE_TABLE_RE = re.compile(
    r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:[a-zA-Z_][a-zA-Z0-9_]*\.)?\"?([a-zA-Z_][a-zA-Z0-9_]*)\"?\s*\(([\s\S]*?)\)\s*;",
    re.IGNORECASE,
)
TENANT_COL_RE = re.compile(r"\b(?:tenant_id|org_id|organization_id|workspace_id)\b", re.IGNORECASE)
QUERY_STMT_RE = re.compile(r"\b(SELECT|UPDATE|DELETE)\b[\s\S]*?;", re.IGNORECASE)


@dataclass
class TenantFinding:
    rule_id: str
    severity: str
    target: str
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


def audit_multi_tenancy(
    schema_sql: str,
    queries_sql: str = "",
    tenancy_cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    findings: List[TenantFinding] = []
    cfg = tenancy_cfg or {}
    exempt_tables = {t.lower() for t in (cfg.get("global_exempt_tables", ["schema_migrations", "tenants", "plans"]) or [])}

    tables_audited = 0
    for m in CREATE_TABLE_RE.finditer(schema_sql):
        table_name = m.group(1)
        body = m.group(2)
        if table_name.lower() in exempt_tables:
            continue
        tables_audited += 1

        # TENANT-001: Missing tenant discriminator column
        if not TENANT_COL_RE.search(body):
            findings.append(
                TenantFinding(
                    rule_id="TENANT-001",
                    severity="CRITICAL",
                    target=f"table:{table_name}",
                    title=f"Multi-tenant table '{table_name}' missing tenant_id/org_id column",
                    evidence=f"CREATE TABLE {table_name} (...) lacks tenant_id",
                    remediation=f"Add `tenant_id UUID NOT NULL` with a composite index to '{table_name}'.",
                )
            )

        # TENANT-002: Missing ENABLE & FORCE ROW LEVEL SECURITY
        has_enable = bool(re.search(rf"ALTER\s+TABLE\s+[\w\.\"]*{re.escape(table_name)}\"?\s+ENABLE\s+ROW\s+LEVEL\s+SECURITY", schema_sql, re.IGNORECASE))
        has_force = bool(re.search(rf"ALTER\s+TABLE\s+[\w\.\"]*{re.escape(table_name)}\"?\s+FORCE\s+ROW\s+LEVEL\s+SECURITY", schema_sql, re.IGNORECASE))
        if not has_enable or not has_force:
            findings.append(
                TenantFinding(
                    rule_id="TENANT-002",
                    severity="CRITICAL",
                    target=f"table:{table_name}",
                    title=f"Table '{table_name}' missing ENABLE/FORCE ROW LEVEL SECURITY",
                    evidence=f"enable_rls={has_enable}, force_rls={has_force}",
                    remediation=f"Run `ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY;` and `FORCE ROW LEVEL SECURITY;`.",
                )
            )

        # TENANT-003: Missing CREATE POLICY referencing tenant setting/column
        pol_match = re.search(rf"CREATE\s+POLICY\s+[\w\"]+\s+ON\s+[\w\.\"]*{re.escape(table_name)}\"?[\s\S]*?;", schema_sql, re.IGNORECASE)
        if not pol_match or not TENANT_COL_RE.search(pol_match.group(0)):
            findings.append(
                TenantFinding(
                    rule_id="TENANT-003",
                    severity="CRITICAL",
                    target=f"table:{table_name}",
                    title=f"Table '{table_name}' missing tenant-scoped RLS CREATE POLICY",
                    evidence=f"No tenant-scoped CREATE POLICY found for {table_name}",
                    remediation=f"Define `CREATE POLICY {table_name}_tenant_iso ON {table_name} USING (tenant_id = current_setting('app.current_tenant_id')::uuid);`.",
                )
            )

    # TENANT-004: Unscoped SQL queries missing tenant_id filter
    if queries_sql:
        for idx, qm in enumerate(QUERY_STMT_RE.finditer(queries_sql), start=1):
            stmt = qm.group(0).strip()
            where_part = re.search(r"\bWHERE\b([\s\S]*)", stmt, re.IGNORECASE)
            if not where_part or not TENANT_COL_RE.search(where_part.group(1)):
                findings.append(
                    TenantFinding(
                        rule_id="TENANT-004",
                        severity="CRITICAL",
                        target=f"query:#{idx}",
                        title="Application SQL query missing explicit tenant_id/org_id WHERE predicate",
                        evidence=stmt.replace("\n", " ")[:90],
                        remediation="Always include `AND tenant_id = $tenant_id` as defense-in-depth alongside PostgreSQL RLS.",
                    )
                )

    # TENANT-005: Unprefixed shared cache or object-storage keys
    key_templates = list(cfg.get("cache_key_templates", []) or []) + list(cfg.get("storage_path_templates", []) or [])
    for tpl in key_templates:
        t_str = str(tpl)
        if not any(tok in t_str.lower() for tok in ("{tenant_id}", "{org_id}", "{workspace_id}", "${tenant_id}")):
            findings.append(
                TenantFinding(
                    rule_id="TENANT-005",
                    severity="HIGH",
                    target="cache_or_storage",
                    title=f"Shared cache/storage key template '{t_str}' lacks tenant namespace prefix",
                    evidence=f"template='{t_str}'",
                    remediation="Prefix every shared cache and object-storage key with `tenant:{tenant_id}:...`.",
                )
            )

    # TENANT-006: Application DB role has SUPERUSER or BYPASSRLS
    db_role = cfg.get("app_db_role", {}) or {}
    if bool(db_role.get("is_superuser", False)) or bool(db_role.get("bypass_rls", False)):
        findings.append(
            TenantFinding(
                rule_id="TENANT-006",
                severity="HIGH",
                target=f"role:{db_role.get('name', 'app_user')}",
                title="Application database role has SUPERUSER or BYPASSRLS privilege",
                evidence=f"is_superuser={db_role.get('is_superuser')}, bypass_rls={db_role.get('bypass_rls')}",
                remediation="Run application traffic under a least-privilege `NOSUPERUSER NOBYPASSRLS` PostgreSQL role.",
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
        verdict = "ISOLATION_VERIFIED"
    elif score >= 60 and crit_count == 0:
        verdict = "ISOLATION_WARNINGS"
    else:
        verdict = "CROSS_TENANT_LEAK_RISK"

    return {
        "app_name": cfg.get("app_name", "unnamed-saas-app"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "tables_audited": tables_audited,
            "isolation_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Multi-Tenant RLS & Tenant-Isolation Audit: `{report['app_name']}`",
        "",
        f"- **Tenant Isolation Score:** **{s['isolation_score']} / 100** (`{s['verdict']}`)",
        f"- **Tables Audited:** {s['tables_audited']} | **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Target | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | All multi-tenant RLS & isolation guards verified | 0 leak vectors | Hardened PostgreSQL RLS, scoped SQL, and tenant-prefixed caches. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | `{f['target']}` | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def scaffold_demo(out_dir: pathlib.Path) -> Tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    schema = """CREATE TABLE invoices (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  amount_cents INT NOT NULL
);
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices FORCE ROW LEVEL SECURITY;
CREATE POLICY invoices_tenant_iso ON invoices
  USING (tenant_id = current_setting('app.current_tenant_id')::uuid);
"""
    queries = """SELECT id, amount_cents FROM invoices WHERE tenant_id = $1 AND id = $2;
"""
    cfg = {
        "app_name": "acme-b2b-billing",
        "app_db_role": {"name": "app_runtime", "is_superuser": False, "bypass_rls": False},
        "cache_key_templates": ["tenant:{tenant_id}:invoice:{id}"],
        "storage_path_templates": ["s3://acme-docs/{tenant_id}/invoices/{id}.pdf"],
    }
    s_p = out_dir / "schema.sql"
    q_p = out_dir / "queries.sql"
    c_p = out_dir / "tenancy_config.json"
    s_p.write_text(schema, encoding="utf-8")
    q_p.write_text(queries, encoding="utf-8")
    c_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return s_p, q_p, c_p


def run_self_test() -> int:
    print("[-] Running Multi-Tenant RLS & Tenant-Isolation Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Hardened B2B SaaS RLS Schema + Queries + Config -> ISOLATION_VERIFIED (100/100)
        s_p, q_p, c_p = scaffold_demo(tmp_dir / "clean")
        ok_rep = audit_multi_tenancy(
            s_p.read_text(encoding="utf-8"),
            q_p.read_text(encoding="utf-8"),
            json.loads(c_p.read_text(encoding="utf-8")),
        )
        assert ok_rep["summary"]["verdict"] == "ISOLATION_VERIFIED" and ok_rep["summary"]["isolation_score"] == 100
        print("  [1] Hardened Multi-Tenant RLS   : PASS (Score: 100, Verdict: ISOLATION_VERIFIED)")

        # Test 2: Leaky Multi-Tenant Setup -> CROSS_TENANT_LEAK_RISK triggering TENANT-001..TENANT-006
        bad_schema = "CREATE TABLE customer_notes (id UUID PRIMARY KEY, body TEXT NOT NULL);"
        bad_queries = "DELETE FROM customer_notes WHERE id = $1;"
        bad_cfg = {
            "app_name": "leaky-saas",
            "app_db_role": {"name": "postgres", "is_superuser": True, "bypass_rls": True},
            "cache_key_templates": ["notes:latest:{id}"],
        }
        bad_rep = audit_multi_tenancy(bad_schema, bad_queries, bad_cfg)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "CROSS_TENANT_LEAK_RISK"
        assert {"TENANT-001", "TENANT-002", "TENANT-003", "TENANT-004", "TENANT-005", "TENANT-006"}.issubset(rules)
        print(f"  [2] Cross-Tenant Leak Gate      : PASS (Score: {bad_rep['summary']['isolation_score']}, Rules: {sorted(rules)})")

        # Test 3: Global Exempt Tables Ignored Cleanly
        exempt_rep = audit_multi_tenancy("CREATE TABLE schema_migrations (version TEXT PRIMARY KEY);")
        assert exempt_rep["summary"]["tables_audited"] == 0 and exempt_rep["summary"]["isolation_score"] == 100
        print("  [3] Global Exempt Tables Filter : PASS (0 false positives on schema_migrations)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "TENANT-002" in md and "CROSS_TENANT_LEAK_RISK" in md
        print(f"  [4] Markdown Isolation Report   : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(s_p).name == "schema.sql"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="multi-tenant-rls-auditor",
        description="Zero-dependency offline Multi-Tenant Row-Level Security & Tenant-Isolation Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold starter schema.sql, queries.sql, and tenancy_config.json")
    p_init.add_argument("--out", required=True, help="Output directory")

    p_aud = sub.add_parser("audit", help="Audit PostgreSQL schema, queries, and tenancy config for cross-tenant leaks")
    p_aud.add_argument("--schema", required=True, help="Path to schema.sql")
    p_aud.add_argument("--queries", help="Optional path to queries.sql")
    p_aud.add_argument("--config", help="Optional path to tenancy_config.json")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        s_p, q_p, c_p = scaffold_demo(pathlib.Path(args.out).resolve())
        print(f"[+] Created multi-tenant demo files: {s_p}, {q_p}, {c_p}")
        return 0

    if args.command == "audit":
        schema_sql = _ensure_safe_file(pathlib.Path(args.schema)).read_text(encoding="utf-8")
        queries_sql = _ensure_safe_file(pathlib.Path(args.queries)).read_text(encoding="utf-8") if args.queries else ""
        cfg = json.loads(_ensure_safe_file(pathlib.Path(args.config)).read_text(encoding="utf-8")) if args.config else {}
        rep = audit_multi_tenancy(schema_sql, queries_sql, cfg)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "CROSS_TENANT_LEAK_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
