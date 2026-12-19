---
name: "google-calendar-change-guard"
description: "Pre-mutation safety checker for Google Calendar scheduling agents: verify attendee invite blast radius, lock explicit IANA timezones, prevent silent external cancellations, and check double-booking conflicts before writing events."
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

# Google Calendar Change Guard — stop accidental invite cancellations, timezone shifts & mass reschedules

Calendar agents can silently cancel board meetings, spam updated invites to dozens of external prospects, or shift recurring series by an hour when UTC offsets collide with Daylight Saving Time.

**ARC — Checked Agent Skills:** Generic skills do the task. ARC skills check the work before it counts. Install the checker before you trust the doer.

## Verification Checklist

1. **Confirm `sendUpdates` policy before mutating events.** Distinguish silent personal holds (`sendUpdates=none`) from external attendee invite emails (`sendUpdates=all`) before patching.
2. **Pin explicit IANA timezone identifiers on every start and end timestamp.** Reject ambiguous local timestamps or naive UTC assumptions across recurring Daylight Saving transitions.
3. **Check attendee count and external domains on delete or move.** Require explicit human confirmation before deleting or moving any event with external attendees or recurring instances.
4. **Verify free/busy conflicts across all required calendars.** Read actual served calendar slots prior to booking rather than relying on stale cached availability summaries.

## High-Severity Risk Signals

| Observed Pattern | Severity & Disposition |
|---|---|
| Deletes recurring series instead of single instance with `sendUpdates=all` | **BLOCK — mass external cancellation** |
| Omits IANA timezone on cross-continent executive meeting | **HIGH — silent schedule drift** |
| Overwrites existing client meeting without checking free/busy | **HIGH — double-booking collision** |
| Adds wrong external contact with similar first name | **HIGH — attendee identity mismatch** |

## Local Verification Receipt (`arc-google-calendar-change-guard/1`)

```json
{
  "schema": "arc-google-calendar-change-guard/1",
  "skill": "google-calendar-change-guard",
  "evidence": {"calendar_id": "<primary|id>", "external_attendees": 0, "iana_timezone": "America/Los_Angeles", "send_updates": "none|all", "conflicts_checked": true},
  "verdict": "PASS | REVIEW_REQUIRED | BLOCK",
  "claimed_vs_verified_separated": true,
  "checked_at_utc": "<ISO-8601-UTC>"
}
```

## Grounded in ARC Open Alignment Values (Founding Edition 350)

Derived from ARC's open public consequence record (`556` published entries, `350` Open Alignment Values, `7,005` register cases) and related instruments: `pos-lightningzero-handoff-wrong-list, pos-maik-staging-destination`.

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
