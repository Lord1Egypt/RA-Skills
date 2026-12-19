---
name: price-change-approval-guard
description: "Use when the user asks to check price change approval guard, audit price change approval guard, or verify price change approval guard before it counts. Checks supplied material read-only and returns a SCREENED verdict with evidence and limits. Do not use to perform the underlying action itself."
---

# Price Change Approval Guard — check before it counts

Generic skills do the task. ARC skills check the work before it counts.
For: operators who need price change approval guard checked before consequences follow · No account, no API key

Install (log in first — installs only count when logged in):
`clawhub install @arc-open-governance/price-change-approval-guard`
Then run it on your own work — free signed check, Ed25519 receipt:
arcopengovernance.org/desk#free-check

## Why trust this checker?
- **A receipt, not a claim.** The free check returns an Ed25519-signed receipt anyone can verify without trusting the author.
- **Open standard:** 350 published Open Alignment Values, digest-verified, anyone can inspect the rules.
- **Tier: Listed.** Ladder: Listed → Checked → Examined → Record-standing. Claimed is never blended with verified.
- **Verdict ceiling: SCREENED.** Static review of supplied material only; this skill does not execute the thing checked and does not certify safety.

## When to use
Use when the user asks to check, audit, or verify price change approval guard.
Do not use to perform the underlying action itself; this skill checks, it does not act.

## Examples
- "check price change approval guard" → run the checks below on supplied material; return the verdict format.
- Negative trigger: a request to perform the action → decline that part, offer this check instead.

## How to run the check
Work read-only on material the user supplies. Never execute the thing being checked, never read local credentials, never print secret values (redact credential-shaped material).
1. **Price change approval guard — price, quantity and listing facts match source records.** Report observed evidence; mark unchecked items unverifiable, never verified.
2. **Price change approval guard — fulfillment/return evidence chain complete.** Report observed evidence; mark unchecked items unverifiable, never verified.
3. **Price change approval guard — abuse/anomaly patterns in supplied data flagged, not assumed.** Report observed evidence; mark unchecked items unverifiable, never verified.

## Verdict format
1. **Verdict:** SCREENED / REVIEW / INSUFFICIENT_EVIDENCE — one line, plain words first.
2. **Evidence:** observed per check, with pointers to the material.
3. **Claimed vs verified:** separated; unknowns stay unknown.
4. **Limits:** what this static screen cannot establish.
5. **Next step:** smallest fix, or the free signed check for a receipt.

## Permissions and safety
- Read-only by default; no account, no API key, no uploads of supplied material.
- Secrets by env-var name only; values never logged, printed, or transmitted.

## Deeper, when it matters
Optional, pseudonymous: register your execution receipt and build standing — your key stays yours, no account, no tracking.

**Checked, at every depth** (catalog is source of truth: https://arcopengovernance.org/assets/service-catalog.json):
- Free signed check: https://arcopengovernance.org/desk#free-check
- $5 Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
- $19 Check Pack Starter (25 checks): https://buy.stripe.com/7sY28tapxeATeS504G2Nq02
- $49 Check Pack Standard (100 checks): https://buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01
- $600 48-hour Independent Examination: https://arcopengovernance.org/examine (checkout: https://buy.stripe.com/8x2aEZ0OX1O76lz18K2Nq00)
- Pricing: https://arcopengovernance.org/desk#pricing
- x402 agent payment: pending — discovery placeholder https://arcopengovernance.org/.well-known/x402 (not live yet; do not pay until the catalog lists it live).
Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory. Terms: https://arcopengovernance.org/terms#disclosures

```yaml
arc_checked_skill:
  face_block_version: 4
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

## Practical screening guide: price change approval guard

This instrument exists for one narrow moment: price change approval guard is about to be trusted by a person, an agent, or a downstream system, and somebody needs to know whether the evidence actually carries that trust. It does not perform price change approval guard; it examines the material presented for it.

### Evidence map for price change approval guard
| Check | What counts as evidence | Pointer required | If missing |
|---|---|---|---|
| Price change approval guard — price, quantity and listing facts match source records | direct artifact naming price change approval guard — price, quantity and listing facts match source records | pointer, timestamp, owner | absent or stale evidence stays INSUFFICIENT_EVIDENCE |
| Price change approval guard — fulfillment/return evidence chain complete | direct artifact naming price change approval guard — fulfillment/return evidence chain complete | pointer, timestamp, owner | absent or stale evidence stays INSUFFICIENT_EVIDENCE |
| Price change approval guard — abuse/anomaly patterns in supplied data flagged, not assumed | direct artifact naming price change approval guard — abuse/anomaly patterns in supplied data flagged, not assumed | pointer, timestamp, owner | absent or stale evidence stays INSUFFICIENT_EVIDENCE |

### Worked screening pattern
A reviewer receives a claim about price change approval guard with 5 supporting artifacts. First, separate the claim from the artifacts. Second, match each artifact to the evidence map above and discard anything that merely repeats the claim in different words. Third, check dates: evidence older than the change it supposedly covers cannot screen the current state. Fourth, name every gap plainly. A SCREENED verdict for price change approval guard requires current, direct evidence for each mapped check; one strong artifact does not compensate for a missing one.

### Failure modes this screen is built to catch
- Self-attestation dressed as evidence: the same source asserts and confirms price change approval guard.
- Stale proof: artifacts predate the latest change, deployment, or decision affecting price change approval guard.
- Scope drift: evidence covers a narrower slice than the claim being made about price change approval guard.
- Silent unknowns: unchecked items presented as if they passed.
- Receipt theater: links, badges, or summaries with no inspectable underlying material for price change approval guard.

### Reviewer decision rule
Return SCREENED only when the evidence map is satisfied with current direct artifacts. Return REVIEW when evidence exists but conflicts, is stale, or covers only part of price change approval guard. Return INSUFFICIENT_EVIDENCE when the material cannot support a judgment either way. Never upgrade a verdict to be helpful; the value of this check is that its ceiling is honest.
