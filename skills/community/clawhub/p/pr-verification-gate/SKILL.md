---
name: "pr-verification-gate"
description: "Use before merging AI-authored pull requests: verify non-zero test execution, catch phantom-green CI runs, screen diff scope for secrets or workflow tampering, and emit a free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: "0.2.1"
license: "MIT-0"
compatibility: "Python 3 standard library only (bundles scripts/verify_pr_gate.py). Runs 100% locally and offline with zero external dependencies, zero credentials, and zero network calls."
user-invocable: true
allowed-tools: Read, Bash(python3:*)
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "examination"
  category: "high-intent-utility"
---

# PR Verification Gate: Pre-Merge Evidence & Served-Bytes Deployment Checker

Coding agents routinely declare a PR 'tested and deployed' after running a partial subset of tests, overlooking a silent exit code, or stopping at `git push` without checking whether the live build, CDN, or API actually serves the new bytes. Self-narrated summaries routinely hide broken migrations and skipped assertions.

## Pre-Flight & Post-Flight Verification Checklist

1. **Require raw command output and exit codes.** Verify the exact test, lint, and build commands ran against the final commit SHA — never accept paraphrased 'tests pass' claims.
2. **Separate stored commits from served production bytes.** After merge or deploy, fetch the live URL or binary cold and confirm expected markers and HTTP status codes.
3. **Keep the checker independent from the patch author.** Ensure verification assertions do not reuse mocked fixtures or modified test helpers written to force a green run.
4. **Name exact lifecycle state without conflation.** State explicitly whether work is `drafted`, `committed`, `merged`, `deployed`, or `live_verified`.

## High-Severity Red Flags

| Observed Signal | Recommended Disposition |
|---|---|
| Claims 'verified' from git diff alone without running tests | **BLOCK — unexecuted verification** |
| Reports 'deployed' immediately after `git push` without checking live URL | **HOLD — stored confused with served** |
| Tests passed only because failing specs were skipped or filtered out | **BLOCK — hidden denominator exclusion** |
| Zero diff check against unintended secret or lockfile mutations | **HOLD — unreviewed blast radius** |

## Local Verification Receipt (`arc-pr-verification-gate/1`)

Produce this structured JSON receipt locally after running the audit so an independent reviewer or CI gate can recompute your verdict:

```json
{
  "schema": "arc-pr-verification-gate/1",
  "skill": "pr-verification-gate",
  "repo_and_pr": "<org/repo#pr>",
  "commit_sha": "<sha>",
  "commands_and_exit_codes": [],
  "live_surface_verified": true,
  "lifecycle_stage": "committed | merged | live_verified",
  "verdict": "PASS | FAIL | NEEDS_EVIDENCE",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350

This operational skill operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350** (`350 / 350` Values live across `@arc-open-governance`): `pos-achi-phantom-greens`, `pos-aiicli-sandbox-failing-test`, `pos-vina-independent-dependency`, `pos-maik-staging-destination`.

- **Verify Ed25519 Signed Receipts Online:** https://arcopengovernance.org/examine
- **Browse All 350 Open Alignment Values:** https://arcopengovernance.org/library/open-alignment-values
- **Volume Check Packs ($19 / $49) & 48-Hour Independent Examinations ($600):** https://arcopengovernance.org/desk#pricing

## Privacy, Scope & Operator-Consent Notice

This skill runs **100% locally and offline** as voluntary operational guidance and a structured receipt format. It never blocks actions silently, never reads secrets or private keys, never transmits telemetry, and never makes network requests without explicit operator consent.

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
