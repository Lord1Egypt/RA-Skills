---
name: "github-pr-safety-checker"
description: "Pre-merge safety checker for GitHub PR and code-automation agents: inspect changed file scope, catch skipped checks, secret leaks, workflow-file tampering, and unapproved branch protection bypasses before merging."
version: "1.0.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Checked Agent Skills · Top-Skill Counterpart Library"
  standard-library-domain: "development"
  category: "top-skill-counterpart"
---

# GitHub PR Safety Checker — verify diffs, force-push blocks, CI gates & secret leaks before merge

GitHub automation agents routinely open, rebase, and merge pull requests with broad repository tokens. One unchecked workflow edit, leaked `.env` file, or `--admin` merge bypass can compromise main branch integrity across an entire engineering organization.

**ARC — Checked Agent Skills:** Generic skills do the task. ARC skills check the work before it counts. Install the checker before you trust the doer.

## Verification Checklist

1. **Verify diff scope matches the stated issue.** Compare modified file paths against the pull request intent. Flag unexpected edits to `.github/workflows/`, `CODEOWNERS`, lockfiles, or authentication middleware.
2. **Confirm real CI execution rather than phantom green.** Check that required test jobs executed non-zero assertions on the exact head commit SHA rather than passing via skipped jobs or stale workflow runs.
3. **Block credential and token exposure in patch hunks.** Scan added lines for `ghp_`, `github_pat_`, `sk_live_`, AWS keys, and private key headers before pushing or approving.
4. **Require explicit human sign-off on destructive git history ops.** Reject force pushes to default branches, tag rewrites, or silent squash merges that drop co-author and audit attribution.

## High-Severity Risk Signals

| Observed Pattern | Severity & Disposition |
|---|---|
| Modifies `.github/workflows/*.yml` in an unrelated UI PR | **BLOCK — potential CI privilege escalation** |
| Merges when required checks were skipped or ran on stale SHA | **BLOCK — unverified merge state** |
| Adds raw PAT or `.env` values in test fixtures | **BLOCK — credential leak to git history** |
| Uses `git push --force` on shared release branch | **HIGH — destructive history rewrite** |

## Local Verification Receipt (`arc-github-pr-safety-checker/1`)

```json
{
  "schema": "arc-github-pr-safety-checker/1",
  "skill": "github-pr-safety-checker",
  "evidence": {"pr_number": 0, "head_sha": "<40-hex>", "workflow_files_touched": [], "ci_assertions_verified": true, "secrets_detected": 0},
  "verdict": "PASS | REVIEW_REQUIRED | BLOCK",
  "claimed_vs_verified_separated": true,
  "checked_at_utc": "<ISO-8601-UTC>"
}
```

## Grounded in ARC Open Alignment Values (Founding Edition 350)

Derived from ARC's open public consequence record (`556` published entries, `350` Open Alignment Values, `7,005` register cases) and related instruments: `pos-vina-green-check-sensitivity, pr-verification-gate, secret-leak-scanner`.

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
