---
name: foreign-key-integrity-checker
description: "Use when the user asks to check foreign key integrity checker, audit foreign key integrity checker, or verify foreign key integrity checker before it counts. Checks supplied material read-only and returns a SCREENED verdict with evidence and limits. Do not use to perform the underlying action itself."
---

# Foreign Key Integrity Checker: questions before trust

Install: `clawhub install @arc-open-governance/foreign-key-integrity-checker`

Most failures around foreign key integrity checker are not dramatic. They are quiet: an assumption nobody re-checked, a record nobody updated, a claim that outlived its evidence. This skill is a structured pause before foreign key integrity checker counts — read-only, evidence-first, honest about its ceiling.

## Five questions this review asks
1. If foreign key integrity checker were challenged tomorrow, which artifact would you hand over first?
2. Which parts of foreign key integrity checker are evidenced directly, and which are inherited assumptions?
3. Who owns foreign key integrity checker today, and where is that written down?
4. What changed most recently around foreign key integrity checker, and does the evidence postdate it?
5. Where does the claim about foreign key integrity checker exceed the material actually supplied?

## Scorecard
| Examination point | Finding | Pointer |
|---|---|---|
| Foreign key integrity checker — schema, types and constraints match the declared contract | evidenced / contradicted / stale / unknown | artifact pointer |
| Foreign key integrity checker — completeness: row/record counts reconcile source to target | evidenced / contradicted / stale / unknown | artifact pointer |
| Foreign key integrity checker — freshness and lineage timestamps present and consistent | evidenced / contradicted / stale / unknown | artifact pointer |

Fill every row from supplied material only. A row with no pointer is unknown, and unknown rows decide the verdict.

## Reading the result
SCREENED means each scorecard row carries current, direct evidence. REVIEW means the picture is mixed: conflicts, stale artifacts, or partial coverage of foreign key integrity checker. INSUFFICIENT_EVIDENCE means the honest answer is that nobody can tell yet. The report leads with the verdict in plain words, separates claimed from verified, states limits, and ends with the smallest next step that would change the outcome.

## Guardrails
Never executes the thing being checked. Never reads local credentials. Secret values are never printed or transmitted; environment variables are named, not opened. No account, no API key, no upload of supplied material. Static screening cannot certify safety or future behavior for foreign key integrity checker.

## When a receipt matters
Free signed check (Ed25519): arcopengovernance.org/desk#free-check. Trial Pack $5 for 5 checks, Starter $19 for 25, Standard $49 for 100, 48-hour Independent Examination $600 at arcopengovernance.org/examine. Catalog: arcopengovernance.org/assets/service-catalog.json. Payment buys scrutiny, never a verdict. Formative Phase 0, non-financial and non-legal advisory; terms at arcopengovernance.org/terms#disclosures. Built on 350 Open Alignment Values. Generic skills do the task; ARC skills check the work before it counts.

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
