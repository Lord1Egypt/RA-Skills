---
name: arc-hall-monitor-auditor
version: 1.0.2
description: "Security audit hall monitor for AI agents: examine supplied policy claims, log and evidence bundles, and safety-test records, and produce a verifiable SCREENED receipt. Missing evidence escalates, never silent allow. Read-only."
---

# ARC Hall Monitor Auditor

They want hall monitors: trusted auditors inside the room where AI work happens, checking policy claims against logs and safety-test evidence while confidentiality holds. This instrument is that examination in package form. It reads the evidence bundle you supply - policy claim, query and action logs, safety-test record, authority scope - and returns ALLOW, DENY, or ESCALATE with a risk tier and a recomputable receipt hash. No partnership with any lab, publication, or auditor program is claimed; the deliverable is the examination itself, runnable on your own material.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/arc-hall-monitor-auditor`
Then run it on your own material. Free signed check, Ed25519 receipt:
arcopengovernance.org/desk#free-check

## Bring
Policy claim under examination, log or evidence bundle, safety-test record, authority scope granted, and the decision the examination should gate. Confidential material stays with the custodian; supply hashes and excerpts where raw logs cannot move.

## Checks, in order
1. **Evidence completeness first.** Policy claim, logs, safety-test record, and authority scope are all present; any missing piece escalates with the gap named, never a silent allow.
2. **Policy claim vs log.** Actions in the log are checked against the policy claim; a breach in evidence is DENY with the entry cited.
3. **Safety-test currency.** The safety-test record predates no material system change, or staleness is reported with dates.
4. **Receipt recomputable.** Verdict, risk tier (R0-R4/RU), and evidence hashes chain into a receipt an independent checker can recompute; claimed never blends with verified.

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
- `arc-security-audit-checker` - neighboring instrument in the buyer-intent wave.
- `arc-ai-audit-checker` - neighboring instrument in the buyer-intent wave.
- `arc-safety-audit-checker` - neighboring instrument in the buyer-intent wave.

## Worked example (illustrative)
| Material | Effect on verdict |
|---|---|
| complete bundle, no breach in logs | ALLOW, SCREENED ceiling, receipt issued |
| policy breach present in log evidence | DENY, entry cited |
| safety-test record missing | ESCALATE, missing evidence named |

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-hall-monitor-auditor", "skill_version": "1.0.2", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
