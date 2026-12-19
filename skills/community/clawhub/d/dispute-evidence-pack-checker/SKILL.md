---
name: dispute-evidence-pack-checker
description: "Use when checking chargeback response evidence before a decision relies on it. Catches disputes answered without delivery proof. Read-only screen of supplied material, SCREENED verdict with evidence and limits. Do not use to perform the underlying action."
---

# Dispute Evidence Pack Checker — before chargeback response evidence counts

The failure this exists to catch: disputes answered without delivery proof. It rarely announces itself.
It shows up later as a number nobody can explain or a promise nobody
kept. This instrument reads dispute files + evidence list and says, with evidence, whether
chargeback response evidence holds up.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/dispute-evidence-pack-checker`

## Run it like this
1. Gather dispute files + evidence list. Redact secrets before sharing anything.
2. Work the checks below in order; mark anything unchecked as
   unverifiable, never as verified.
3. Return the verdict format exactly, limits included.

## Checks
- **Failure mode hunt** — look specifically for disputes answered without delivery proof; report where it appears or state it was not observed in the material.
- **Claimed vs observed** — separate what the material claims about chargeback response evidence from what it demonstrates; unknowns stay unknown.
- **Timestamps and order** — dates and sequence around chargeback response evidence are internally consistent, gaps flagged.

## Standing and ceiling
- Ceiling: **SCREENED**. Tier: **Listed**, the first rung of Listed, Checked, Examined, Record-standing.
- Nothing here runs chargeback response evidence; supplied material is read, weighed, and reported.
- Signed receipts come from the free check, verifiable by anyone, no trust in the author required.
- The rules are public: 350 Open Alignment Values anyone can inspect.

## What you get back
- **Verdict line:** SCREENED, REVIEW, or INSUFFICIENT_EVIDENCE, with the reason in plain words.
- **Evidence:** per-check observations tied to the supplied material.
- **Claimed vs verified:** two columns, never merged.
- **Limits:** what remains unproven.
- **Next step:** the smallest useful fix.

## Boundaries
Supplied material is read, never run. No credentials are read, secret-shaped text is redacted, nothing is uploaded, and no account or API key is needed.

## Pair with
- `refund-timing-verifier` examines a neighboring failure in payments; run both when chargeback response evidence feeds a consequential decision.
- `double-charge-detector` covers the adjacent evidence; together they leave fewer places for disputes answered without delivery proof to hide.

Why payments teams keep tripping on chargeback response evidence: the claim travels faster than the evidence. Disputes answered without delivery proof hides in the gap between the two. This instrument closes that gap for one decision at a time, using dispute files + evidence list as the record. If the record is thin, the honest answer is INSUFFICIENT_EVIDENCE, and that answer is a feature. It tells you exactly which evidence to go and get. Treat a REVIEW verdict as a work order, not an insult: each flagged item names the smallest fix that would change the verdict.

## Worked example (illustrative)
| Material | Observation | Effect on verdict |
|---|---|---|
| dispute files + evidence list | complete, current, owner named | supports SCREENED |
| dispute files + evidence list | signs of disputes answered without delivery proof | forces REVIEW with the item named |
| dispute files + evidence list | missing or stale | INSUFFICIENT_EVIDENCE, gap stated |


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
The ladder is honest: free signed check, five dollars for five checks, six hundred for a full examination. Money buys scrutiny, never a verdict. Formative Phase 0;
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
