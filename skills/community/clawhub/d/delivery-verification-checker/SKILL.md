---
name: delivery-verification-checker
description: "Use when an agent must prove work reached its intended destination. Separates authorized, dispatched, delivered, accepted, and settled, and refuses to call delivery verified without destination-bound evidence. Read-only screen, SCREENED ceiling."
---

# Delivery Verification Checker

## The door this guards
"Sent" is not "arrived," and "arrived" is not "accepted." Agents lose money
and trust in the gap between those words. This checker examines a delivery
receipt chain and says, stage by stage, what is verified and what is only
claimed.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/delivery-verification-checker`

## Bring
A receipt chain: payload digest, intended destination, and one event per
stage (authorized, dispatched, delivered, accepted, settled), each with a
timestamp and an evidence digest. Delivery evidence must name the destination
it bound to.

## Three questions
1. **Same work?** Every stage carries the same payload digest, or the chain
   is about different work wearing one label.
2. **Right destination?** Delivered counts as verified only when its
   evidence is bound to the intended destination. A bare "delivered" claim
   stays claimed.
3. **In order?** Stages and timestamps run in sequence; gaps and reversals
   are named, not smoothed over.

## Answer format
**Verdict** first (SCREENED / REVIEW / INSUFFICIENT_EVIDENCE), then verified
stages, claimed-only stages, problems found, and the receipt digest anyone
can recompute.

## Why trust it
- Tier **Listed**, ceiling **SCREENED**: a first honest look, not a seal.
- Independent signed evidence; not certification, legal advice, or insurance.
- Read-only and offline: touches only what you hand it, transmits nothing.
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
