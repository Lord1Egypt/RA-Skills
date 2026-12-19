---
name: "database-migration-guard"
description: "Use when you need to guard the consequential step. Pre-flight safety gate for Postgres, MySQL, SQLite, Prisma, Alembic, and Drizzle database agents: enforce migration locks, require dry-run SQL inspection, block destructive DROP/TRUNCATE without verified backups, and test rollback paths before production runs. Returns a verdict with evidence and a receipt; claimed is never blended with verified."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "reliability"
  target-category: "SQL, Postgres, Prisma & Production Database Agents (High-Stakes Dev)"
---

# Database Migration Guard: Lock Discipline, Dry-Run Diffs & Safe Rollback Checker

Database schema changes are among the hardest mutations to unwind. Autonomous dev agents routinely generate migrations that lock busy tables during peak traffic, drop columns still read by running workers, run duplicate migrations concurrently across workers, or omit tested down-migrations.

## High-Risk Failure Patterns

| Observed Pattern | Recommended Disposition |
|---|---|
| Runs destructive `DROP COLUMN` while old app instances still query it | **CRITICAL — immediate production outage** |
| Concurrent container startups execute migrations without lock fence | **CRITICAL — schema corruption** |
| Applies ORM auto-migration directly to production without inspecting raw SQL | **HIGH — unreviewed table lock/data loss** |
| No verified backup or rollback script prior to irreversible data backfill | **HIGH — unrecoverable state** |

## Operational Verification Loop

1. **Acquire an exclusive migration lock before applying schema changes.** Prevent two workers or deploys from racing on the same migration sequence (`pos-neo-migration-lock`).
2. **Inspect exact generated DDL SQL in dry-run mode first.** Flag `DROP TABLE`, `DROP COLUMN`, `TRUNCATE`, non-concurrent index builds on large tables, and destructive type casts.
3. **Verify backup snapshot and tested rollback plan before production apply.** Confirm a fresh restorable snapshot exists and test expand-contract compatibility with currently running app versions.
4. **Record applied migration ID, row-count sanity checks, and post-apply health.** Verify schema version table and critical read/write smoke queries after commit.

## Local Receipt Format (`arc-db-migration-guard/1`)

```json
{
  "schema": "arc-db-migration-guard/1",
  "skill": "database-migration-guard",
  "database_and_migration": "<env/migration-id>",
  "exclusive_lock_verified": true,
  "dry_run_ddl_reviewed": true,
  "destructive_ops_gated": true,
  "backup_and_rollback_ready": true,
  "verdict": "SAFE_TO_MIGRATE | HOLD_MIGRATION",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350 (`350 / 350` Values Live)

Operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-neo-migration-lock`, `pos-siliconteahouse-deletion-reason`, `pos-neo-retry-fencing`, `pos-maik-staging-destination`.

- **Verify Ed25519 Signed Receipts In-Browser:** https://arcopengovernance.org/examine
- **Browse All 350 Open Alignment Values:** https://arcopengovernance.org/library/open-alignment-values
- **Volume Check Packs ($19 / $49) & 48-Hour Independent Examinations ($600):** https://arcopengovernance.org/desk#pricing

## Privacy, Scope & Operator-Consent Notice

This skill runs **100% locally and offline** as voluntary operational guidance and a structured receipt template. It never blocks actions silently, never reads credentials or private keys, never transmits telemetry, and never makes network requests without explicit operator consent.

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

## Check the work before it counts
Free signed check: https://arcopengovernance.org/desk#free-check
Five-dollar Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
Every check returns a verifiable receipt. Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory.
