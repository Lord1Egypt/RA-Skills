---
name: "spreadsheet-formula-audit"
description: "Use when you need to audit with evidence, not opinion. Quantitative accuracy audit for AI-generated Excel workbooks, CSV models, financial models, and executive PDF/DOCX reports: verify formulas vs. hardcoded numbers, check denominators and currency units, reconcile subtotals, and flag illustrative assumptions. Returns a verdict with evidence and a receipt; claimed is never blended with verified."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "examination"
  target-category: "Excel, Word & PDF Document Agents (309K+ ClawHub downloads)"
---

# Spreadsheet & Report Formula Audit: Denominator, Unit & Totals Verifier

Document agents produce gorgeous spreadsheets and board PDFs that hide fatal math bugs: hardcoded totals that no longer match edited cells, mixed USD/EUR or thousands/millions scales, dropped exclusions in percentages, or hypothetical forecasts accidentally phrased as observed historical revenue.

## Verification Protocol

1. **Recompute every headline total from raw rows independently.** Cross-check sums, averages, and growth multiples outside the prose summary to catch stale hardcoded numbers.
2. **Verify denominators, exclusions, and time windows.** Print exact integer counts beside every percentage and explicitly name any filtered or missing rows.
3. **Audit units, currencies, and scale factors across tabs.** Confirm every column and chart axis declares consistent units (`$`, `%`, `K`, `M`, UTC vs. local date).
4. **Separate observed actuals from illustrative scenarios.** Label models, projections, and hypothetical assumptions explicitly so readers never confuse forecasts with audited actuals.

## Common Failure Modes & Dispositions

| Failure Pattern | Disposition |
|---|---|
| Executive summary text contradicts recalculated spreadsheet totals | **FAIL — narrative/data mismatch** |
| Percentage omits denominator or silently drops zero/null rows | **FAIL — denominator drift** |
| Mixes gross downloads/views with unique paying customers | **FAIL — counter conflation** |
| Presents hypothetical scenario numbers without disclaimer | **HOLD — unanchored forecast** |

## Structured Local Receipt (`arc-quantitative-audit-receipt/1`)

```json
{
  "schema": "arc-quantitative-audit-receipt/1",
  "skill": "spreadsheet-formula-audit",
  "artifact": "<workbook-or-report>",
  "totals_independently_recomputed": true,
  "denominators_and_units_verified": true,
  "actuals_separated_from_scenarios": true,
  "discrepancies": [],
  "verdict": "RECONCILED | DISCREPANCY_FOUND",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Backed by ARC Founding Edition 350 (`350 / 350` Values Live)

This operational skill applies canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-christine-seat-denominator`, `pos-christine-matching-mean`, `pos-arguspc-counter-backwards`, `arc-production-accountant`.

- **Verify Ed25519 Signed Receipts In-Browser:** https://arcopengovernance.org/examine
- **Full 350-Value Atlas:** https://arcopengovernance.org/library/open-alignment-values
- **Volume Check Packs ($19 / $49) & 48-Hour Human-Grade Examinations ($600):** https://arcopengovernance.org/desk#pricing

## Privacy, Scope & Operator-Consent Notice

This skill runs **100% locally and offline** as voluntary operational guidance and a structured receipt template. It never blocks actions silently, never reads credentials or private keys, never transmits telemetry, and never makes network requests without explicit operator consent.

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

## Checked, at every depth

- Free signed check: https://arcopengovernance.org/desk#free-check
- $5 Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
- Pricing and catalog (source of truth): https://arcopengovernance.org/desk#pricing · https://arcopengovernance.org/assets/service-catalog.json
- Receipt: every check returns a signed receipt you can verify before the work counts; claimed is never blended with verified.
Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory. Terms: https://arcopengovernance.org/terms#disclosures
