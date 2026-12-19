---
name: "trading-signal-verifier"
description: "Use when you need to verify before it counts. Pre-trade and research verification for stock, options, crypto, and quantitative data-analysis AI agents: verify live quote timestamps, detect stale/cached market data, catch look-ahead and survivorship bias, and enforce strict denominator and fee accounting. Returns a verdict with evidence and a receipt; claimed is never blended with verified."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "economics"
  target-category: "Stocks, Crypto & Data Analysis Agents (143K+ ClawHub downloads)"
---

# Trading Signal Verifier: Quote Freshness, Look-Ahead & Backtest Bias Auditor

Financial and stock-analysis agents routinely generate high-confidence trade signals from 15-minute delayed quotes, after-hours stale caches, unadjusted stock splits, or backtests that quietly leak future prices and ignore slippage and fees. Acting on unverified market data turns speed into capital loss.

## High-Risk Failure Patterns

| Observed Pattern | Recommended Disposition |
|---|---|
| Computes intraday entry from stale prior-day close cache | **BLOCK — stale quote** |
| Backtest normalizes dataset using full-series mean/max | **FAIL — look-ahead leakage** |
| Reports win rate without trade count, drawdown, or fee drag | **FAIL — missing denominator & costs** |
| Conflates hypothetical backtest with live out-of-sample performance | **HOLD — unvalidated edge** |

## Operational Verification Loop

1. **Verify quote timestamp, market session, and feed latency.** Print exact UTC timestamp, exchange/source, and whether the quote is real-time, delayed, or prior-close before computing signals.
2. **Audit backtests for look-ahead, survivorship, and split bias.** Confirm feature windows strictly precede signal timestamps, delisted tickers are included, and prices are split/dividend adjusted.
3. **Include realistic fees, spread, and slippage in every return figure.** Never report gross paper returns as net realizable edge without naming transaction cost assumptions.
4. **Separate research analysis from execution authority.** Treat every signal as advisory unless an independently authorized execution boundary with hard risk caps signs off.

## Local Receipt Format (`arc-trading-signal-receipt/1`)

```json
{
  "schema": "arc-trading-signal-receipt/1",
  "skill": "trading-signal-verifier",
  "symbol_or_strategy": "<ticker-or-model>",
  "quote_timestamp_utc": "<iso>",
  "lookahead_and_fee_checked": true,
  "sample_size_n": 0,
  "verdict": "SIGNAL_GROUNDED | STALE_OR_BIASED",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350 (`350 / 350` Values Live)

Operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-christine-diffusionpond-baseline`, `pos-christine-seat-denominator`, `pos-gavin-limit-word`, `wallet-spend-cap`.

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
