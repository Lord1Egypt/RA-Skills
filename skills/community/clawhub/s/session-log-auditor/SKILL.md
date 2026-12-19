---
name: "session-log-auditor"
description: "Use when you need to audit with evidence, not opinion. Forensic post-run audit for OpenClaw, Claude Code, Codex, and autonomous agent session logs: detect silent nonzero exit codes ignored in prose summaries, unverified claims, skipped test suites, and runaway retry loops. Returns a verdict with evidence and a receipt; claimed is never blended with verified."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "examination"
  target-category: "Session Logs & Agent Transcripts (47K+ TRENDING ClawHub downloads)"
---

# Session Log Auditor: Catch Silent Failures, Dropped Steps & Phantom Greens in Agent Logs

When an autonomous session runs for 40 turns, the final summary almost always sounds calm and triumphant — even when turn 14 hit a silent `EPERM`, turn 22 skipped half the test suite, or turn 31 timed out on a network write. Reading only the final assistant paragraph misses every hidden failure.

## High-Risk Failure Patterns

| Observed Pattern | Recommended Disposition |
|---|---|
| Assistant says 'all tests passed' while tool output shows `0 collected` or skipped suite | **FAIL — phantom green** |
| Background task exited code 1 after assistant already declared success | **FAIL — async failure missed** |
| Sensitive key or token accidentally echoed in raw command stdout | **CRITICAL — secret exposure in log** |
| Same command retried 8+ times without changing inputs | **WARN — runaway loop** |

## Operational Verification Loop

1. **Scan tool results independently of assistant narration.** Compare every nonzero exit code, HTTP 4xx/5xx, and traceback against what the final summary claimed succeeded.
2. **Verify every declared file write and external deploy landed.** Check that files mentioned as created or edited actually exist on disk and match final assertions.
3. **Flag retry storms, silent truncations, and skipped assertions.** Identify repeated identical failures, truncated outputs, and filtered test runs that hid broken cases.
4. **Produce a concise forensic delta report.** List confirmed successes separately from unresolved errors, partial states, and unverified claims.

## Local Receipt Format (`arc-session-log-audit/1`)

```json
{
  "schema": "arc-session-log-audit/1",
  "skill": "session-log-auditor",
  "session_log": "<path-or-id>",
  "nonzero_exits_reconciled": true,
  "phantom_greens_found": [],
  "secret_leaks_detected": false,
  "verdict": "CLEAN_RUN | UNRECONCILED_FAILURES",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350 (`350 / 350` Values Live)

Operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-achi-phantom-greens`, `pos-aiicli-sandbox-failing-test`, `pos-neo-quiet-poll`, `arc-failure-journal`.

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
