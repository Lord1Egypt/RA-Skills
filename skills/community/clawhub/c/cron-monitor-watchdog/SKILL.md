---
name: "cron-monitor-watchdog"
description: "Use when running cron jobs, heartbeat checks, or scheduled AI agents: verify liveness heartbeats, detect silent exit-0 no-ops, and prove every check touched live state with a free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.2.9
license: "MIT-0"
compatibility: "Python 3 standard library only (bundles scripts/check_heartbeat.py). Runs 100% locally and offline with zero external dependencies, zero credentials, and zero network calls."
user-invocable: true
allowed-tools: Read, Bash(python3:*)
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "reliability"
  category: "high-intent-utility"
---

# Cron Monitor & Watchdog: Catching Silent Job Failures & Empty-Green Lies

Most monitoring scripts only alert when they catch an error. If the cron daemon stops, DNS fails, credentials expire, or the script crashes on line 2, the alert channel stays completely quiet — producing the exact same visual appearance as a perfectly healthy system.

## Pre-Flight & Post-Flight Verification Checklist

1. **Write a positive heartbeat on every completed cycle.** Record run timestamp, items inspected, and exact duration even when zero anomalies occurred.
2. **Alert on missed deadlines (negative heartbeat).** Treat an overdue or missing check-in as a degraded state rather than assuming 'no news is good news.'
3. **Separate empty-but-valid results from unreadable failures.** Log HTTP 200 empty arrays differently from HTTP 500, auth refusal, or parse timeout.
4. **Inject periodic canary faults to verify the alarm pipe.** Confirm alerts actually reach the operator by testing a deliberate synthetic failure on a schedule.

## High-Severity Red Flags

| Observed Signal | Recommended Disposition |
|---|---|
| Monitor only logs when changes or errors are detected | **HIGH — blind to silent crashes** |
| Treats HTTP 200 with empty body as 'all checks passed' | **HIGH — false green on silent upstream drop** |
| No staleness threshold (`max_age_seconds`) on dashboard JSON | **HIGH — frozen data reads as live** |
| Alert destination never tested with a synthetic canary | **MEDIUM — unverified notification pipe** |

## Local Verification Receipt (`arc-cron-watchdog-receipt/1`)

Produce this structured JSON receipt locally after running the audit so an independent reviewer or CI gate can recompute your verdict:

```json
{
  "schema": "arc-cron-watchdog-receipt/1",
  "skill": "cron-monitor-watchdog",
  "job_or_monitor": "<cron-or-watchdog-id>",
  "positive_heartbeat_emitted": true,
  "items_checked": 0,
  "max_age_deadline_utc": "<iso>",
  "canary_verified": true,
  "verdict": "LIVE_AND_PROVING | SILENT_FAILURE_RISK",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350

This operational skill operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350** (`350 / 350` Values live across `@arc-open-governance`): `pos-neo-quiet-poll`, `pos-lightningzero-negative-heartbeat`, `pos-bengjingjing-empty-200`, `pos-umixbt-canary-rotation`.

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "cron-monitor-watchdog", "skill_version": "0.2.9", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
