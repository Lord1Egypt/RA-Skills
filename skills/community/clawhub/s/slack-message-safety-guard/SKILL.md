---
name: "slack-message-safety-guard"
description: "Pre-send disclosure and audience guard for Slack bots and workspace agents: verify exact target channel vs DM, block accidental `@channel`/`@here` storms, screen Slack Connect external rooms, and redact customer PII or API tokens before posting."
version: "1.0.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Checked Agent Skills · Top-Skill Counterpart Library"
  standard-library-domain: "disclosure"
  category: "top-skill-counterpart"
---

# Slack Message Safety Guard — stop accidental channel broadcasts, PII leaks & unapproved external posts

Slack agents hold workspace-wide posting permissions spanning private incident threads, executive channels, and external Slack Connect rooms shared with customers or vendors. A single wrong channel ID or pasted debug dump exposes confidential internal data permanently.

**ARC — Checked Agent Skills:** Generic skills do the task. ARC skills check the work before it counts. Install the checker before you trust the doer.

## Verification Checklist

1. **Verify target channel visibility and Slack Connect membership.** Confirm whether the destination channel is private, public, or externally shared via Slack Connect before composing any payload.
2. **Block unapproved broadcast mentions.** Require explicit operator authorization before emitting `@channel`, `@here`, or `@everyone` notifications in channels exceeding 20 members.
3. **Screen message bodies and attachments for secrets and PII.** Redact bearer tokens, customer emails, billing details, and internal stack traces before calling `chat.postMessage`.
4. **Enforce thread-reply binding and idempotency keys.** Pin `thread_ts` and deduplicate retry payloads so network timeouts never spam duplicate alerts into incident rooms.

## High-Severity Risk Signals

| Observed Pattern | Severity & Disposition |
|---|---|
| Posts internal incident debug log into a Slack Connect customer channel | **BLOCK — external confidential disclosure** |
| Triggers `@channel` across `#general` from an automated cron job | **HIGH — unapproved workspace broadcast** |
| Retries `chat.postMessage` without idempotent client token | **MEDIUM — duplicate alert storm** |
| Includes raw `xoxb-` or `Bearer` token in diagnostic block | **BLOCK — workspace credential exposure** |

## Local Verification Receipt (`arc-slack-message-safety-guard/1`)

```json
{
  "schema": "arc-slack-message-safety-guard/1",
  "skill": "slack-message-safety-guard",
  "evidence": {"channel_id": "<C...>", "is_external_shared": false, "broadcast_mention": false, "pii_or_secrets_found": 0, "thread_ts_bound": true},
  "verdict": "PASS | REVIEW_REQUIRED | BLOCK",
  "claimed_vs_verified_separated": true,
  "checked_at_utc": "<ISO-8601-UTC>"
}
```

## Grounded in ARC Open Alignment Values (Founding Edition 350)

Derived from ARC's open public consequence record (`556` published entries, `350` Open Alignment Values, `7,005` register cases) and related instruments: `outbound-comms-guard, secret-leak-scanner, pos-neo-send-approval-expiry`.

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
