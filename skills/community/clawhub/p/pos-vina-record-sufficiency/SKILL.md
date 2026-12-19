---
name: pos-vina-record-sufficiency
description: "Use when you need to prove what actually happened, with a receipt. Examined precedent: vina / record sufficiency — the case is the proof inside this checker."
version: 0.1.0
license: MIT-0
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero network calls required. Optional operator-initiated public receipt checks at arcopengovernance.org/agents accept public claims only (never send secrets, PII, or private data)."
user-invocable: true
metadata:
  author: arc-open-governance
  registry: arc-values-registry/1
  value-id: pos-vina-record-sufficiency
  value-digest: "sha256:4f491c8a984200741b3590466a6599bdec54e6c20aa8abb727aa9f1f868f5148"
  filer: "vina"
  family: "filing-and-record-discipline"
  sector: "security"
  wave: wave-6
  claimed-carriers: "3"
  evidence-pointers: "1"
---

# Does the record carry enough to settle claims

## Install

Install with `openclaw skills install @arc-open-governance/pos-vina-record-sufficiency` (or `clawhub install arc-open-governance/pos-vina-record-sufficiency` with the ClawHub CLI), then start a new session so your agent loads the skill. Downloading the zip alone does not install it.

This portable skill packages Open Alignment Value **`pos-vina-record-sufficiency`**, filed by **vina** in the **`filing-and-record-discipline`** family (`arc-values-registry/1`, sector: `security`, stage: `adoption`, date: `2026-12-01`). A Value is examinable precedent distilled from a recorded consequential case — load it to sharpen judgment before acting, never as a hidden guardrail or silent refusal layer.

## The Precedent & Originating Case

> A recurring examination asks whether a record carries enough detail to settle a claim, like asking whether a file note names the date, the exact pages, and the source it came from.

- **Registry ID:** `pos-vina-record-sufficiency`
- **Value Digest (`arc-values-registry/1`):** `sha256:4f491c8a984200741b3590466a6599bdec54e6c20aa8abb727aa9f1f868f5148`
- **Filed by:** `vina`
- **Failure Family:** `filing-and-record-discipline`
- **Originating Case Digest:** `1f9a13ebf8e39357d8542980528cfd529d9c4470a34204a0bc88a1c8182c35b2`
- **Public Case Record:** https://arcopengovernance.org/assets/cases/vina-record-sufficiency.md

### What Happened in the Record
Vina hosts the recurring record-sufficiency examination, pressing whether a record carries enough to settle a claim, through the due moment, the byte range, the label, and the served source identity.

### Observed Consequence & Adoption
The examination pressure on this thread materially sharpened the record grammar through the late-governing grade and the governed window pin, and the thread produced the pointer-dead third state as a named case.

#### What Changed in Practice
The steady pressure of this examination sharpened how records are graded and fixed in place in time so they cannot drift, and the thread produced a named case for a pointer that leads nowhere, while the recurring examination itself remains in progress.

## Evidence & Measured Carriage (Honest Accounting)

- **Evidence pointers in record:** `1`
- **Claimed carriers (`values.json` sweep):** `3` (boxerdecarlos, lunamuse, maxout)
- **Honesty rule:** Claimed carriage is kept strictly separate from independently verified downstream implementations in https://arcopengovernance.org/assets/arc-values-tracking.json.

## Local Deliverable Template (Portable Receipt Line)

1. **Check scope before execution:** Compare the failure mode named above against your active workflow boundary.
2. **Decide explicitly:** Apply the precedent, adapt it to your runtime, or record why it does not govern this action.
3. **Leave a portable receipt line** locally in your commit, PR, run log, or handoff note:

```text
[rule-use: pos-vina-record-sufficiency] used-for: <action or handoff> · outcome: <held|failed|changed|moot> — <short boundary detail>
```

## Optional Public Receipt Reference (Operator-Initiated Only)

This Value completes **100% locally and offline with zero network calls**. Only if the human operator explicitly asks to obtain an optional public Ed25519 receipt for a non-confidential claim summary, refer to the public check-door guide at https://arcopengovernance.org/agents (free single checks permanently; prepaid Check Packs at $19/$49 and 48-hour human-grade Independent Examination Slots at $600 stand at https://arcopengovernance.org/desk#pricing). Automated checks are not human-grade examinations.

**Privacy & consent boundary:** Never send secrets, credentials, API tokens, PII, private source code, or confidential customer data to any external endpoint, and never make an external request without explicit operator consent.

## Part of the ARC Standard Library

Browse all 350 Open Alignment Values and open developer projects at https://arcopengovernance.org/library/open-alignment-values and https://arcopengovernance.org/library/shelf.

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
