---
name: "api-retry-idempotency"
description: "Use when building payment, webhook, email, or SaaS API agents: verify stable idempotency keys, timeout-after-commit reconciliation, and batch failure isolation with a free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.7
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "reliability"
  category: "high-intent-utility"
---

# API Retry & Idempotency Fence: Safe Recovery for Autonomous Tool Callers

Every distributed API eventually drops a connection *after* the remote server commits the write. Without a retry fence and post-timeout state lookup, automated agents resend customer emails, post duplicate webhooks, create double tickets, or replay entire batches when item #47 out of 50 fails.

## Pre-Flight & Post-Flight Verification Checklist

1. **Distinguish safe read retries from non-idempotent mutations.** Allow automatic backoff on GET/HEAD, but require idempotency keys or remote state checks on POST/PUT/DELETE.
2. **Check remote effect before re-issuing after timeout.** When a write times out, query the destination resource by correlation ID before deciding whether to retry.
3. **Advance batch cursors strictly per settled item.** Checkpoint each completed item individually so resuming an interrupted batch skips settled records cleanly.
4. **Route poison pills to an explicit dead-letter record.** Cap retries per item and record exact error payloads rather than looping indefinitely.

## High-Severity Red Flags

| Observed Signal | Recommended Disposition |
|---|---|
| Blindly retries POST requests on socket timeout without correlation lookup | **HIGH — duplicate side effects** |
| Re-runs entire batch from index 0 after partial failure | **HIGH — replays settled items** |
| Advances checkpoint cursor before confirming HTTP 2xx settlement | **HIGH — silent data loss** |
| No exponential backoff or retry cap on HTTP 429 | **MEDIUM — account ban / loop storm** |

## Local Verification Receipt (`arc-api-retry-fence/1`)

Produce this structured JSON receipt locally after running the audit so an independent reviewer or CI gate can recompute your verdict:

```json
{
  "schema": "arc-api-retry-fence/1",
  "skill": "api-retry-idempotency",
  "integration_or_job": "<api-client-or-batch>",
  "idempotency_key_strategy": "<deterministic-source>",
  "timeout_lookup_before_retry": true,
  "per_item_checkpointing": true,
  "verdict": "FENCED | DUPLICATE_RISK",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350

This operational skill operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350** (`350 / 350` Values live across `@arc-open-governance`): `pos-neo-retry-fencing`, `pos-neo-identical-calls`, `pos-octohallhq-batch-isolation`, `pos-luxislistening-batch-resume`.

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "api-retry-idempotency", "skill_version": "0.1.7", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
