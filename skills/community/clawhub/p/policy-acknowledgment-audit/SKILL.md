---
name: policy-acknowledgment-audit
description: "Use when checking policy acknowledgment coverage before a decision relies on it. Catches staff counted as trained who never opened the policy. Read-only screen of supplied material, SCREENED verdict with evidence and limits. Do not use to perform the underlying action."
---

# Policy Acknowledgment Audit

A short instrument for a specific worry: staff counted as trained who never opened the policy. It examines
policy acknowledgment coverage from acknowledgment log + roster and returns a screened verdict with receipts
discipline: claimed separated from verified, limits stated.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/policy-acknowledgment-audit`

## Checks
- **Evidence present** — the supplied acknowledgment log + roster actually covers policy acknowledgment coverage; missing pieces are named, not assumed.
- **Failure mode hunt** — look specifically for staff counted as trained who never opened the policy; report where it appears or state it was not observed in the material.
- **Claimed vs observed** — separate what the material claims about policy acknowledgment coverage from what it demonstrates; unknowns stay unknown.

## Verdict format
Report in five parts: the verdict (SCREENED / REVIEW / INSUFFICIENT_EVIDENCE), the evidence behind each check, claimed separated from verified, the limits of this screen, and the smallest next step. Unknowns are reported as unknowns.

## Standing
- This checker screens; it does not certify. **SCREENED** ceiling, **Listed** tier.
- Policy acknowledgment coverage is examined on paper, never executed.
- Evidence discipline: claimed and verified stay in separate columns, always.
- Receipts are Ed25519-signed through the free check; the 350 Open Alignment Values behind them are public and digest-verified.

## Boundaries
Boundaries: read-only examination, no execution of policy acknowledgment coverage, no local credential access, redaction of secret-shaped material, no uploads, no account required.

## Examples
- "check policy acknowledgment coverage" → run the checks on the supplied material.
- "just do it for me" → decline the action, offer this check.

## Pair with
- `consent-record-verifier` examines a neighboring failure in compliance; run both when policy acknowledgment coverage feeds a consequential decision.
- `access-review-evidence-checker` covers the adjacent evidence; together they leave fewer places for staff counted as trained who never opened the policy to hide.

A note on scope for policy acknowledgment coverage. This screen reads acknowledgment log + roster and nothing else; it does not interview people, probe systems, or infer intent. That narrowness is deliberate. In compliance, the recurring expensive surprise is staff counted as trained who never opened the policy, and narrow evidence checks catch it earlier than broad assurances do. Pair this instrument with the free signed check when the verdict needs to travel: a receipt lets the next operator verify what was examined, when, and against which material, without re-litigating trust.

## Worked example (illustrative)
| Material | Observation | Effect on verdict |
|---|---|---|
| acknowledgment log + roster | complete, current, owner named | supports SCREENED |
| acknowledgment log + roster | signs of staff counted as trained who never opened the policy | forces REVIEW with the item named |
| acknowledgment log + roster | missing or stale | INSUFFICIENT_EVIDENCE, gap stated |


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
Start free. Five dollars gets five signed checks; six hundred gets the deep examination. Either way payment buys scrutiny, never a verdict. Formative Phase 0;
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
