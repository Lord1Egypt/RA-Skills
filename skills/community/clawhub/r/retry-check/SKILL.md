---
name: retry-check
description: "Use after a timeout or duplicate callback to determine whether a provider acted once, twice, or not at all. One job timed out. Two callbacks arrived. Did the provider act twice? Read-only screen, SCREENED ceiling."
---

# Retry Check

Two reports with the same effect ID count once. Change the second ID and the
result flags possible duplication. With missing evidence, it holds.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/retry-check`

## Bring
Effect reports: effect ID, status (complete / not_executed / pending), and
any provider evidence digest. No credentials, no private repository access.

## Determinations
CONFIRMED_COMPLETE, CONFIRMED_NOT_EXECUTED, DUPLICATE_RISK,
INSUFFICIENT_EVIDENCE, UNKNOWN_EFFECT. Unauthorized retry is prevented by
holding on anything short of CONFIRMED_NOT_EXECUTED.

## Why trust it
- Tier **Listed**, ceiling **SCREENED**: a first honest look, not a seal.
- Independent signed evidence; not certification, legal advice, or insurance.
- Read-only, offline, zero external Python dependencies, transmits nothing.
- Sandbox exercise 2026-12-17: Stripe sandbox reconciliation passed,
  REPORTED_COMPLETE, one distinct effect. No real money moved, no revenue
  counted. Operator-assisted; automated provider readback outstanding.
- Downloads are retrieval events, never users; claimed never blends with verified.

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
