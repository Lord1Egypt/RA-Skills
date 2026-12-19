---
name: arc-payment-verification-checker
version: 1.0.2
description: "Payment verification: check authorization, capture, and settlement records agree before money movement is treated as settled. Catches duplicate charges, amount drift, and authorization without settlement. Read-only, SCREENED verdict. Do not use to move money."
---

# ARC Payment Verification Checker

Payment verification is where 'the agent said it paid' meets the ledger. Three records should tell one story: what the buyer authorized, what was captured, and what settled. When they disagree - a second capture, a rounded amount, a settlement that never landed - somebody downstream eats the difference. This flagship reconciles the three records you supply and names every disagreement instead of absorbing it.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/arc-payment-verification-checker`
Then run it on your own material. Free signed check, Ed25519 receipt:
arcopengovernance.org/desk#free-check

## Bring
Authorization record, capture/charge records with ids and amounts, settlement or payout record, and the refund/void trail if any exists.

## Checks, in order
1. **Authorization matches capture.** Amount, currency, and buyer identity agree; any drift is reported to the cent, never rounded away.
2. **No duplicate capture.** Repeated charge ids or same-amount captures inside the retry window are flagged as candidate duplicates.
3. **Settlement actually landed.** Captured is not settled; a missing or short settlement stays an open item with its age.
4. **Refunds reconcile.** Refund and void records net against captures; an orphan refund is a finding.

## Verdict
**Verdict** first, plain words. Then **evidence** per check, **claimed vs
verified** kept apart, **limits** stated without flinching, and one **next
step**. If evidence is thin, the verdict says INSUFFICIENT_EVIDENCE rather
than guessing. Ceiling **SCREENED**, tier **Listed**: a first honest look,
not a seal.

## Safety
Read-only screen of supplied material. Nothing is executed, probed, or
contacted; no credentials are read and no material is transmitted anywhere.
Downloads on this listing are retrieval events, never users; claims are
never blended with verified findings.

## Pair with
- `arc-transact-payment-authorization-checker` - neighboring instrument in the buyer-intent front tranche.
- `double-charge-detector` - neighboring instrument in the buyer-intent front tranche.
- `arc-transact-settlement-receipt-checker` - neighboring instrument in the buyer-intent front tranche.

## Worked example (illustrative)
| Material | Effect on verdict |
|---|---|
| authorized = captured = settled, one charge id | supports SCREENED |
| two captures, one authorization | forces REVIEW, duplicate named |
| settlement record not supplied | INSUFFICIENT_EVIDENCE, gap stated |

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-payment-verification-checker", "skill_version": "1.0.2", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
