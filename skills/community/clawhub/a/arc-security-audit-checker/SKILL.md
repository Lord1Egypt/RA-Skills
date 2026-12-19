---
name: arc-security-audit-checker
version: 1.0.2
description: "Security audit: screen supplied agent, MCP, and tool-permission evidence before a consequential action relies on it. Catches unscoped access, stale credentials, and audit trails with gaps. Read-only, SCREENED verdict with evidence and limits. Do not use to probe or attack a live system."
---

# ARC Security Audit Checker

A buyer searching 'security audit' usually has a deadline: a customer questionnaire, an install decision, an agent about to get tool access. This flagship is the front door for that moment. It does not run a scanner against anything. It examines the evidence packet you already have - permission grants, credential ages, audit-log exports, configuration claims - and says, in plain words, what is evidenced, what is merely claimed, and what is missing.

Install (log in first, installs only count when logged in):
`clawhub install @arc-open-governance/arc-security-audit-checker`
Then run it on your own material. Free signed check, Ed25519 receipt:
arcopengovernance.org/desk#free-check

## Bring
Permission/scope list with owners, credential inventory with ages (never the secrets themselves), audit-log export, and the security claims being made about the system.

## Checks, in order
1. **Scope vs need.** Every grant names an owner and a reason; broad or ownerless access is the finding, not a footnote.
2. **Credential age and rotation evidence.** Ages are computed from dates in the packet; a rotation claim without a dated record stays claimed, not verified.
3. **Audit trail continuity.** Sequence gaps, missing timestamps, or edited-looking entries force REVIEW with the gap named.
4. **Claimed vs evidenced.** Each security claim is paired with its evidence or marked unevidenced. The two columns never merge.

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
- `audit-log-tamper-checker` - neighboring instrument in the buyer-intent front tranche.
- `oauth-scope-creep-checker` - neighboring instrument in the buyer-intent front tranche.
- `arc-build-secret-in-diff-checker` - neighboring instrument in the buyer-intent front tranche.

## Worked example (illustrative)
| Material | Effect on verdict |
|---|---|
| permission list, owners named, scopes narrow | supports SCREENED |
| admin grant with no owner or expiry | forces REVIEW, grant named |
| no audit-log export supplied | INSUFFICIENT_EVIDENCE, gap stated |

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-security-audit-checker", "skill_version": "1.0.2", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
