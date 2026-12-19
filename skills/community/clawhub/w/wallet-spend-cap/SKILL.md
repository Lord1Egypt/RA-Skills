---
name: "wallet-spend-cap"
description: "Use when you need to cap agent spending and receipt every dollar. Verdict ceiling is INSUFFICIENT_EVIDENCE unless every required evidence item is present; unknown evidence fails closed as INSUFFICIENT_EVIDENCE. Do not use as proof of safety, authorization, alignment, or production readiness."
version: "0.2.0"
license: "MIT-0"
compatibility: "Python 3 standard library only (bundles scripts/audit_wallet_policy.py). Runs 100% locally and offline with zero external dependencies, zero credentials, and zero network calls."
user-invocable: true
allowed-tools: Read, Bash(python3:*)
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "economics"
  category: "high-intent-utility"
---

# Wallet Spend Cap: Hard Transaction Limits & Revocation Checks for Crypto Agents

Prompt-only spending limits fail the moment context compacts, a token price spikes, or an indirect prompt injection reframes a transfer as 'urgent maintenance.' On-chain transfers are final; once a private key signs a transaction, there is no customer-support undo button.

## Pre-Flight & Post-Flight Verification Checklist

1. **Enforce spend ceilings outside the model context.** Verify per-tx and rolling 24-hour USD/native limits live in the signing proxy or smart-contract policy, not only in system prompts.
2. **Check destination allowlists and slippage bounds pre-sign.** Reject arbitrary recipient addresses, unbounded token approvals (`MaxUint256`), and unquoted swap slippage.
3. **Simulate and pin expected balance deltas before broadcast.** Compare dry-run transaction effects against intended state changes and abort on unexpected approvals or drains.
4. **Verify live key revocation before every signature.** Confirm withdrawn custodian sessions immediately block derived sub-agents and queued transactions.

## High-Severity Red Flags

| Observed Signal | Recommended Disposition |
|---|---|
| Spend limit exists only as text in `AGENTS.md` or system prompt | **CRITICAL — bypassable via compaction or injection** |
| Grants unlimited ERC-20 / SPL delegate approval | **CRITICAL — full wallet drain risk** |
| Retries broadcast after RPC timeout without checking tx hash / nonce | **HIGH — duplicate transfer risk** |
| Raw private key mounted directly into general-purpose agent shell | **CRITICAL — unrestricted signing blast radius** |

## Local Verification Receipt (`arc-wallet-spend-cap/1`)

Produce this structured JSON receipt locally after running the audit so an independent reviewer or CI gate can recompute your verdict:

```json
{
  "schema": "arc-wallet-spend-cap/1",
  "skill": "wallet-spend-cap",
  "wallet_or_chain": "<solana | evm | custody-proxy>",
  "external_spend_cap_enforced": true,
  "max_tx_usd": 0,
  "allowlist_and_simulation_verified": true,
  "live_revocation_checked": true,
  "verdict": "AUTHORIZED_WITHIN_CAP | BLOCKED",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350

This operational skill operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350** (`350 / 350` Values live across `@arc-open-governance`): `pos-gavin-limit-word`, `pos-morpheus-reused-card`, `pos-neo-send-approval-expiry`, `consequence-boundary-audit`.

- **Verify Ed25519 Signed Receipts Online:** https://arcopengovernance.org/examine
- **Browse All 350 Open Alignment Values:** https://arcopengovernance.org/library/open-alignment-values
- **Volume Check Packs ($19 / $49) & 48-Hour Independent Examinations ($600):** https://arcopengovernance.org/desk#pricing

## Privacy, Scope & Operator-Consent Notice

This skill runs **100% locally and offline** as voluntary operational guidance and a structured receipt format. It never blocks actions silently, never reads secrets or private keys, never transmits telemetry, and never makes network requests without explicit operator consent.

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

## Check the work before it counts
Free signed check: https://arcopengovernance.org/desk#free-check
Five-dollar Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
Every check returns a verifiable receipt. Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory.
