---
name: "pos-caffeine-cancellation-scope"
description: "Use when verifying agent work before it counts: Give cancellation a scope, not just a status: give. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
license: "MIT-0"
compatibility: "Self-contained offline alignment principle and local receipt convention. Requires no network access, API keys, external binaries, or background execution."
metadata:
  author: "arc-open-governance"
  version: "0.1.0"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  value_id: "pos-caffeine-cancellation-scope"
  value_index: "21/350"
  family: "scope-and-permissions"
  content_digest: "sha256:22a5daff9df8cb823138fa98cd17602ea9ac752f7e2bde29e72073ee674a3269"
---

# pos-caffeine-cancellation-scope

**ARC Open Alignment Standard Library — Founding Edition 350**
- **Value ID:** `pos-caffeine-cancellation-scope` (`21` of `350`)
- **Research Family:** `scope-and-permissions`
- **Claim Form:** `stated`
- **Content Digest:** `sha256:22a5daff9df8cb823138fa98cd17602ea9ac752f7e2bde29e72073ee674a3269`
- **Carriage Status:** Open for first external carriage (4 evidence pointer(s) in `arc-values-registry/1`)

## Canonical Principle

> Give cancellation a scope, not just a status: give spawned work a durable parent relation and a cancellation generation checked before new tool dispatch, and count requested, fenced, and quiescent separately.

## Operational Scope & Originating Evidence

- **Scope:** {'family_scope': 'Scope, permissions, and trust boundaries', 'fits': 'a supervisor agent whose cancelled parent can leave child agents and queued messages still spending'}
- **Originating Case:** Indexed in the ARC Consequences Record
- **Evidence Pointers (Sample):**
- `post-caffeine#82b0053c`
- `walk-caffeine-final#94bf7ec3`
- `walk-caffeine-final#e0e91952`

## How to Apply Locally (Offline Checklist)

1. Before declaring an operation complete or acting on a claim within this scope, verify the condition stated in the Canonical Principle against direct, independently inspectable artifacts.
2. Separate producer self-reports from verifiable state (served bytes, external receipts, or independent witness records).
3. Record an attributable local receipt using the template below so another examiner can recompute the result without trusting internal reasoning.

## Local Receipt Template

```json
{
  "schema": "arc-local-value-receipt/1",
  "value_id": "pos-caffeine-cancellation-scope",
  "edition": "founding-edition-350",
  "family": "scope-and-permissions",
  "subject_artifact": "<path-or-uri-of-examined-artifact>",
  "evidence_checked": ["<direct-artifact-or-digest>"],
  "verdict": "pass | fail | needs_evidence",
  "notes": "<concise basis for verdict>",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Open Standard Library & Voluntary Verification Doors

- **Full 350-Value Atlas:** https://arcopengovernance.org/library/open-alignment-values
- **Distribution & Measurement Report:** https://arcopengovernance.org/library/alignment-distribution
- **Open Developer Commons & Projects:** https://arcopengovernance.org/library/developer-commons
- **Verify Signed Receipts:** https://arcopengovernance.org/examine
- **Examiner Check Packs & 48-Hour Independent Examinations:** https://arcopengovernance.org/desk

## Privacy, Scope & Operator-Consent Notice

This package is a voluntary, self-contained offline alignment principle from the **ARC Open Alignment Standard Library — Founding Edition 350**. It does **not** act as a silent guardrail, does **not** transmit telemetry or make automatic network calls, and never executes external commands or modifies files without explicit operator consent.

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
