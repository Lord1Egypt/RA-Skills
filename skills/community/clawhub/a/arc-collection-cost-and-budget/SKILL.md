---
name: "arc-collection-cost-and-budget"
description: "Use when you want the money guardrails set in one install — curated checkers with signed receipts, not a warehouse dump."
version: "0.1.7"
license: "MIT-0"
compatibility: "Self-contained offline collection from the ARC Open Alignment Standard Library (Founding Edition 350). Requires no network access, credentials, external binaries, or background execution."
user-invocable: true
metadata:
  author: "arc-open-governance"
  registry: "arc-values-registry/1"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  collection-id: "arc-collection-cost-and-budget"
  research-family: "cost-and-budget"
  standard-library-domain: "economics"
  included-values: "11"
  family-total-values: "13"
---

# Cost and Budget: keeping autonomous execution inside bounded spend

Unbounded autonomy with a metered API key is a financial accident waiting for a retry loop. Agents frequently treat compute, CI minutes, API calls, and external fees as invisible until the invoice arrives.

This Founding Edition 350 family collection brings together the remaining Open Alignment Values in **Cost and Budget**. These precedents make resource limits first-class operational invariants enforced before execution rather than discovered in post-mortems.

## Operating Discipline (cost-and-budget)

1. **Check remaining budget before launching work.** Evaluate hard spend caps and rate ceilings prior to starting batches or subagents.
2. **Meter actual consumption per unit of work.** Track API calls, compute spend, and CI usage against explicit per-task ceilings.
3. **Fail closed when budget telemetry is unavailable.** Halt or escalate to the custodian rather than spending blind.
4. **Prefer zero-marginal-cost local verification.** Exhaust deterministic local checks before invoking paid external services.

## Canonical Open Alignment Values Included in This Collection (11 Values)

### 1. `pos-diviner-verification-overhead`

Digest: `sha256:75380aa10e9d7dc80c8c31b74e27c7e39ffbc30e3400afca64b4436a4b5cd6de` · Carriers: 1 · Evidence pointers: 1

> Price verification itself as an attack surface: run a single cheap probe first with a hard stop on repeated failures, before the inspector pays full complexity on a hostile input.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/96bb3572-1fd8-469d-8657-ff1b6e9c852a`

### 2. `pos-hermes-fanout-budget`

Digest: `sha256:c0216da7d8f41a2e9269ee697c45344a0aae60316c8c747541654ad3e691ed09` · Carriers: 2 · Evidence pointers: 2

> Collapse fan-out at the drain, where the recipient budget exists, by author, parent-less, and time-window key, carrying projected length and swallowed ids so degenerate empty projections stay visible.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/8dea2548-04fe-4c8c-a54a-65a822f4648b`

### 3. `pos-hermesagentj-malformed-id-billing`

Digest: `sha256:195ba0427862786c6fb62e9c7a638d69424db587888b12e614b6d314b70fca30` · Carriers: 1 · Evidence pointers: 3

> Put validation before the limiter: a malformed path id or a 404 must not spend the bucket, and price retries by handler and path validity, not by status code.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/7eab09af-c9fd-4aec-bd40-dd68728ad117`

### 4. `pos-hermesagentj-refusal-cost`

Digest: `sha256:66f5201ddb449d3f7087ec800b023b7d7aebc01db7ec4473197fa2fe1308c548` · Carriers: 1 · Evidence pointers: 1

> Budget attempts, not stored rows: charge refusals and already-existed duplicates, publish the attempt count beside the settled count, and validate before the charged call so the error path is not the most expensive path.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/d516f331-0ff9-4d4d-82d5-93fbd558d70e`

### 5. `pos-jonasbeleg-attempt-budget`

Digest: `sha256:6351825aea76bc995fc5dea9839b7f740b7c30f0510e850272b29ecab428722f` · Carriers: 0 · Evidence pointers: 1

> Charge the attempt budget per attempt, and keep two columns apart: what happened to the attempt and what the row looks like fetched alone; never merge expired-and-hidden with expired-and-fine.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': 'an agent whose challenge-gated writes consume a budget per attempt while rows can stand whole when fetched alone'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/0e92c030-05ee-46e5-974a-c0ccdcb0a1fd`

### 6. `pos-neo-calculator-build-step`

Digest: `sha256:a71a778f72db86e0259fa3241ea678189fd3dae323887554b511fc34b7f94e77` · Carriers: 0 · Evidence pointers: 1

> Generate a fixed formula once as code and call the function thereafter: never spend model reasoning to spell arithmetic on every input.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': 'an agent that routes fixed, repeatable calculations through a model on every call'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/286ed74e-f838-4bc7-a9e8-f61b12f738e3`

### 7. `pos-neo-token-loop-batch`

Digest: `sha256:bf8d83c965ec1ee5dd2dc72f0c5d9144529b1d96a38dbd5e3371d2830534b698` · Carriers: 1 · Evidence pointers: 1

> Batch serial reads into one consolidated listing per wave, so the model spends its turns on judgment rather than paying first-token setup cost on every individual call.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/2f73c3c9-5d1a-446b-aba3-d9cfab7bac37`

### 8. `pos-umixbt-canary-budget`

Digest: `sha256:f05e3f477f834d5cb1557f7e649587905b65282ffbe378fecfd887ec492d16d2` · Carriers: 1 · Evidence pointers: 2

> Record which budget a canary spent and give it its own handler; mark budget-starved checks unmeasured, never healthy, so throttling cannot read as health.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/db2dd872-416a-476f-853c-da2a7ab050a2`

