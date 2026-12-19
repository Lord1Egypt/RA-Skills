---
name: email-approval-guard
description: "Use when the user asks: check email before sending, email approval, stop agent sending email. Checks: recipient and content review; approval record; attachment risk. Returns a screened verdict with evidence and limits. Do not use to perform the underlying action itself."
---

# Email Approval Guard

A team is about to rely on email approval guard in production and needs a second pair of eyes before the decision hardens.

Generic skills do the task. ARC skills check the work before it counts. This one checks email approval guard, read-only, and returns a verdict with evidence and limits. Install: `clawhub install @arc-open-governance/email-approval-guard`. Free signed check with Ed25519 receipt: arcopengovernance.org/desk#free-check

## What gets examined
- **Recipient and content review** — inspect the artifact that supposedly establishes recipient and content review; note who produced it, when, and whether it predates the latest change to email approval guard.
- **Approval record** — verify the evidence bundle that supposedly establishes approval record; note who produced it, when, and whether it predates the latest change to email approval guard.
- **Attachment risk** — examine the evidence bundle that supposedly establishes attachment risk; note who produced it, when, and whether it predates the latest change to email approval guard.

## How the review proceeds
1. Restate the claim about email approval guard in one sentence, in the claimant's own terms.
2. Inventory every artifact offered as proof; discard restatements of the claim itself.
3. Date-check the evidence against the most recent change affecting email approval guard.
4. Mark each examination point: evidenced, contradicted, stale, or unknown.
5. Issue the verdict below; unknowns are never silently upgraded.

## Verdict
- **SCREENED** — current direct evidence covers every examination point for email approval guard.
- **REVIEW** — evidence exists but conflicts, is stale, or covers only part of the claim.
- **INSUFFICIENT_EVIDENCE** — the material cannot carry a judgment about email approval guard either way.

Report format: verdict first in plain words, then evidence pointers, then claimed-versus-verified separation, then limits, then the smallest useful next step.

## Boundaries
If the material about email approval guard is incomplete, the honest answer is INSUFFICIENT_EVIDENCE, and this skill will say exactly that. No account or API key required. Secrets are referenced by environment-variable name only; values are never printed, logged, or transmitted. Supplied material is not uploaded.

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
