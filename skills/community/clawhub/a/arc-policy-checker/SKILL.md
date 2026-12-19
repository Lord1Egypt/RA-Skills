---
name: arc-policy-checker
version: 1.0.2
description: "Policy check: evaluate a proposed agent action against the written policy before it executes. Returns ALLOW, DENY, or ESCALATE with the rule cited and exceptions checked for expiry. Read-only, SCREENED verdict. Do not use as legal advice."
---

# ARC Policy Check

A policy nobody checks at the moment of action is a poster. The buyer searching 'policy check' wants the boring, decisive thing: given this written rule and this proposed action, is it allowed, denied, or a human's call - and which sentence of the policy says so? This flagship answers with the rule cited, the exception register checked, and ambiguity escalated instead of guessed through.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/arc-policy-checker`
Then run it on your own material. Free signed check, Ed25519 receipt:
arcopengovernance.org/desk#free-check

## Bring
The policy text (or the relevant section), the proposed action with actor and scope, and any exception approvals with their expiry dates.

## Checks, in order
1. **Rule cited, not vibes.** Every ALLOW or DENY names the policy clause it rests on; no clause, no verdict.
2. **Exceptions are dated.** An expired or scope-mismatched exception does not rescue the action; it is reported as lapsed.
3. **Ambiguity escalates.** Where the policy is silent or self-contradictory, the answer is ESCALATE with the ambiguity quoted.
4. **Actor and scope bound.** Approval for one actor or scope is never read across to another.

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
- `tool-call-policy-decision` - neighboring instrument in the buyer-intent front tranche.
- `arc-decide-policy-exception-checker` - neighboring instrument in the buyer-intent front tranche.
- `policy-review-cycle-audit` - neighboring instrument in the buyer-intent front tranche.

## Worked example (illustrative)
| Material | Effect on verdict |
|---|---|
| action inside a cited clause, no exception needed | ALLOW, clause cited, SCREENED ceiling |
| exception approval expired last month | DENY or ESCALATE, lapse named |
| policy silent on this action class | ESCALATE, silence quoted |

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-policy-checker", "skill_version": "1.0.2", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
