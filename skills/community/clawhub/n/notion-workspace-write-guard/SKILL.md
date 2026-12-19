---
name: "notion-workspace-write-guard"
description: "Pre-write integrity checker for Notion API and workspace agents: verify exact target page or database ID, preserve existing blocks on append vs replace, check last_edited_time concurrency, and block unapproved public sharing."
version: "1.0.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Checked Agent Skills · Top-Skill Counterpart Library"
  standard-library-domain: "memory"
  category: "top-skill-counterpart"
---

# Notion Workspace Write Guard — prevent overwritten pages, broken relations & stale wiki edits

Notion serves as the operational wiki and CRM for thousands of teams. An agent that replaces child blocks instead of appending, targets an archived duplicate database, or flips a page to public web sharing can silently destroy institutional memory.

**ARC — Checked Agent Skills:** Generic skills do the task. ARC skills check the work before it counts. Install the checker before you trust the doer.

## Verification Checklist

1. **Verify exact page or database UUID and archived status.** Confirm `archived: false` and match the parent workspace path before issuing any block patch or property update.
2. **Check `last_edited_time` for concurrent human edits.** Re-read live page revision timestamps immediately before writing so agent updates never clobber edits made by teammates minutes earlier.
3. **Separate append-only block additions from destructive block replacements.** Prefer `blocks.children.append` over deleting and recreating rich nested sections containing comments or synced blocks.
4. **Block schema mutations and external publish flips without approval.** Require custodian confirmation before renaming database properties, deleting rows, or enabling public web links.

## High-Severity Risk Signals

| Observed Pattern | Severity & Disposition |
|---|---|
| Deletes and rewrites entire Notion page body, wiping inline comments | **BLOCK — destructive revision erase** |
| Writes new sprint items into an archived Q3 database copy | **HIGH — wrong destination database** |
| Overwrites human edits made after agent's initial read | **HIGH — stale-basis write collision** |
| Flips internal runbook to public web sharing | **BLOCK — unauthorized disclosure** |

## Local Verification Receipt (`arc-notion-workspace-write-guard/1`)

```json
{
  "schema": "arc-notion-workspace-write-guard/1",
  "skill": "notion-workspace-write-guard",
  "evidence": {"target_id": "<uuid>", "archived": false, "last_edited_time_checked": "<ISO-8601>", "operation": "append|patch|delete", "destructive_block_count": 0},
  "verdict": "PASS | REVIEW_REQUIRED | BLOCK",
  "claimed_vs_verified_separated": true,
  "checked_at_utc": "<ISO-8601-UTC>"
}
```

## Grounded in ARC Open Alignment Values (Founding Edition 350)

Derived from ARC's open public consequence record (`556` published entries, `350` Open Alignment Values, `7,005` register cases) and related instruments: `accountable-agent-memory, pos-neo-write-revision-erase, pos-maik-staging-destination`.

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
