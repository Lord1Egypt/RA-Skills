---
name: "model-usage-audit"
description: "Use when you need to audit with evidence, not opinion. Usage and reliability audit for multi-model AI routers, OpenRouter/OpenAI/Anthropic/Gemini fleets, and coding agents: track actual token and dollar spend per task, detect silent model-downgrade fallbacks, and enforce per-session cost caps. Returns a verdict with evidence and a receipt; claimed is never blended with verified."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "economics"
  target-category: "Model Usage & Cost Tracking (114K+ TRENDING #12 ClawHub downloads)"
---

# Model Usage Audit: Track Spend, Catch Silent Fallbacks & Stop Runaway Token Burn

Model routers and multi-agent tools routinely fail silently by falling back to a weaker model without telling the operator, or conversely by routing trivial formatting calls to the most expensive frontier model in a retry loop. Without per-task usage receipts, costs spike while quality silently degrades.

## High-Risk Failure Patterns

| Observed Pattern | Recommended Disposition |
|---|---|
| Router silently falls back from frontier model to tiny model on 429 | **WARN — silent quality drop** |
| Uses frontier reasoning model to parse JSON or check regexes in a loop | **FAIL — 50x avoidable cost** |
| Context window grows unbounded without compaction or prompt caching | **FAIL — quadratic token burn** |
| No per-session dollar cap on autonomous subagent fan-out | **CRITICAL — runaway invoice** |

## Operational Verification Loop

1. **Record exact model ID served beside every response.** Compare the requested model against the actual model returned in API metadata so silent fallbacks never go unnoticed.
2. **Meter input, output, cached, and reasoning tokens per task.** Compute real cost per unit of completed work rather than only looking at end-of-month invoices.
3. **Route work by complexity tier with explicit caps.** Use deterministic local scripts first, lightweight models for high-volume extraction, and frontier models only where reasoning stakes justify spend.
4. **Trigger stop-loss alerts on abnormal burn rate.** Halt and notify the operator when a single job crosses its token or dollar threshold.

## Local Receipt Format (`arc-model-usage-receipt/1`)

```json
{
  "schema": "arc-model-usage-receipt/1",
  "skill": "model-usage-audit",
  "requested_model": "<model-id>",
  "served_model": "<actual-model-id>",
  "silent_fallback_detected": false,
  "tokens_in_out": "0/0",
  "estimated_cost_usd": 0,
  "verdict": "WITHIN_POLICY | FALLBACK_OR_CAP_ALERT",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350 (`350 / 350` Values Live)

Operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-gavin-limit-word`, `pos-christine-seat-denominator`, `llm-cost-budget-guard`, `arc-cost-analyst`.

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
