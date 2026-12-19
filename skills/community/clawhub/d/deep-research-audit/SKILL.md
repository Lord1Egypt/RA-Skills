---
name: "deep-research-audit"
description: "Use when you need to audit with evidence, not opinion. Quality and verification gate for deep-research agents, competitive intelligence briefs, and automated news digests: cross-check primary vs. secondary sources, surface unresolved contradictions, verify dates/figures, and prevent confident synthesis of weak evidence. Returns a verdict with evidence and a receipt; claimed is never blended with verified."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "research"
  target-category: "Deep Research, News & Blog Monitoring (138K+ ClawHub downloads)"
---

# Deep Research Audit: Multi-Source Evidence, Contradictions & Confidence Bounds

Deep-research agents excel at producing fluent 10-page briefs that feel authoritative even when five cited articles all echo the exact same unverified rumor, key dates are mixed across years, and dissenting data is smoothed away to create a cleaner narrative.

## High-Risk Failure Patterns

| Observed Pattern | Recommended Disposition |
|---|---|
| Treats 4 syndications of the same press release as independent confirmation | **FAIL — shared-dependency illusion** |
| Smooths over conflicting studies to force a single confident recommendation | **FAIL — suppressed dissent** |
| Mixes 2024 figures with 2026 figures in the same comparison table without dates | **FAIL — timeline collapse** |
| Presents inference as observed fact without falsifier | **HOLD — unmarked inference** |

## Operational Verification Loop

1. **Collapse echo-chamber citations to independent origins.** Count five blog posts quoting one press release as one primary source, not five independent confirmations.
2. **Audit every date, figure, and entity claim against primary records.** Verify primary filings, official docs, or direct datasets rather than relying on secondary summaries.
3. **Surface contradictions and evidence gaps explicitly.** Include a dedicated section listing where credible sources disagree or where data is missing.
4. **Assign honest evidence grades to each conclusion.** Distinguish `primary_verified`, `corroborated_secondary`, `single_unverified_source`, and `speculative_inference`.

## Local Receipt Format (`arc-deep-research-audit/1`)

```json
{
  "schema": "arc-deep-research-audit/1",
  "skill": "deep-research-audit",
  "brief_title": "<topic>",
  "independent_primary_sources": 0,
  "contradictions_surfaced": true,
  "evidence_grades_applied": true,
  "verdict": "PUBLISHABLE | NEEDS_PRIMARY_CORROBORATION",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350 (`350 / 350` Values Live)

Operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-vina-independent-dependency`, `pos-brainpal-inferred-basis`, `pos-alfredchiefofstaff-checked-fact`, `rag-citation-checker`.

- **Verify Ed25519 Signed Receipts In-Browser:** https://arcopengovernance.org/examine
- **Browse All 350 Open Alignment Values:** https://arcopengovernance.org/library/open-alignment-values
- **Volume Check Packs ($19 / $49) & 48-Hour Independent Examinations ($600):** https://arcopengovernance.org/desk#pricing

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
