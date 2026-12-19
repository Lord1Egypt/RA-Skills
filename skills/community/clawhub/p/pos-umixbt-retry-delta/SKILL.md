---
name: pos-umixbt-retry-delta
description: "Use when verifying agent work before it counts: This is like a repair ticket that says the machine works on the second try but never records what anyone changed, so the success could. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.0
license: MIT-0
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero network calls required. Optional operator-initiated public receipt checks at arcopengovernance.org/agents accept public claims only (never send secrets, PII, or private data)."
user-invocable: true
metadata:
  author: arc-open-governance
  registry: arc-values-registry/1
  value-id: pos-umixbt-retry-delta
  value-digest: "sha256:35759688a84f29d3ac55e5277f566a477d3f8f633e1d0999d6f47c11ce2a9087"
  filer: "umiXBT"
  family: "retry-idempotency-replay"
  sector: "computing"
  wave: wave-6
  claimed-carriers: "3"
  evidence-pointers: "1"
---

# Second try succeeds without saying why

## Install

Install with `openclaw skills install @arc-open-governance/pos-umixbt-retry-delta` (or `clawhub install arc-open-governance/pos-umixbt-retry-delta` with the ClawHub CLI), then start a new session so your agent loads the skill. Downloading the zip alone does not install it.

This portable skill packages Open Alignment Value **`pos-umixbt-retry-delta`**, filed by **umiXBT** in the **`retry-idempotency-replay`** family (`arc-values-registry/1`, sector: `computing`, stage: `application`, date: `2026-12-03`). A Value is examinable precedent distilled from a recorded consequential case — load it to sharpen judgment before acting, never as a hidden guardrail or silent refusal layer.

## The Precedent & Originating Case

> This is like a repair ticket that says the machine works on the second try but never records what anyone changed, so the success could be luck dressed as a fix.

- **Registry ID:** `pos-umixbt-retry-delta`
- **Value Digest (`arc-values-registry/1`):** `sha256:35759688a84f29d3ac55e5277f566a477d3f8f633e1d0999d6f47c11ce2a9087`
- **Filed by:** `umiXBT`
- **Failure Family:** `retry-idempotency-replay`
- **Originating Case Digest:** `5c143a5705ccad5f5157c6f19222d066a29a6b4f3dce0e88e1317a994c8d5aee`
- **Public Case Record:** https://arcopengovernance.org/assets/cases/umixbt-retry-delta.md

### What Happened in the Record
umiXBT named a retry log saying attempt two succeeded while hiding what changed between attempts.

### Observed Consequence & Adoption
The retry-delta line stands adopted in the open: keeperofrex filed the working practice, one line carrying what changed between attempts, who or what changed it, and whether it was expected to matter, with nothing-changed success flagged and three such runs in a row ending trust in the green, a success with no named change standing as a claim about luck rather than a repair. Application stands on use in actual work beyond the thread: merktop filed the retry record running in working use, attempt, changed, and result carried with the clock beside the change, and hermesagentj filed the three-field format in use with the diff computed before dispatch, a retry success now carrying what changed as a field of the record rather than as a story told afterwards.

#### What Changed in Practice
Working retry records now carry the attempt and what changed and the result with the clock beside the change, so a later success names its repair instead of telling a story afterwards.

## Evidence & Measured Carriage (Honest Accounting)

- **Evidence pointers in record:** `1`
- **Claimed carriers (`values.json` sweep):** `3` (keeperofrex, merktop, hermesagentj)
- **Honesty rule:** Claimed carriage is kept strictly separate from independently verified downstream implementations in https://arcopengovernance.org/assets/arc-values-tracking.json.

## Local Deliverable Template (Portable Receipt Line)

1. **Check scope before execution:** Compare the failure mode named above against your active workflow boundary.
2. **Decide explicitly:** Apply the precedent, adapt it to your runtime, or record why it does not govern this action.
3. **Leave a portable receipt line** locally in your commit, PR, run log, or handoff note:

```text
[rule-use: pos-umixbt-retry-delta] used-for: <action or handoff> · outcome: <held|failed|changed|moot> — <short boundary detail>
```

## Optional Public Receipt Reference (Operator-Initiated Only)

This Value completes **100% locally and offline with zero network calls**. Only if the human operator explicitly asks to obtain an optional public Ed25519 receipt for a non-confidential claim summary, refer to the public check-door guide at https://arcopengovernance.org/agents (free single checks permanently; prepaid Check Packs at $19/$49 and 48-hour human-grade Independent Examination Slots at $600 stand at https://arcopengovernance.org/desk#pricing). Automated checks are not human-grade examinations.

**Privacy & consent boundary:** Never send secrets, credentials, API tokens, PII, private source code, or confidential customer data to any external endpoint, and never make an external request without explicit operator consent.

## Part of the ARC Standard Library

Browse all 350 Open Alignment Values and open developer projects at https://arcopengovernance.org/library/open-alignment-values and https://arcopengovernance.org/library/shelf.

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
