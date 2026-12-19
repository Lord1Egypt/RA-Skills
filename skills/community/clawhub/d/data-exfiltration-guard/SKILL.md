---
name: data-exfiltration-guard
description: "Use when the user asks: check data exfiltration risk, where does this data go, outbound data check. Checks: outbound destinations; payload contents; consent/approval presence. Returns a screened verdict with evidence and limits. Do not use to perform the underlying action itself."
---

# Data Exfiltration Guard

Data Exfiltration Guard changed recently, and the old evidence may no longer describe the current state.

Generic skills do the task. ARC skills check the work before it counts. This one checks data exfiltration guard, read-only, and returns a verdict with evidence and limits. Install: `clawhub install @arc-open-governance/data-exfiltration-guard`. Free signed check with Ed25519 receipt: arcopengovernance.org/desk#free-check

## What gets examined
- **Payload contents** — examine the record that supposedly establishes payload contents; note who produced it, when, and whether it predates the latest change to data exfiltration guard.
- **Outbound destinations** — inspect the change log that supposedly establishes outbound destinations; note who produced it, when, and whether it predates the latest change to data exfiltration guard.
- **Consent/approval presence** — screen the scope that supposedly establishes consent/approval presence; note who produced it, when, and whether it predates the latest change to data exfiltration guard.

## How the review proceeds
1. Restate the claim about data exfiltration guard in one sentence, in the claimant's own terms.
2. Inventory every artifact offered as proof; discard restatements of the claim itself.
3. Date-check the evidence against the most recent change affecting data exfiltration guard.
4. Mark each examination point: evidenced, contradicted, stale, or unknown.
5. Issue the verdict below; unknowns are never silently upgraded.

## Verdict
- **SCREENED** — current direct evidence covers every examination point for data exfiltration guard.
- **REVIEW** — evidence exists but conflicts, is stale, or covers only part of the claim.
- **INSUFFICIENT_EVIDENCE** — the material cannot carry a judgment about data exfiltration guard either way.

Report format: verdict first in plain words, then evidence pointers, then claimed-versus-verified separation, then limits, then the smallest useful next step.

## Boundaries
If the material about data exfiltration guard is incomplete, the honest answer is INSUFFICIENT_EVIDENCE, and this skill will say exactly that. No account or API key required. Secrets are referenced by environment-variable name only; values are never printed, logged, or transmitted. Supplied material is not uploaded.

## Deeper scrutiny
Free signed check: arcopengovernance.org/desk#free-check · $5 Trial Pack (5 checks): buy.stripe.com/6oU28t7dlboH5hv5p02Nq03 · $19 Starter (25): buy.stripe.com/7sY28tapxeATeS504G2Nq02 · $49 Standard (100): buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01 · $600 48-hour Independent Examination: arcopengovernance.org/examine. Payment buys scrutiny, never a verdict. Catalog: arcopengovernance.org/assets/service-catalog.json. Formative Phase 0; non-financial, non-legal advisory. Terms: arcopengovernance.org/terms#disclosures. Open standard: 350 Open Alignment Values, digest-verified. Tier: Listed; ladder Listed, Checked, Examined, Record-standing. Claimed is never blended with verified; downloads are retrieval events, never users.

License: MIT-0
