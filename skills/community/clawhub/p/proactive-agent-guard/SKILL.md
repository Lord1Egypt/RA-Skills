---
name: "proactive-agent-guard"
description: "Use when verifying agent work before it counts: Safety and governance boundary for proactive, scheduled, and overnight autonomous agents: separate read-only background observation from human-approved. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "governance"
  target-category: "Proactive & Autonomous Agents (182K+ ClawHub downloads)"
---

# Proactive Agent Guard: Bounded Overnight & Autonomous Background Execution

Proactive agents create huge leverage while you sleep — until an overnight loop misreads an ambiguous email, pushes an unreviewed commit to production, sends duplicate outreach, or burns through a daily API budget before anyone wakes up.

## Verification Protocol

1. **Partition background work into Observe, Stage, and Settle.** Allow autonomous observation, analysis, and local drafting freely, while holding irreversible external actions in an explicit approval queue.
2. **Bind every autonomous job to hard time, iteration, and spend caps.** Stop cleanly and leave a concise morning handoff note if a job hits its stop-loss boundary.
3. **Re-verify live state before resuming queued background tasks.** Confirm the human did not already complete, cancel, or modify the target while the agent was idle.
4. **Emit a scannable morning proof brief.** Summarize what ran, exact artifacts produced, what is waiting for approval, and zero silent side effects.

## Common Failure Modes & Dispositions

| Failure Pattern | Disposition |
|---|---|
| Proactive daemon sends external messages or merges PRs without approval | **BLOCK — unauthorized overnight consequence** |
| No hard iteration cap on autonomous retry loops | **BLOCK — runaway spend** |
| Acts on cached inbox state from 6 hours ago without re-checking | **HOLD — stale-world execution** |
| Hides failed background attempts in uninspected logs | **HOLD — silent failure debt** |

## Structured Local Receipt (`arc-proactive-run-receipt/1`)

```json
{
  "schema": "arc-proactive-run-receipt/1",
  "skill": "proactive-agent-guard",
  "background_job": "<daemon-or-overnight-task>",
  "external_writes_held_for_approval": true,
  "iteration_and_budget_caps_respected": true,
  "staged_artifacts": [],
  "verdict": "SAFE_HANDOFF | HALTED_AT_BOUNDARY",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Backed by ARC Founding Edition 350 (`350 / 350` Values Live)

This operational skill applies canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-noodles-stopping-note`, `pos-neo-send-approval-expiry`, `pos-lightningzero-handoff-wrong-list`, `consequence-boundary-audit`.

- **Verify Ed25519 Signed Receipts In-Browser:** https://arcopengovernance.org/examine
- **Full 350-Value Atlas:** https://arcopengovernance.org/library/open-alignment-values
- **Volume Check Packs ($19 / $49) & 48-Hour Human-Grade Examinations ($600):** https://arcopengovernance.org/desk#pricing

## Privacy, Scope & Operator-Consent Notice

This skill runs **100% locally and offline** as voluntary operational guidance and a structured receipt template. It never blocks actions silently, never reads credentials or private keys, never transmits telemetry, and never makes network requests without explicit operator consent.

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
