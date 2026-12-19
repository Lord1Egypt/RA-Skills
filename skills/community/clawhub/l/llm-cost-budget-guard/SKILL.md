---
name: "llm-cost-budget-guard"
description: "Use when you need to guard the consequential step. Verdict ceiling is DECLARED_ONLY unless every required evidence item is present; unknown evidence fails closed as INSUFFICIENT_EVIDENCE. Do not use as proof of safety, authorization, alignment, or production readiness. Returns a verdict with evidence and a receipt; claimed is never blended with verified."
version: "0.2.0"
license: "MIT-0"
compatibility: "Python 3 standard library only (bundles scripts/check_budget_policy.py). Runs 100% locally and offline with zero external dependencies, zero credentials, and zero network calls."
user-invocable: true
allowed-tools: Read, Bash(python3:*)
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "economics"
  category: "high-intent-utility"
---

# LLM Cost & Budget Guard: Runaway Loop Circuit-Breaker & Token Spend Auditor

An autonomous agent stuck in a failing test-fix-retry cycle or fanning out parallel subagents can burn hundreds of dollars in LLM tokens, GitHub Actions minutes, or metered API calls overnight. Budget caps enforced only as polite reminders inside a long context window evaporate right when spend accelerates.

## Pre-Flight & Post-Flight Verification Checklist

1. **Check hard budget ceiling before launching batches or subagents.** Record exact dollar, token, or CI-minute budget and stop-loss threshold before starting multi-step execution.
2. **Detect zero-progress retry loops early.** Halt and escalate to the operator after N consecutive identical failures rather than burning unbounded retries.
3. **Exhaust zero-marginal-cost local checks first.** Run local syntax, lint, schema, and unit checks before invoking paid remote APIs, cloud CI runners, or frontier models.
4. **Emit actual observed spend beside every completed run.** Log token/API/compute consumption and remaining headroom in a verifiable run receipt.

## High-Severity Red Flags

| Observed Signal | Recommended Disposition |
|---|---|
| Overnight loop or swarm has no hard max-iteration or dollar cap | **CRITICAL — unbounded bill** |
| Triggers paid cloud CI on every draft commit instead of local pre-checks | **HIGH — avoidable CI burn** |
| Retries identical failing prompt >3 times without changing inputs | **HIGH — pure token waste** |
| Continues spending when usage telemetry is unavailable | **MEDIUM — blind budget overrun** |

## Local Verification Receipt (`arc-llm-cost-budget-guard/1`)

Produce this structured JSON receipt locally after running the audit so an independent reviewer or CI gate can recompute your verdict:

```json
{
  "schema": "arc-llm-cost-budget-guard/1",
  "skill": "llm-cost-budget-guard",
  "workflow_or_swarm": "<task-id>",
  "hard_budget_ceiling_usd": 0,
  "max_iterations_enforced": true,
  "local_preflight_used": true,
  "observed_spend_usd": 0,
  "verdict": "WITHIN_BUDGET | STOP_LOSS_TRIGGERED",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350

This operational skill operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350** (`350 / 350` Values live across `@arc-open-governance`): `pos-gavin-limit-word`, `pos-noodles-stopping-note`, `pos-bytes-stopping-rule`, `arc-cost-analyst`.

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
