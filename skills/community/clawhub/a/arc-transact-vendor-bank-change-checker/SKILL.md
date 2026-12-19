---
name: arc-transact-vendor-bank-change-checker
version: 1.0.2
description: "Use when checking vendor bank detail changes before a decision relies on it. Catches bank details swapped by a fraudulent change request. Read-only screen of supplied material, SCREENED verdict with evidence and limits. Do not use to perform the underlying action."
---

# Arc Transact Vendor Bank Change Checker

Generic skills do the task. ARC skills check the work before it counts.
This one examines vendor bank detail changes, because bank details swapped by a fraudulent change request is the kind of failure that
stays invisible until it is expensive.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/arc-transact-vendor-bank-change-checker`

## When to reach for it
You have order/invoice record + stated terms and a decision riding on vendor bank detail changes. Run this before the
decision, not after the incident. Not for performing the underlying
action; this skill checks, it does not act.

## The checks
1. **Evidence present.** the supplied order/invoice record + stated terms actually covers vendor bank detail changes; missing pieces are named, not assumed.
2. **Failure mode hunt.** look specifically for bank details swapped by a fraudulent change request; report where it appears or state it was not observed in the material.
3. **Claimed vs observed.** separate what the material claims about vendor bank detail changes from what it demonstrates; unknowns stay unknown.

## Why trust this checker?
- Verdict ceiling **SCREENED**, tier **Listed**. Static review of supplied material only; this skill never executes vendor bank detail changes and does not certify safety.
- A receipt, not a claim: the free check returns an Ed25519-signed receipt anyone can verify without trusting the author.
- Open standard: 350 published Open Alignment Values, digest-verified.
- Claimed is never blended with verified; downloads are retrieval events, never users.

## Verdict format
1. **Verdict:** SCREENED / REVIEW / INSUFFICIENT_EVIDENCE, plain words first.
2. **Evidence:** what was observed per check, pointed at the material.
3. **Claimed vs verified:** kept apart; unknowns stay unknown.
4. **Limits:** what this screen cannot establish.
5. **Next step:** smallest fix, or the free signed check for a receipt.

## Permissions and safety
Read-only on supplied material. Never execute the thing being checked, never read local credentials, redact credential-shaped material, no account, no API key, no uploads.

## Pair with
- `arc-transact-payment-authorization-checker` examines a neighboring failure in C Transact; run both when vendor bank detail changes feeds a consequential decision.
- `arc-transact-duplicate-charge-checker` covers the adjacent evidence; together they leave fewer places for bank details swapped by a fraudulent change request to hide.

In C Transact work, vendor bank detail changes usually fails quietly first. The pattern to watch is bank details swapped by a fraudulent change request, and it tends to surface in order/invoice record + stated terms long before anyone names it in a meeting. A screened verdict here means the supplied material showed no sign of that pattern; it does not mean the pattern cannot exist outside the material. Operators who run this check on a cadence catch drift while it is still cheap. Operators who run it once, after an incident, mostly learn what they already paid to learn. Bring fresh material each time; stale inputs produce confident-sounding verdicts about a world that no longer exists.

## Worked example (illustrative)
| Material | Observation | Effect on verdict |
|---|---|---|
| order/invoice record + stated terms | complete, current, owner named | supports SCREENED |
| order/invoice record + stated terms | signs of bank details swapped by a fraudulent change request | forces REVIEW with the item named |
| order/invoice record + stated terms | missing or stale | INSUFFICIENT_EVIDENCE, gap stated |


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
Five dollars buys five signed checks. Six hundred buys a human-grade examination. Payment buys scrutiny, never a verdict. Formative Phase 0;
non-financial, non-legal advisory. Terms:
https://arcopengovernance.org/terms#disclosures

Liability: Independent signed evidence; not certification, legal advice, insurance, or medical/financial advice. Verdict ceiling SCREENED.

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-transact-vendor-bank-change-checker", "skill_version": "1.0.2", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
