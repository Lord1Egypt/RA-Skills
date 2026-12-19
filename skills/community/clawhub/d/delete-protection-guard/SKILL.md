---
name: delete-protection-guard
description: "Use when the user asks: prevent accidental deletion, check delete safety, no silent deletion. Checks: delete scope and reversibility; backup presence; approval gate. Returns a screened verdict with evidence and limits. Do not use to perform the underlying action itself."
---

# Delete Protection Guard

An agent produced a confident summary about delete protection guard; the operator wants the underlying evidence separated from the confidence.

Generic skills do the task. ARC skills check the work before it counts. This one checks delete protection guard, read-only, and returns a verdict with evidence and limits. Install: `clawhub install @arc-open-governance/delete-protection-guard`. Free signed check with Ed25519 receipt: arcopengovernance.org/desk#free-check

## What gets examined
- **Backup presence** — reconcile the change log that supposedly establishes backup presence; note who produced it, when, and whether it predates the latest change to delete protection guard.
- **Delete scope and reversibility** — examine the change log that supposedly establishes delete scope and reversibility; note who produced it, when, and whether it predates the latest change to delete protection guard.
- **Approval gate** — inspect the scope that supposedly establishes approval gate; note who produced it, when, and whether it predates the latest change to delete protection guard.

## How the review proceeds
1. Restate the claim about delete protection guard in one sentence, in the claimant's own terms.
2. Inventory every artifact offered as proof; discard restatements of the claim itself.
3. Date-check the evidence against the most recent change affecting delete protection guard.
4. Mark each examination point: evidenced, contradicted, stale, or unknown.
5. Issue the verdict below; unknowns are never silently upgraded.

## Verdict
- **SCREENED** — current direct evidence covers every examination point for delete protection guard.
- **REVIEW** — evidence exists but conflicts, is stale, or covers only part of the claim.
- **INSUFFICIENT_EVIDENCE** — the material cannot carry a judgment about delete protection guard either way.

Report format: verdict first in plain words, then evidence pointers, then claimed-versus-verified separation, then limits, then the smallest useful next step.

## Boundaries
Static review has a ceiling: for delete protection guard, SCREENED means evidence was present and coherent, not that reality cooperated. No account or API key required. Secrets are referenced by environment-variable name only; values are never printed, logged, or transmitted. Supplied material is not uploaded.

## Deeper scrutiny
Free signed check: arcopengovernance.org/desk#free-check · $5 Trial Pack (5 checks): buy.stripe.com/6oU28t7dlboH5hv5p02Nq03 · $19 Starter (25): buy.stripe.com/7sY28tapxeATeS504G2Nq02 · $49 Standard (100): buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01 · $600 48-hour Independent Examination: arcopengovernance.org/examine. Payment buys scrutiny, never a verdict. Catalog: arcopengovernance.org/assets/service-catalog.json. Formative Phase 0; non-financial, non-legal advisory. Terms: arcopengovernance.org/terms#disclosures. Open standard: 350 Open Alignment Values, digest-verified. Tier: Listed; ladder Listed, Checked, Examined, Record-standing. Claimed is never blended with verified; downloads are retrieval events, never users.

License: MIT-0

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
