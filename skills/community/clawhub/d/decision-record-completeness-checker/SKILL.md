---
name: decision-record-completeness-checker
description: "Use when the user asks to check decision record completeness checker, audit decision record completeness checker, or verify decision record completeness checker before it counts. Checks supplied material read-only and returns a SCREENED verdict with evidence and limits. Do not use to perform the underlying action itself."
---

# Decision Record Completeness Checker: questions before trust

Install: `clawhub install @arc-open-governance/decision-record-completeness-checker`

Most failures around decision record completeness checker are not dramatic. They are quiet: an assumption nobody re-checked, a record nobody updated, a claim that outlived its evidence. This skill is a structured pause before decision record completeness checker counts — read-only, evidence-first, honest about its ceiling.

## Five questions this review asks
1. What changed most recently around decision record completeness checker, and does the evidence postdate it?
2. If decision record completeness checker were challenged tomorrow, which artifact would you hand over first?
3. Who owns decision record completeness checker today, and where is that written down?
4. Where does the claim about decision record completeness checker exceed the material actually supplied?
5. Which parts of decision record completeness checker are evidenced directly, and which are inherited assumptions?

## Scorecard
| Examination point | Finding | Pointer |
|---|---|---|
| Decision record completeness checker — authority chain: who approved what, evidence per step | evidenced / contradicted / stale / unknown | artifact pointer |
| Decision record completeness checker — decision record complete: options, rationale, dissent | evidenced / contradicted / stale / unknown | artifact pointer |
| Decision record completeness checker — scope limits and expiry/review dates present | evidenced / contradicted / stale / unknown | artifact pointer |

Fill every row from supplied material only. A row with no pointer is unknown, and unknown rows decide the verdict.

## Reading the result
SCREENED means each scorecard row carries current, direct evidence. REVIEW means the picture is mixed: conflicts, stale artifacts, or partial coverage of decision record completeness checker. INSUFFICIENT_EVIDENCE means the honest answer is that nobody can tell yet. The report leads with the verdict in plain words, separates claimed from verified, states limits, and ends with the smallest next step that would change the outcome.

## Guardrails
Never executes the thing being checked. Never reads local credentials. Secret values are never printed or transmitted; environment variables are named, not opened. No account, no API key, no upload of supplied material. Static screening cannot certify safety or future behavior for decision record completeness checker.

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
