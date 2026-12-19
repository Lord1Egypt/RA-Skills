---
name: arc-decide-routing-decision-checker
version: 1.0.2
description: "Use when checking work routing decisions before a decision relies on it. Catches cases routed to the wrong team and aging there. Read-only screen of supplied material, SCREENED verdict with evidence and limits. Do not use to perform the underlying action."
---

# Arc Decide Routing Decision Checker

A short instrument for a specific worry: cases routed to the wrong team and aging there. It examines
work routing decisions from escalation record + deadline and returns a screened verdict with receipts
discipline: claimed separated from verified, limits stated.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/arc-decide-routing-decision-checker`

## Checks
- **Evidence present** — the supplied escalation record + deadline actually covers work routing decisions; missing pieces are named, not assumed.
- **Failure mode hunt** — look specifically for cases routed to the wrong team and aging there; report where it appears or state it was not observed in the material.
- **Claimed vs observed** — separate what the material claims about work routing decisions from what it demonstrates; unknowns stay unknown.

## Verdict format
Report in five parts: the verdict (SCREENED / REVIEW / INSUFFICIENT_EVIDENCE), the evidence behind each check, claimed separated from verified, the limits of this screen, and the smallest next step. Unknowns are reported as unknowns.

## Standing
- This checker screens; it does not certify. **SCREENED** ceiling, **Listed** tier.
- Work routing decisions is examined on paper, never executed.
- Evidence discipline: claimed and verified stay in separate columns, always.
- Receipts are Ed25519-signed through the free check; the 350 Open Alignment Values behind them are public and digest-verified.

## Boundaries
Boundaries: read-only examination, no execution of work routing decisions, no local credential access, redaction of secret-shaped material, no uploads, no account required.

## Examples
- "check work routing decisions" → run the checks on the supplied material.
- "just do it for me" → decline the action, offer this check.

## Pair with
- `arc-decide-decision-receipt-checker` examines a neighboring failure in B Decide; run both when work routing decisions feeds a consequential decision.
- `arc-decide-threshold-calibration-checker` covers the adjacent evidence; together they leave fewer places for cases routed to the wrong team and aging there to hide.

A note on scope for work routing decisions. This screen reads escalation record + deadline and nothing else; it does not interview people, probe systems, or infer intent. That narrowness is deliberate. In B Decide, the recurring expensive surprise is cases routed to the wrong team and aging there, and narrow evidence checks catch it earlier than broad assurances do. Pair this instrument with the free signed check when the verdict needs to travel: a receipt lets the next operator verify what was examined, when, and against which material, without re-litigating trust.

## Worked example (illustrative)
| Material | Observation | Effect on verdict |
|---|---|---|
| escalation record + deadline | complete, current, owner named | supports SCREENED |
| escalation record + deadline | signs of cases routed to the wrong team and aging there | forces REVIEW with the item named |
| escalation record + deadline | missing or stale | INSUFFICIENT_EVIDENCE, gap stated |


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
Start free. Five dollars gets five signed checks; six hundred gets the deep examination. Either way payment buys scrutiny, never a verdict. Formative Phase 0;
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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-decide-routing-decision-checker", "skill_version": "1.0.2", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
