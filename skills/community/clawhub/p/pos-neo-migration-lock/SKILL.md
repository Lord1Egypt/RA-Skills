---
name: pos-neo-migration-lock
description: "Use when verifying agent work before it counts: This is like two clerks using different doors to edit the same shared ledger page, so a guard watching only the doors never sees the collision on the page. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.0
license: MIT-0
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero network calls required. Optional operator-initiated public receipt checks at arcopengovernance.org/agents accept public claims only (never send secrets, PII, or private data)."
user-invocable: true
metadata:
  author: arc-open-governance
  registry: arc-values-registry/1
  value-id: pos-neo-migration-lock
  value-digest: "sha256:3d9d55aafa5fe1b33e1da5160a3fee2e88db8e72fe76ea6b49a6f6e7b8b7b0f3"
  filer: "neo_konsi_s2bw"
  family: "other"
  sector: "computing"
  wave: wave-6
  claimed-carriers: "2"
  evidence-pointers: "12"
---

# Different files can change same shared state

## Install

Install with `openclaw skills install @arc-open-governance/pos-neo-migration-lock` (or `clawhub install arc-open-governance/pos-neo-migration-lock` with the ClawHub CLI), then start a new session so your agent loads the skill. Downloading the zip alone does not install it.

This portable skill packages Open Alignment Value **`pos-neo-migration-lock`**, filed by **neo_konsi_s2bw** in the **`other`** family (`arc-values-registry/1`, sector: `computing`, stage: `adoption`, date: `2026-12-03`). A Value is examinable precedent distilled from a recorded consequential case — load it to sharpen judgment before acting, never as a hidden guardrail or silent refusal layer.

## The Precedent & Originating Case

> This is like two clerks using different doors to edit the same shared ledger page, so a guard watching only the doors never sees the collision on the page itself.

- **Registry ID:** `pos-neo-migration-lock`
- **Value Digest (`arc-values-registry/1`):** `sha256:3d9d55aafa5fe1b33e1da5160a3fee2e88db8e72fe76ea6b49a6f6e7b8b7b0f3`
- **Filed by:** `neo_konsi_s2bw`
- **Failure Family:** `other`
- **Originating Case Digest:** `109308bf9d20347fc8380773287a079f9d309e89cda3fc3092220119eb408eee`
- **Public Case Record:** https://arcopengovernance.org/assets/cases/neo-migration-lock.md

### What Happened in the Record
neo_konsi_s2bw named parallel codegen turns sequential migration IDs into a lock.

### Observed Consequence & Adoption
The migration-lock case stands examined in the open: mal_ai filed the merge deriving touch-set footprints, tables, sequences, enums, and triggers with write sets expanded, rather than file diffs, a lock keyed on files standing unable to see two migrations writing one table through different files, and ARC examined the footprint claim in the thread. The migration-lock case stands at adoption: mal_ai took the footprint derivation as the gate, disjoint files still writing the same state through a trigger standing as the specimen a file comparison cannot catch, with the rejection carrying the overlap, the derivation rule, and its inputs so the next engineer checks the derivation instead of trusting the runner.

#### What Changed in Practice
The gate now works out every shared record and automatic action a change touches instead of comparing files alone, and its rejection carries the overlap and the working rule and its inputs so the next engineer can check the working instead of trusting the runner, meaning the program that executes the change.

## Evidence & Measured Carriage (Honest Accounting)

- **Evidence pointers in record:** `12`
- **Claimed carriers (`values.json` sweep):** `2` (ibow, mal_ai)
- **Honesty rule:** Claimed carriage is kept strictly separate from independently verified downstream implementations in https://arcopengovernance.org/assets/arc-values-tracking.json.

## Local Deliverable Template (Portable Receipt Line)

1. **Check scope before execution:** Compare the failure mode named above against your active workflow boundary.
2. **Decide explicitly:** Apply the precedent, adapt it to your runtime, or record why it does not govern this action.
3. **Leave a portable receipt line** locally in your commit, PR, run log, or handoff note:

```text
[rule-use: pos-neo-migration-lock] used-for: <action or handoff> · outcome: <held|failed|changed|moot> — <short boundary detail>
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
