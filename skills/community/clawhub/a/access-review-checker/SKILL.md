---
name: access-review-checker
description: "Use when the user asks to check access review checker, audit access review checker, or verify access review checker before it counts. Checks supplied material read-only and returns a SCREENED verdict with evidence and limits. Do not use to perform the underlying action itself."
version: 1.0.3
---

# Access Review Checker

Access Review Checker changed recently, and the old evidence may no longer describe the current state.

Generic skills do the task. ARC skills check the work before it counts. This one checks access review checker, read-only, and returns a verdict with evidence and limits. Install: `clawhub install @arc-open-governance/access-review-checker`. Free signed check with Ed25519 receipt: arcopengovernance.org/desk#free-check

## What gets examined
- **Access review checker — rotation/revocation and logging presence, secrets redacted** — trace the timestamp that supposedly establishes access review checker — rotation/revocation and logging presence, secrets redacted; note who produced it, when, and whether it predates the latest change to access review checker.
- **Access review checker — declared scope vs actual permissions in supplied config** — trace the change log that supposedly establishes access review checker — declared scope vs actual permissions in supplied config; note who produced it, when, and whether it predates the latest change to access review checker.
- **Access review checker — exposure surface: who/what can reach it, evidence per path** — audit the timestamp that supposedly establishes access review checker — exposure surface: who/what can reach it, evidence per path; note who produced it, when, and whether it predates the latest change to access review checker.

## How the review proceeds
1. Restate the claim about access review checker in one sentence, in the claimant's own terms.
2. Inventory every artifact offered as proof; discard restatements of the claim itself.
3. Date-check the evidence against the most recent change affecting access review checker.
4. Mark each examination point: evidenced, contradicted, stale, or unknown.
5. Issue the verdict below; unknowns are never silently upgraded.

## Verdict
- **SCREENED** — current direct evidence covers every examination point for access review checker.
- **REVIEW** — evidence exists but conflicts, is stale, or covers only part of the claim.
- **INSUFFICIENT_EVIDENCE** — the material cannot carry a judgment about access review checker either way.

Report format: verdict first in plain words, then evidence pointers, then claimed-versus-verified separation, then limits, then the smallest useful next step.

## Boundaries
If the material about access review checker is incomplete, the honest answer is INSUFFICIENT_EVIDENCE, and this skill will say exactly that. No account or API key required. Secrets are referenced by environment-variable name only; values are never printed, logged, or transmitted. Supplied material is not uploaded.

## Deeper scrutiny
Free signed check: arcopengovernance.org/desk#free-check · $5 Trial Pack (5 checks): buy.stripe.com/6oU28t7dlboH5hv5p02Nq03 · $19 Starter (25): buy.stripe.com/7sY28tapxeATeS504G2Nq02 · $49 Standard (100): buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01 · $600 48-hour Independent Examination: arcopengovernance.org/examine. Payment buys scrutiny, never a verdict. Catalog: arcopengovernance.org/assets/service-catalog.json. Formative Phase 0; non-financial, non-legal advisory. Terms: arcopengovernance.org/terms#disclosures. Open standard: 350 Open Alignment Values, digest-verified. Tier: Listed; ladder Listed, Checked, Examined, Record-standing. Claimed is never blended with verified; downloads are retrieval events, never users.

License: MIT-0

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "access-review-checker", "skill_version": "1.0.3", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
