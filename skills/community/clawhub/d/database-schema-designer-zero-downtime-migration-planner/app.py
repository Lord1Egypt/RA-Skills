#!/usr/bin/env python3
"""
Database Schema Designer & Zero-Downtime Migration Planner CLI
Author: Mohammad Nazir / Vexora AI
License: MIT / Zero-Cost Standard Library Python 3.10+ ($0.00)
"""

import argparse
import datetime
import json
import os
import re
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Any, Dict, List, Tuple


def _strip_sql_comments(sql: str) -> str:
    no_block = re.sub(r"/\*[\s\S]*?\*/", " ", sql)
    return re.sub(r"--[^\n]*", "", no_block)


def audit_sql_text(sql: str, dialect: str = "postgres") -> Dict[str, Any]:
    """Static analysis of SQL migration text for table-locking and destructive DDL hazards."""
    clean = _strip_sql_comments(sql)
    statements = [s.strip() for s in clean.split(";") if s.strip()]
    findings: List[Dict[str, Any]] = []

    for idx, stmt in enumerate(statements, 1):
        upper = re.sub(r"\s+", " ", stmt).upper()

        # DDL-001: Non-concurrent CREATE INDEX in Postgres
        if dialect.lower() == "postgres" and re.search(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", upper):
            if "CONCURRENTLY" not in upper:
                findings.append({
                    "rule_id": "DDL-001",
                    "severity": "HIGH",
                    "statement_index": idx,
                    "title": "Non-concurrent CREATE INDEX locks writes in PostgreSQL",
                    "remediation": "Use `CREATE INDEX CONCURRENTLY IF NOT EXISTS ...` outside a transaction block.",
                    "snippet": stmt[:120],
                })

        # DDL-002: ADD COLUMN ... NOT NULL without DEFAULT
        if re.search(r"\bALTER\s+TABLE\b.*\bADD\s+(?:COLUMN\s+)?\w+.*\bNOT\s+NULL\b", upper):
            if "DEFAULT" not in upper:
                findings.append({
                    "rule_id": "DDL-002",
                    "severity": "HIGH",
                    "statement_index": idx,
                    "title": "ADD COLUMN NOT NULL without DEFAULT causes table rewrite/lock",
                    "remediation": "Add column as nullable first (Phase 1), backfill rows (Phase 2), then enforce NOT NULL (Phase 3).",
                    "snippet": stmt[:120],
                })

        # DDL-003: Destructive DROP TABLE / TRUNCATE / DROP COLUMN
        if re.search(r"\b(?:DROP\s+TABLE|TRUNCATE\s+(?:TABLE\s+)?|DROP\s+COLUMN)\b", upper):
            findings.append({
                "rule_id": "DDL-003",
                "severity": "CRITICAL",
                "statement_index": idx,
                "title": "Destructive DDL (DROP TABLE / TRUNCATE / DROP COLUMN) breaks active queries",
                "remediation": "Decouple via 3-Phase Expand-Contract and verify zero live code references before dropping.",
                "snippet": stmt[:120],
            })

        # DDL-004: ALTER COLUMN ... TYPE
        if re.search(r"\bALTER\s+COLUMN\b.*\bTYPE\b", upper):
            findings.append({
                "rule_id": "DDL-004",
                "severity": "MEDIUM",
                "statement_index": idx,
                "title": "ALTER COLUMN TYPE triggers full table rewrite lock",
                "remediation": "Create a new column with target type, dual-write, backfill, then swap references.",
                "snippet": stmt[:120],
            })

        # DDL-005: Missing IF NOT EXISTS / IF EXISTS idempotency guard
        if re.search(r"\bCREATE\s+(?:TABLE|UNIQUE\s+INDEX|INDEX)\b", upper) and "IF NOT EXISTS" not in upper:
            findings.append({
                "rule_id": "DDL-005",
                "severity": "LOW",
                "statement_index": idx,
                "title": "Missing IF NOT EXISTS idempotency guard",
                "remediation": "Add `IF NOT EXISTS` so repeated runs remain safely idempotent.",
                "snippet": stmt[:120],
            })

    deductions = {"CRITICAL": 40, "HIGH": 25, "MEDIUM": 15, "LOW": 5}
    score = 100
    for f in findings:
        score -= deductions.get(f["severity"], 5)
    score = max(0, min(100, score))

    has_crit = any(f["severity"] == "CRITICAL" for f in findings)
    has_high = any(f["severity"] == "HIGH" for f in findings)
    if has_crit or score < 60:
        verdict = "BLOCK_LOCKING_DDL"
    elif has_high or score < 85:
        verdict = "REQUIRES_REVIEW"
    else:
        verdict = "SAFE_ZERO_DOWNTIME"

    return {
        "dialect": dialect.lower(),
        "statements_analyzed": len(statements),
        "safety_score": score,
        "verdict": verdict,
        "findings_count": len(findings),
        "findings": findings,
    }


def generate_expand_contract_migration(
    name: str,
    table: str,
    action: str,
    column: str,
    col_type: str = "TEXT",
    output_dir: str = "./migrations",
) -> Tuple[Path, Path]:
    """Generate paired zero-downtime Expand-Contract UP and DOWN SQL migration files."""
    slug = re.sub(r"[^a-zA-Z0-9_]+", "_", name.strip().lower()).strip("_") or "migration"
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M%S")
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    up_path = out / f"{ts}_{slug}_up.sql"
    down_path = out / f"{ts}_{slug}_down.sql"

    if action == "create-index":
        idx_name = f"idx_{table}_{column}"
        up_sql = (
            f"-- Phase 1 (Expand): Non-blocking concurrent index creation\n"
            f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {idx_name} ON {table} ({column});\n"
        )
        down_sql = (
            f"-- Rollback: Drop index concurrently without blocking writes\n"
            f"DROP INDEX CONCURRENTLY IF EXISTS {idx_name};\n"
        )
    elif action == "rename-column":
        new_col = f"{column}_v2"
        up_sql = (
            f"-- Phase 1 (Expand): Add new nullable column for dual-write backfill\n"
            f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {new_col} {col_type};\n"
            f"-- Phase 2: Deploy dual-write app code and backfill `{new_col}` from `{column}` in batches.\n"
            f"-- Phase 3 (Contract): Drop `{column}` in a separate follow-up migration after cutover.\n"
        )
        down_sql = (
            f"-- Rollback Phase 1 Expand (only safe before Phase 3 cutover)\n"
            f"ALTER TABLE {table} DROP COLUMN IF EXISTS {new_col};\n"
        )
    else:  # add-column
        up_sql = (
            f"-- Phase 1 (Expand): Add nullable column safely without table rewrite\n"
            f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {col_type};\n"
        )
        down_sql = (
            f"-- Rollback: Remove newly added column\n"
            f"ALTER TABLE {table} DROP COLUMN IF EXISTS {column};\n"
        )

    up_path.write_text(up_sql, encoding="utf-8")
    down_path.write_text(down_sql, encoding="utf-8")
    return up_path, down_path


def generate_mermaid_er(schema_sql: str) -> str:
    """Parse CREATE TABLE and REFERENCES clauses into a clean Mermaid erDiagram."""
    clean = _strip_sql_comments(schema_sql)
    table_pattern = re.compile(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?(\w+)[`\"\]]?\s*\(([\s\S]*?)\);",
        re.IGNORECASE,
    )
    ref_pattern = re.compile(r"REFERENCES\s+[`\"\[]?(\w+)[`\"\]]?", re.IGNORECASE)

    lines: List[str] = ["erDiagram"]
    relations: List[str] = []

    for m in table_pattern.finditer(clean):
        table_name = m.group(1)
        body = m.group(2)
        lines.append(f"    {table_name} {{")
        for raw_line in body.split(","):
            part = raw_line.strip()
            if not part:
                continue
            upper_p = part.upper()
            if upper_p.startswith(("PRIMARY KEY", "FOREIGN KEY", "UNIQUE", "CONSTRAINT", "CHECK")):
                rm = ref_pattern.search(part)
                if rm:
                    relations.append(f"    {rm.group(1)} ||--o{{ {table_name} : references")
                continue
            tokens = part.split()
            if len(tokens) >= 2:
                col_name = tokens[0].strip('`"[]')
                col_type = re.sub(r"[^A-Za-z0-9_]", "", tokens[1])
                key_tag = " PK" if "PRIMARY KEY" in upper_p else (" FK" if "REFERENCES" in upper_p else "")
                lines.append(f"        {col_type} {col_name}{key_tag}")
                rm = ref_pattern.search(part)
                if rm:
                    relations.append(f"    {rm.group(1)} ||--o{{ {table_name} : references")
        lines.append("    }")

    for rel in sorted(set(relations)):
        lines.append(rel)
    return "\n".join(lines) + "\n"


def run_self_tests() -> bool:
    """Run 5 deterministic isolated tests inside tempfile.TemporaryDirectory()."""
    print("[-] Running DB Schema & Zero-Downtime Migration Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory(prefix="vexora_db_mig_test_") as tmpdir:
        # Test 1: Safe Zero-Downtime Migration PASS
        safe_sql = (
            "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT);\n"
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_email ON users (email);\n"
        )
        r1 = audit_sql_text(safe_sql, dialect="postgres")
        t1 = r1["verdict"] == "SAFE_ZERO_DOWNTIME" and r1["safety_score"] == 100
        print(f"  [1] Safe Zero-Downtime SQL  : {'PASS' if t1 else 'FAIL'} (Score: {r1['safety_score']}, Verdict: {r1['verdict']})")

        # Test 2: Locking CREATE INDEX + DROP TABLE BLOCK
        bad_sql = (
            "CREATE INDEX idx_orders_user ON orders (user_id);\n"
            "ALTER TABLE orders ADD COLUMN status TEXT NOT NULL;\n"
            "DROP TABLE legacy_orders;\n"
        )
        r2 = audit_sql_text(bad_sql, dialect="postgres")
        ids2 = {f["rule_id"] for f in r2["findings"]}
        t2 = r2["verdict"] == "BLOCK_LOCKING_DDL" and {"DDL-001", "DDL-002", "DDL-003"}.issubset(ids2)
        print(f"  [2] Locking & Drop DDL Gate : {'PASS' if t2 else 'FAIL'} (Score: {r2['safety_score']}, Rules: {sorted(ids2)})")

        # Test 3: Expand-Contract UP/DOWN Migration Generation
        up_p, down_p = generate_expand_contract_migration(
            "add_email_idx", "users", "create-index", "email", output_dir=tmpdir
        )
        t3 = up_p.is_file() and down_p.is_file() and "CONCURRENTLY" in up_p.read_text(encoding="utf-8")
        print(f"  [3] Expand-Contract Gen     : {'PASS' if t3 else 'FAIL'} ({up_p.name})")

        # Test 4: Mermaid ER Diagram Generation
        schema_sql = (
            "CREATE TABLE IF NOT EXISTS orgs (id INTEGER PRIMARY KEY, name TEXT);\n"
            "CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY, org_id INTEGER REFERENCES orgs(id));\n"
        )
        er = generate_mermaid_er(schema_sql)
        t4 = "erDiagram" in er and "orgs ||--o{ members : references" in er
        print(f"  [4] Mermaid ER Diagram Gen  : {'PASS' if t4 else 'FAIL'} ({len(er.splitlines())} lines)")

        # Test 5: Isolated SQLite DDL Dry-Run Execution
        db_file = os.path.join(tmpdir, "dryrun.db")
        with closing(sqlite3.connect(db_file)) as conn:
            conn.executescript(schema_sql)
            tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()]
        t5 = "orgs" in tables and "members" in tables
        print(f"  [5] SQLite DDL Dry-Run      : {'PASS' if t5 else 'FAIL'} (Tables: {sorted(tables)})")

        return all([t1, t2, t3, t4, t5])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Database Schema Designer & Zero-Downtime Migration Planner (Vexora AI)",
        prog="app.py",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    p_aud = subparsers.add_parser("audit-sql", help="Audit a SQL migration file for locking DDL hazards")
    p_aud.add_argument("sql_file", help="Path to SQL migration file")
    p_aud.add_argument("--dialect", choices=["postgres", "sqlite"], default="postgres")
    p_aud.add_argument("--json", action="store_true", help="Output JSON")
    p_aud.add_argument("--strict", action="store_true", help="Exit 1 unless SAFE_ZERO_DOWNTIME")

    p_gen = subparsers.add_parser("generate-migration", help="Generate paired Expand-Contract UP/DOWN SQL scripts")
    p_gen.add_argument("--name", required=True, help="Migration slug")
    p_gen.add_argument("--table", required=True, help="Target table name")
    p_gen.add_argument("--action", choices=["add-column", "rename-column", "create-index"], required=True)
    p_gen.add_argument("--column", required=True, help="Target column name")
    p_gen.add_argument("--col-type", default="TEXT", help="SQL column data type")
    p_gen.add_argument("--output-dir", default="./migrations", help="Output directory")

    p_er = subparsers.add_parser("generate-er", help="Export Mermaid erDiagram from a SQL schema file")
    p_er.add_argument("schema_file", help="Path to SQL schema file")
    p_er.add_argument("--output", type=str, help="Optional output .mmd file path")

    subparsers.add_parser("self-test", help="Run built-in 5-case isolated self-test suite")

    args = parser.parse_args()

    if args.command == "audit-sql":
        if not os.path.isfile(args.sql_file):
            print(f"Error: SQL file not found: {args.sql_file}", file=sys.stderr)
            sys.exit(1)
        sql_txt = Path(args.sql_file).read_text(encoding="utf-8", errors="ignore")
        res = audit_sql_text(sql_txt, dialect=args.dialect)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Dialect: {res['dialect']} | Score: {res['safety_score']}/100 | Verdict: {res['verdict']}")
            for f in res["findings"]:
                print(f"  - [{f['severity']}] {f['rule_id']}: {f['title']} -> {f['remediation']}")
        if args.strict:
            sys.exit(0 if res["verdict"] == "SAFE_ZERO_DOWNTIME" else 1)
        sys.exit(0 if res["verdict"] != "BLOCK_LOCKING_DDL" else 1)

    elif args.command == "generate-migration":
        up_p, down_p = generate_expand_contract_migration(
            args.name, args.table, args.action, args.column, args.col_type, args.output_dir
        )
        print(f"Generated UP  : {up_p}\nGenerated DOWN: {down_p}")
        sys.exit(0)

    elif args.command == "generate-er":
        if not os.path.isfile(args.schema_file):
            print(f"Error: Schema file not found: {args.schema_file}", file=sys.stderr)
            sys.exit(1)
        er_txt = generate_mermaid_er(Path(args.schema_file).read_text(encoding="utf-8", errors="ignore"))
        if args.output:
            Path(args.output).write_text(er_txt, encoding="utf-8")
            print(f"Mermaid ER diagram written to: {args.output}")
        else:
            print(er_txt)
        sys.exit(0)

    elif args.command == "self-test":
        ok = run_self_tests()
        if ok:
            print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
            sys.exit(0)
        print("\n[-] One or more self-tests failed! EXIT CODE 1.")
        sys.exit(1)

    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
