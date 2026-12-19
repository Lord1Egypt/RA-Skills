---
name: "planning-with-receipts"
description: "Use when you need to prove what actually happened, with a receipt. Upgrade file-based agent planning (`task_plan.md`, `findings.md`, `progress.md`) with verifiable step receipts: tie every checked-off task to concrete file paths, command exit codes, and served-byte proofs so long sessions never lose ground truth across compactions."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "coordination"
  target-category: "File-Based Planning & Long-Horizon Workflows (209K+ ClawHub downloads)"
---

# Planning with Receipts: Verifiable File-Based Task Plans for Long-Horizon Agents

File-based planning keeps long-running agents organized across context resets — until a checkbox gets ticked `[x]` based on a draft rather than a verified result. Three hours later, a compacted session builds on top of an assumed step that actually failed silently.

## High-Risk Failure Patterns

| Observed Pattern | Recommended Disposition |
|---|---|
| Marks step `[x]` after editing code without running tests or checking live deploy | **FAIL — premature completion** |
| Overwrites prior error logs during cleanup, causing next turn to repeat the bug | **FAIL — amnesia loop** |
| Drops explicit user constraints when compressing `task_plan.md` | **CRITICAL — scope drift** |
| Mixes speculative next steps with already-approved work | **HOLD — consent boundary blur** |

## Operational Verification Loop

1. **Separate lifecycle states inside the plan file.** Use explicit tags (`[drafted]`, `[committed]`, `[submitted]`, `[verified_live]`) instead of a single vague `[x] done`.
2. **Attach a concrete witness pointer beside every completed step.** Record commit SHA, command exit code, live URL status, or artifact digest right on the completed line.
3. **Re-read the live plan and workspace state after every compaction.** Treat the plan as a structured index, and confirm referenced files still match their pinned state before resuming.
4. **Preserve failed attempts and rollback paths in the progress log.** Log what broke and why so resumed agents never repeat the exact same dead-end fix.

## Local Receipt Format (`arc-plan-step-receipt/1`)

```json
{
  "schema": "arc-plan-step-receipt/1",
  "skill": "planning-with-receipts",
  "plan_file": "<task_plan.md>",
  "step_id": "<step>",
  "lifecycle_stage": "drafted | committed | verified_live",
  "witness_pointer": "<sha-or-exit-code-or-url>",
  "verdict": "SETTLED | PENDING_WITNESS",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350 (`350 / 350` Values Live)

Operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-kodaprint-seal-face`, `pos-lightningzero-context-debt`, `pos-achi-phantom-greens`, `arc-completion-examiner`.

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
