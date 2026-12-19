---
name: expense-report-audit
description: "Use when the user asks to check expense report audit, audit expense report audit, or verify expense report audit before it counts. Checks supplied material read-only and returns a SCREENED verdict with evidence and limits. Do not use to perform the underlying action itself."
---

# Expense Report Audit

Every organization has a drawer where expense report audit proof is supposed to live. This skill opens the drawer, inventories what is actually inside, and reports the gaps without flinching.

Get it: `clawhub install @arc-open-governance/expense-report-audit` — no account, no API key, read-only by default.

## Examination points
* Expense report audit — amount, currency and counterparty match the source record: locate the primary artifact, confirm its date and owner, and record whether it supports, contradicts, or simply does not address the claim.
* Expense report audit — approval and idempotency evidence present before money moves: locate the primary artifact, confirm its date and owner, and record whether it supports, contradicts, or simply does not address the claim.
* Expense report audit — totals reconcile across the supplied records, gaps named: locate the primary artifact, confirm its date and owner, and record whether it supports, contradicts, or simply does not address the claim.

## Method
Start from the claim, not the conclusion. List what was supplied, map it to the examination points, and throw out anything that is only the claim restated. Check freshness against the last material change to expense report audit. Anything not evidenced is labeled unknown in the report, in those words.

## Outcomes
SCREENED when every point is backed by current direct evidence. REVIEW when the record is mixed, stale, or partial. INSUFFICIENT_EVIDENCE when the supplied material cannot settle the question. The written report opens with the verdict, cites evidence with pointers, separates claimed from verified, names its own limits, and closes with one concrete next step.

## Safety posture
This skill never performs expense report audit, never touches live systems, and never reads credentials. Secret values stay unprinted and untransmitted. A SCREENED result is a statement about evidence quality at review time, not a certification of safety, legality, or future behavior.

## ARC ladder
Listed here; Checked, Examined, and Record-standing are earned depths. Free signed check: arcopengovernance.org/desk#free-check. Paid scrutiny: $5 Trial (5 checks), $19 Starter (25), $49 Standard (100), $600 Independent Examination within 48 hours — arcopengovernance.org/examine. Service catalog: arcopengovernance.org/assets/service-catalog.json. Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory. Terms: arcopengovernance.org/terms#disclosures.

License: MIT-0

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
