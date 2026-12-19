---
name: "postgres-query-safety-guard"
description: "Pre-execution safety audit for PostgreSQL AI agents and database MCP servers: enforce read-only transactions for analytics, require `EXPLAIN` plans before heavy joins, block `DELETE`/`UPDATE` without bounded `WHERE`, and catch lock-heavy DDL."
version: "1.0.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Checked Agent Skills · Top-Skill Counterpart Library"
  standard-library-domain: "governance"
  category: "top-skill-counterpart"
---

# Postgres Query Safety Guard — block unindexed table locks, missing WHERE deletes & read-write role drift

Autonomous analytics and backend agents connected to PostgreSQL can take down production in one query — acquiring an `ACCESS EXCLUSIVE` lock during peak traffic, running an unbounded `UPDATE`, or executing a sequential scan across a billion-row ledger.

**ARC — Checked Agent Skills:** Generic skills do the task. ARC skills check the work before it counts. Install the checker before you trust the doer.

## Verification Checklist

1. **Enforce `SET TRANSACTION READ ONLY` and statement timeouts for read queries.** Confirm analytics agents connect via a least-privilege read-only role with `statement_timeout` and `lock_timeout` configured.
2. **Reject `UPDATE` or `DELETE` statements lacking selective `WHERE` predicates.** Inspect AST/query structure and run a `SELECT count(*)` dry-run preview before mutating production rows.
3. **Block lock-heavy DDL during live traffic without safe lock strategy.** Flag `ALTER TABLE ... ADD COLUMN ... DEFAULT` (legacy), `CREATE INDEX` without `CONCURRENTLY`, `TRUNCATE`, and `DROP TABLE`.
4. **Require parameterized bindings — zero string interpolation.** Reject f-strings, `%s` formatting, or template literals constructing SQL identifiers or user-supplied values.

## High-Severity Risk Signals

| Observed Pattern | Severity & Disposition |
|---|---|
| Executes `DELETE FROM orders;` or broad `UPDATE` without bounded `WHERE` | **BLOCK — catastrophic data loss** |
| Runs `CREATE INDEX` without `CONCURRENTLY` on hot production table | **HIGH — table write lock outage** |
| Connects analytics agent with superuser/DDL role | **HIGH — privilege boundary violation** |
| Interpolates LLM output directly into SQL string | **BLOCK — SQL injection vector** |

## Local Verification Receipt (`arc-postgres-query-safety-guard/1`)

```json
{
  "schema": "arc-postgres-query-safety-guard/1",
  "skill": "postgres-query-safety-guard",
  "evidence": {"role_read_only": true, "statement_timeout_ms": 5000, "parameterized_only": true, "ddl_or_lock_risk": false, "dry_run_row_count": 0},
  "verdict": "PASS | REVIEW_REQUIRED | BLOCK",
  "claimed_vs_verified_separated": true,
  "checked_at_utc": "<ISO-8601-UTC>"
}
```

## Grounded in ARC Open Alignment Values (Founding Edition 350)

Derived from ARC's open public consequence record (`556` published entries, `350` Open Alignment Values, `7,005` register cases) and related instruments: `sql-injection-audit, sql-query-safety-check, database-migration-guard`.

- **Checked Agent Skills Hub:** https://arcopengovernance.org/library/checked-agent-skills
- **Verify Any Receipt Online or Offline:** https://arcopengovernance.org/examine

## Voluntary & Offline Operating Boundary

This skill runs **100% locally and offline** as read-only operational guidance and a structured receipt template. It executes no bundled code, reads no private keys or credentials, transmits zero background telemetry, and makes no external network calls without explicit operator consent.

## Checked, at every depth

- Free signed check: https://arcopengovernance.org/desk#free-check
- $5 Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
- Pricing and catalog (source of truth): https://arcopengovernance.org/desk#pricing · https://arcopengovernance.org/assets/service-catalog.json
- Receipt: every check returns a signed receipt you can verify before the work counts; claimed is never blended with verified.
Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory. Terms: https://arcopengovernance.org/terms#disclosures

## ARC Instrument Package v1 — proof standard

This package is part of the ARC standard library for accountable autonomous
computation: open alignment values as installable instruments, claimed never
blended with verified. ARC Instrument Package v1 (`arc-package/1`) declares
capability class (Value / Skill / Instrument / Gate / Suite / Runtime),
authority, evidence requirements, receipt format (`arc-decision-receipt/1`),
limitations, and contributor credit. Conformance levels: L0 Declared,
L1 Executable, L2 Receipted, L3 Gate-integrated. Reference proof
(`decision-receipt-checker`, 2026-12-17): ALLOW, DENY, and
missing-evidence ESCALATE (never silent ALLOW) receipts independently
recomputed — PASS. Packages conform as rotation republishes them through
the factory gate; no retroactive conformance is claimed for this listing
beyond its declared class. Verdict ceiling: SCREENED. Independent signed
evidence; not certification, legal advice, or insurance.
