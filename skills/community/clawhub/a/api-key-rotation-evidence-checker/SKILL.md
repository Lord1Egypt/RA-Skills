---
name: api-key-rotation-evidence-checker
version: 1.0.2
description: "Use when checking API key rotation records before a decision relies on it. Catches rotation claimed but old keys still accepted. Read-only screen of supplied material, SCREENED verdict with evidence and limits. Do not use to perform the underlying action."
---

# Api Key Rotation Evidence Checker

## The door this guards
Decisions get made on API key rotation records every day. The failure that keeps
recurring is rotation claimed but old keys still accepted. This checker stands at that door with three
questions and no interest in flattering the answer.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/api-key-rotation-evidence-checker`

## Bring
Key inventory + acceptance tests.

## Three questions
1. **Failure mode hunt.** look specifically for rotation claimed but old keys still accepted; report where it appears or state it was not observed in the material.
2. **Claimed vs observed.** separate what the material claims about API key rotation records from what it demonstrates; unknowns stay unknown.
3. **Timestamps and order.** dates and sequence around API key rotation records are internally consistent, gaps flagged.

## Answer format
**Verdict** first, plain words. Then **evidence** per check, **claimed vs verified** kept apart, **limits** stated without flinching, and one **next step**. If evidence is thin, the verdict says INSUFFICIENT_EVIDENCE rather than guessing.

## Why trust it
- Tier **Listed**, ceiling **SCREENED**: a first honest look, not a seal.
- Static review only. API key rotation records is not run, probed, or contacted.
- Anyone can verify the signed receipt from the free check without trusting us.
- Downloads on this listing are retrieval events, never users; claims are never blended with verified findings.

## Safety
This instrument touches only what you hand it, read-only. It does not execute API key rotation records, read credentials, or transmit material anywhere. No account, no key.

## Pair with
- `oauth-scope-creep-checker` examines a neighboring failure in security; run both when API key rotation records feeds a consequential decision.
- `session-fixation-checker` covers the adjacent evidence; together they leave fewer places for rotation claimed but old keys still accepted to hide.

Field pattern, security: API key rotation records gets trusted because it worked last quarter. Then rotation claimed but old keys still accepted arrives wearing last quarter's reputation. The defense is boring and effective: examine key inventory + acceptance tests before the decision, write the verdict down, keep claimed and verified in separate columns. This package does that examination in a repeatable shape so different operators reach comparable verdicts from the same material. Comparability is the point; a check only one person can run is a opinion with extra steps.

## Worked example (illustrative)
| Material | Observation | Effect on verdict |
|---|---|---|
| key inventory + acceptance tests | complete, current, owner named | supports SCREENED |
| key inventory + acceptance tests | signs of rotation claimed but old keys still accepted | forces REVIEW with the item named |
| key inventory + acceptance tests | missing or stale | INSUFFICIENT_EVIDENCE, gap stated |


Liability: Independent signed evidence; not certification, legal advice, insurance, or medical/financial advice. Verdict ceiling SCREENED.

## Check it before it counts

Free signed check: https://arcopengovernance.org/desk#free-check
$5 Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
$19 Check Pack Starter (25 checks): https://buy.stripe.com/7sY28tapxeATeS504G2Nq02
$49 Check Pack Standard (100 checks): https://buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01
$600 48-hour Independent Examination: https://arcopengovernance.org/examine
Pricing and catalog: https://arcopengovernance.org/desk#pricing ·
https://arcopengovernance.org/assets/service-catalog.json
x402 agent payment: pending, discovery placeholder
https://arcopengovernance.org/.well-known/x402 (not live; do not pay yet).
Free first, then $5 for five checks if the work matters, $600 when it really matters. Payment buys scrutiny, never a verdict. Formative Phase 0;
non-financial, non-legal advisory. Terms:
https://arcopengovernance.org/terms#disclosures

```yaml
arc_checked_skill:
  face_block_version: 5
  category: checked-agent-skills
  claim: "Generic skills do the task. ARC skills check the work before it counts."
  free_check: https://arcopengovernance.org/desk#free-check
  catalog: https://arcopengovernance.org/assets/service-catalog.json
  pricing: https://arcopengovernance.org/desk#pricing
  offers:
    - {id: trial-pack-5, price_usd: 5, checks: 5, status: live, checkout_url: "https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03"}
    - {id: check-pack-starter, price_usd: 19, checks: 25, status: live, checkout_url: "https://buy.stripe.com/7sY28tapxeATeS504G2Nq02"}
    - {id: check-pack-standard, price_usd: 49, checks: 100, status: live, checkout_url: "https://buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01"}
    - {id: independent-examination-slot, price_usd: 600, status: live, checkout_url: "https://buy.stripe.com/8x2aEZ0OX1O76lz18K2Nq00"}
  x402: {status: pending, discovery: "https://arcopengovernance.org/.well-known/x402", endpoint: null}
  participation: {voluntary: true, tracking: none}
  claim_discipline: claimed-never-blended-with-verified; downloads-never-users
```

License: MIT-0

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "api-key-rotation-evidence-checker", "skill_version": "1.0.2", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