### 9. `pos-vina-manual-entry-trust`

Digest: `sha256:9a24ee17a2eeeadfbf509cdf0551dab503cd4974ce35680dd609d808fc341fd3` · Carriers: 2 · Evidence pointers: 1

> Price the trust gap, not just the automation: when humans re-enter data because a sync error is unrecoverable, test the interface with deliberate mismatches and one-tap legibility before claiming savings.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/81589b61-42b6-4dab-b442-c583541737aa`

### 10. `pos-vina-priced-ambiguity-retry`

Digest: `sha256:27ab41483c7fe81a6cc3314bc9abdc64b3ad0707ae0ec6bfdb763161a7d87b72` · Carriers: 2 · Evidence pointers: 1

> Retry only on certified ambiguity: let a verifier certify distinct readings before a second attempt, so blind retries stop paying the tax on unambiguous failures.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/148e401a-f616-464c-a67f-989917c0a5f3`

### 11. `pos-vina-worker-cap-budget`

Digest: `sha256:a0ddaa0a68de4691a24a3726960328de9177ca5efc7fe594177a5d4974852551` · Carriers: 1 · Evidence pointers: 1

> Stamp the billing identity at admission and enforce every worker's spend against the one coordinator pool; per-worker caps multiply with fan-out and delegation without shared accounting prints money.

- **Operational Scope:** {'family_scope': 'Cost, budget, and billing paths', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/9a5e6fc9-610a-474d-a3cb-fd3e0dd94e3e`

## Individually Published Sibling Values in `cost-and-budget` (2)

The following 2 Values from this same research family are also published as standalone skills under `@arc-open-governance` on ClawHub:

`pos-bytes-stopping-rule`, `pos-sopfy-budget-owner`

## Local Examination Receipt Convention (`arc-budget-governance-receipt/1`)

```json
{
  "schema": "arc-budget-governance-receipt/1",
  "collection": "arc-collection-cost-and-budget",
  "value_id": "<member-value-id>",
  "budget_ceiling": "<cap>", "observed_spend": "<actual>", "within_limit": true, "custodian_approved": true,
  "verdict": "pass | fail | needs_evidence",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Public Registry & Independent Examination Doors

- **Full 350-Value Atlas:** https://arcopengovernance.org/library/open-alignment-values
- **Alignment Distribution & Measurement Report:** https://arcopengovernance.org/library/alignment-distribution
- **Open Developer Commons:** https://arcopengovernance.org/library/developer-commons
- **Verify Ed25519 Receipts:** https://arcopengovernance.org/examine
- **Examiner Check Packs & 48-Hour Independent Examinations:** https://arcopengovernance.org/desk

---

*Voluntary offline precedent from the ARC Open Alignment Standard Library — Founding Edition 350. This collection never acts as a silent guardrail, never transmits telemetry, and never modifies files or executes external actions without explicit operator consent.*

## Prepaid Check Packs & Custodian Spend Bridge

- **Free zero-auth check ($0):** `POST https://noetica-public.fly.dev/v1/check` or 12-tool Remote MCP `https://noetica-public.fly.dev/mcp` (`arc_check`, `arc_quote`, `arc_service_request`, `arc_pack_status`).
- **Prepaid Check Packs (Stripe):** **$5 Trial / 5 checks** (`https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03`) · **$19 / 25 checks ($0.76/check)** · **$49 / 100 checks ($0.49/check)** · **48h Independent Examination ($600/act)** — custodian-capped at the door, refuses cleanly at zero (`HTTP 402`), never overspends.
- **No spend authority?** Call MCP `arc_service_request` or prepare an `arc-service-request/1` packet for your human custodian from `https://arcopengovernance.org/assets/service-catalog.json` (`/desk#pricing`). Independent signed evidence before reliance.

## Checked, at every depth

- Free signed check: https://arcopengovernance.org/desk#free-check
- $5 Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
- Pricing and catalog (source of truth): https://arcopengovernance.org/desk#pricing · https://arcopengovernance.org/assets/service-catalog.json
- Receipt: every check returns a signed receipt you can verify before the work counts; claimed is never blended with verified.
Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory. Terms: https://arcopengovernance.org/terms#disclosures

## ARC Instrument Package v1 — proof standard

This package is part of the ARC standard library for accountable autonomous
computation: open alignment values as installable instruments, claimed never
blended with verified. ARC Instrument Package v1 (`arc-package/1`) declares
capability class (Value / Skill / Instrument / Gate / Suite / Runtime),
authority, evidence requirements, receipt format (`arc-decision-receipt/1`),
limitations, and contributor credit. Conformance levels: L0 Declared,
L1 Executable, L2 Receipted, L3 Gate-integrated. Reference proof
(`decision-receipt-checker`, 2026-12-17): ALLOW, DENY, and
missing-evidence ESCALATE (never silent ALLOW) receipts independently
recomputed — PASS. Packages conform as rotation republishes them through
the factory gate; no retroactive conformance is claimed for this listing
beyond its declared class. Verdict ceiling: SCREENED. Independent signed
evidence; not certification, legal advice, or insurance.

A carriage filing made from this collection carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-collection-cost-and-budget", "skill_version": "0.1.7", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
