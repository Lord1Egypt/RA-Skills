#!/usr/bin/env python3
"""
SQLShield — Local-First Zero-Downtime SQL & Schema Migration Auditor (Zero Dependencies)

Scans .sql migration files, Prisma/Drizzle schemas, and Python/JS ORM models offline to catch:
  - SQL-001 (CRITICAL): Destructive DROP TABLE / DROP COLUMN / TRUNCATE without safe backup/guard
  - SQL-002 (CRITICAL): DELETE / UPDATE without a WHERE clause
  - SQL-003 (HIGH): Table-locking ADD COLUMN ... NOT NULL without DEFAULT on live Postgres tables
  - SQL-004 (HIGH): CREATE INDEX without CONCURRENTLY in Postgres migrations (blocks writes)
  - SQL-005 (MEDIUM): Foreign key column defined without an explicit index (causes slow joins & locks)
  - SQL-006 (MEDIUM): SELECT * usage in application queries (over-fetching & schema-drift risk)

Usage:
  python scripts/sql_auditor.py --path .
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

SKIP_DIRS = {".git", "node_modules", ".next", ".venv", "venv", "__pycache__", "dist", "build", "out"}
SQL_EXTS = {".sql", ".prisma", ".py", ".js", ".ts", ".jsx", ".tsx"}

DROP_RE = re.compile(r"\b(?:DROP\s+TABLE|DROP\s+COLUMN|TRUNCATE\s+TABLE)\b", re.IGNORECASE)
UNBOUNDED_DML_RE = re.compile(r"\b(?:DELETE\s+FROM|UPDATE)\s+[A-Za-z0-9_.\"`]+(?![^;\n]*\bWHERE\b)", re.IGNORECASE)
LOCKING_ADD_COL_RE = re.compile(r"\bADD\s+COLUMN\b[^;\n]*\bNOT\s+NULL\b(?![^;\n]*\bDEFAULT\b)", re.IGNORECASE)
NON_CONCURRENT_IDX_RE = re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?!CONCURRENTLY\b)", re.IGNORECASE)
SELECT_STAR_RE = re.compile(r"\bSELECT\s+\*\s+FROM\b", re.IGNORECASE)
FK_NO_IDX_PY_RE = re.compile(r"ForeignKey\([^)]*\)(?![^\n]*index\s*=\s*True)")

PENALTIES = {"CRITICAL": 25, "HIGH": 12, "MEDIUM": 6}
ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}


def audit_sql(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Target path not found: {root}")

    findings: List[Dict[str, Any]] = []
    files_scanned = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            fp = Path(dirpath) / fname
            if fp.suffix.lower() not in SQL_EXTS or fp.name == "sql_auditor.py":
                continue
            try:
                if fp.stat().st_size > 512 * 1024:
                    continue
                text = fp.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            files_scanned += 1
            rel = fp.relative_to(root).as_posix()
            is_sql = fp.suffix.lower() == ".sql"

            for lineno, line in enumerate(text.splitlines(), start=1):
                s = line.strip()
                if not s or s.startswith("--") or s.startswith("#") or s.startswith("//"):
                    continue

                if DROP_RE.search(line):
                    findings.append({
                        "rule_id": "SQL-001",
                        "severity": "CRITICAL",
                        "file": rel,
                        "line": lineno,
                        "issue": "Destructive DROP TABLE / DROP COLUMN / TRUNCATE statement detected.",
                        "fix": "Use expand-and-contract zero-downtime pattern: stop reading column first, archive/backup, then drop in a separate release.",
                    })
                if is_sql and UNBOUNDED_DML_RE.search(line) and not s.lower().startswith("create"):
                    findings.append({
                        "rule_id": "SQL-002",
                        "severity": "CRITICAL",
                        "file": rel,
                        "line": lineno,
                        "issue": "DELETE or UPDATE statement missing a WHERE clause (full-table overwrite/wipe risk).",
                        "fix": "Add an explicit WHERE filter or wrap inside a reviewed transaction with row-count verification.",
                    })
                if LOCKING_ADD_COL_RE.search(line):
                    findings.append({
                        "rule_id": "SQL-003",
                        "severity": "HIGH",
                        "file": rel,
                        "line": lineno,
                        "issue": "ADD COLUMN ... NOT NULL without DEFAULT locks table writes on live databases.",
                        "fix": "Add column as NULLABLE first (or with a constant DEFAULT), backfill in batches, then add NOT NULL constraint.",
                    })
                if is_sql and NON_CONCURRENT_IDX_RE.search(line):
                    findings.append({
                        "rule_id": "SQL-004",
                        "severity": "HIGH",
                        "file": rel,
                        "line": lineno,
                        "issue": "CREATE INDEX without CONCURRENTLY blocks table writes during index build.",
                        "fix": "Use `CREATE INDEX CONCURRENTLY ...` in PostgreSQL production migrations.",
                    })
                if fp.suffix.lower() == ".py" and FK_NO_IDX_PY_RE.search(line):
                    findings.append({
                        "rule_id": "SQL-005",
                        "severity": "MEDIUM",
                        "file": rel,
                        "line": lineno,
                        "issue": "SQLAlchemy ForeignKey column missing `index=True` (causes slow joins and delete locks).",
                        "fix": "Add `index=True` to the ForeignKey Column definition.",
                    })
                if SELECT_STAR_RE.search(line):
                    findings.append({
                        "rule_id": "SQL-006",
                        "severity": "MEDIUM",
                        "file": rel,
                        "line": lineno,
                        "issue": "SELECT * query detected (over-fetches columns and risks schema-drift bugs).",
                        "fix": "Select only the explicit columns required by the query.",
                    })

    findings.sort(key=lambda x: (ORDER.get(x["severity"], 9), x["file"], x["line"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in ("CRITICAL", "HIGH", "MEDIUM")}
    penalty = sum(counts[k] * PENALTIES[k] for k in counts)
    score = max(0, 100 - penalty)
    verdict = "BLOCK_MIGRATION" if (counts["CRITICAL"] > 0 or score < 60) else ("REVIEW_LOCKS" if (counts["HIGH"] > 0 or score < 85) else "SAFE_TO_MIGRATE")

    return {
        "target": str(root),
        "files_scanned": files_scanned,
        "db_safety_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:50],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="SQLShield — Zero-Downtime SQL & Schema Migration Auditor")
    parser.add_argument("--path", default=".", help="Path to repository or migrations folder")
    args = parser.parse_args()
    try:
        report = audit_sql(args.path)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
