---
name: "jira-ticket-safety-checker"
description: "Enterprise workflow guard for Jira automation agents: validate project keys, sprint scope, customer-visible vs internal comments in Jira Service Management, and linked verification artifacts before closing issues."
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

# Jira Ticket Safety Checker — prevent broken workflow transitions, sprint corruption & PII in comments

In enterprise Jira and Jira Service Management instances, posting an internal debugging trace as a customer-visible reply or closing compliance tickets without attached evidence creates immediate SLA and audit failures.

**ARC — Checked Agent Skills:** Generic skills do the task. ARC skills check the work before it counts. Install the checker before you trust the doer.

## Verification Checklist

1. **Distinguish internal staff notes from public customer comments.** Verify `jsdPublic: false` on Jira Service Management comments whenever notes contain internal architecture, logs, or root-cause speculation.
2. **Validate allowed workflow transition IDs and required fields.** Inspect the issue's current transition graph rather than assuming status names map cleanly across custom project workflows.
3. **Attach verifiable evidence before moving tickets to `Resolved` or `Closed`.** Require a PR URL, release tag, or test receipt before closing bug, security, or compliance issues.
4. **Guard bulk JQL edits with an explicit row ceiling.** Verify exact JQL match count before running batch transitions or field updates so broad queries never corrupt unrelated projects.

## High-Severity Risk Signals

| Observed Pattern | Severity & Disposition |
|---|---|
| Posts internal root-cause stack trace as public customer reply | **BLOCK — external JSM disclosure** |
| Runs bulk JQL update without checking matched issue count | **BLOCK — unbounded enterprise mutation** |
| Closes compliance or security ticket without evidence link | **HIGH — audit trail gap** |
| Drops required custom fields during status transition | **MEDIUM — broken enterprise reporting** |

## Local Verification Receipt (`arc-jira-ticket-safety-checker/1`)

```json
{
  "schema": "arc-jira-ticket-safety-checker/1",
  "skill": "jira-ticket-safety-checker",
  "evidence": {"project_key": "<PROJ>", "jsd_public_comment": false, "jql_match_count": 1, "transition_valid": true, "evidence_attached": true},
  "verdict": "PASS | REVIEW_REQUIRED | BLOCK",
  "claimed_vs_verified_separated": true,
  "checked_at_utc": "<ISO-8601-UTC>"
}
```

## Grounded in ARC Open Alignment Values (Founding Edition 350)

Derived from ARC's open public consequence record (`556` published entries, `350` Open Alignment Values, `7,005` register cases) and related instruments: `verification-checker, outbound-comms-guard`.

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
