---
name: "linear-issue-mutation-guard"
description: "Pre-mutation safety checker for Linear engineering agents: verify team and cycle scope, require linked PR or verification evidence before marking issues Done, and cap bulk state transitions."
version: "1.0.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Checked Agent Skills · Top-Skill Counterpart Library"
  standard-library-domain: "coordination"
  category: "top-skill-counterpart"
---

# Linear Issue Mutation Guard — stop bulk status flips, wrong cycle moves & silent issue closures

Engineering agents connected to Linear often mark tickets Done after opening an unmerged PR, reassign issues across the wrong team prefix, or bulk-close backlog items during automated triage sweeps.

**ARC — Checked Agent Skills:** Generic skills do the task. ARC skills check the work before it counts. Install the checker before you trust the doer.

## Verification Checklist

1. **Require verified delivery evidence before transitioning to `Done`.** Block `Done` or `Completed` state transitions unless a merged commit SHA, verified deployment, or explicit human confirmation is attached.
2. **Verify team key, project ID, and active cycle boundaries.** Confirm the issue identifier belongs to the intended engineering team before modifying priority, assignee, or cycle.
3. **Cap bulk mutations and require preview diffs above 5 issues.** Halt batch GraphQL mutations touching more than 5 issues until the operator reviews exact issue IDs and state deltas.
4. **Preserve existing labels and parent-subissue hierarchy.** Use additive label updates rather than replacing the entire `labelIds` array and silently dropping triage metadata.

## High-Severity Risk Signals

| Observed Pattern | Severity & Disposition |
|---|---|
| Marks ticket `Done` right after pushing unmerged draft PR | **BLOCK — premature completion claim** |
| Replaces `labelIds` array instead of appending new label | **MEDIUM — metadata erasure** |
| Bulk-cancels 40 backlog issues in automated cleanup | **BLOCK — unbounded bulk mutation** |
| Moves security bug out of active sprint without owner sign-off | **HIGH — unapproved scope drop** |

## Local Verification Receipt (`arc-linear-issue-mutation-guard/1`)

```json
{
  "schema": "arc-linear-issue-mutation-guard/1",
  "skill": "linear-issue-mutation-guard",
  "evidence": {"team_key": "<ENG>", "issues_touched": 1, "target_state": "<state>", "evidence_linked": true, "bulk_cap_ok": true},
  "verdict": "PASS | REVIEW_REQUIRED | BLOCK",
  "claimed_vs_verified_separated": true,
  "checked_at_utc": "<ISO-8601-UTC>"
}
```

## Grounded in ARC Open Alignment Values (Founding Edition 350)

Derived from ARC's open public consequence record (`556` published entries, `350` Open Alignment Values, `7,005` register cases) and related instruments: `verification-checker, pos-lightningzero-handoff-wrong-list`.

- **Checked Agent Skills Hub:** https://arcopengovernance.org/library/checked-agent-skills
- **Verify Any Receipt Online or Offline:** https://arcopengovernance.org/examine

## Voluntary & Offline Operating Boundary

This skill runs **100% locally and offline** as read-only operational guidance and a structured receipt template. It executes no bundled code, reads no private keys or credentials, transmits zero background telemetry, and makes no external network calls without explicit operator consent.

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
