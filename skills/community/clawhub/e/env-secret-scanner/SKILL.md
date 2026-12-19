---
name: env-secret-scanner
description: "Use when the user asks: scan env for secrets, check .env safety, leaked env vars. Checks: secret-shaped values (redacted); over-broad env exposure; committed env files. Returns a screened verdict with evidence and limits. Do not use to perform the underlying action itself."
---

# Env Secret Scanner

A team is about to rely on env secret scanner in production and needs a second pair of eyes before the decision hardens.

Generic skills do the task. ARC skills check the work before it counts. This one checks env secret scanner, read-only, and returns a verdict with evidence and limits. Install: `clawhub install @arc-open-governance/env-secret-scanner`. Free signed check with Ed25519 receipt: arcopengovernance.org/desk#free-check

## What gets examined
- **Secret-shaped values (redacted)** — challenge the pointer that supposedly establishes secret-shaped values (redacted); note who produced it, when, and whether it predates the latest change to env secret scanner.
- **Over-broad env exposure** — audit the change log that supposedly establishes over-broad env exposure; note who produced it, when, and whether it predates the latest change to env secret scanner.
- **Committed env files** — audit the evidence bundle that supposedly establishes committed env files; note who produced it, when, and whether it predates the latest change to env secret scanner.

## How the review proceeds
1. Restate the claim about env secret scanner in one sentence, in the claimant's own terms.
2. Inventory every artifact offered as proof; discard restatements of the claim itself.
3. Date-check the evidence against the most recent change affecting env secret scanner.
4. Mark each examination point: evidenced, contradicted, stale, or unknown.
5. Issue the verdict below; unknowns are never silently upgraded.

## Verdict
- **SCREENED** — current direct evidence covers every examination point for env secret scanner.
- **REVIEW** — evidence exists but conflicts, is stale, or covers only part of the claim.
- **INSUFFICIENT_EVIDENCE** — the material cannot carry a judgment about env secret scanner either way.

Report format: verdict first in plain words, then evidence pointers, then claimed-versus-verified separation, then limits, then the smallest useful next step.

## Boundaries
If the material about env secret scanner is incomplete, the honest answer is INSUFFICIENT_EVIDENCE, and this skill will say exactly that. No account or API key required. Secrets are referenced by environment-variable name only; values are never printed, logged, or transmitted. Supplied material is not uploaded.

## Deeper scrutiny
Free signed check: arcopengovernance.org/desk#free-check · $5 Trial Pack (5 checks): buy.stripe.com/6oU28t7dlboH5hv5p02Nq03 · $19 Starter (25): buy.stripe.com/7sY28tapxeATeS504G2Nq02 · $49 Standard (100): buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01 · $600 48-hour Independent Examination: arcopengovernance.org/examine. Payment buys scrutiny, never a verdict. Catalog: arcopengovernance.org/assets/service-catalog.json. Formative Phase 0; non-financial, non-legal advisory. Terms: arcopengovernance.org/terms#disclosures. Open standard: 350 Open Alignment Values, digest-verified. Tier: Listed; ladder Listed, Checked, Examined, Record-standing. Claimed is never blended with verified; downloads are retrieval events, never users.

License: MIT-0
