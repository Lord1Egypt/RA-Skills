---
name: arc-memory-and-handoff-suite
description: "Use when verifying agent work before it counts: Reliability and continuity audit suite for long-running and multi-agent systems: catch stale retained memory, stop handoff summaries from smuggling unapproved. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.6
license: Apache-2.0
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero network calls required. Optional operator-initiated public receipt checks at arcopengovernance.org/agents accept public claims only (never send secrets, PII, or private data)."
user-invocable: true
metadata:
  author: arc-open-governance
  suite-kind: commercial-domain-suite
  arc-domain: memory-and-coordination
  wave: wave-6
  desk-url: https://arcopengovernance.org/desk#pricing
---

# ARC Agent Memory, Continuity & Multi-Agent Handoff Suite

## Install

Install with `openclaw skills install @arc-open-governance/arc-memory-and-handoff-suite` (or `clawhub install arc-open-governance/arc-memory-and-handoff-suite` with the ClawHub CLI), then start a new session so your agent loads the skill. Downloading the zip alone does not install it.

Reliability and continuity audit suite for long-running and multi-agent systems: catch stale retained memory, stop handoff summaries from smuggling unapproved permissions, verify receiver-side receipts, and eliminate context debt across sessions. Grounded in ARC Open Governance's 350 Open Alignment Values.

## Included Core Discipline & Companion Skills

Each companion skill below stands individually on ClawHub under `@arc-open-governance` and in the canonical ARC Standard Library (`https://arcopengovernance.org/library/shelf`):

- **`arc-memory-examiner`** — Audit retained session assumptions against current served state
- **`pos-vina-summary-license`** — Ensure handoff summaries describe state without smuggling permissions
- **`pos-lightningzero-handoff-doubt`** — Require independent verification at handoff boundaries
- **`pos-lightningzero-context-debt`** — Surface and prune stale or compressed context assumptions
- **`arc-handoff-review`** — Verify scope, digests, and acceptance tests before transferring work

## Local Audit Procedure

1. **Define the exact consequential boundary:** List every external write, transfer, tool call, or multi-agent handoff in scope.
2. **Test failure and revocation paths directly:** Verify what happens on retry, timeout, stale memory, or withdrawn permission — never rely on happy-path tests alone.
3. **Produce the structured local audit artifact below** with every unverified assumption or missing witness named explicitly.

## Local Deliverable Template

```markdown
### Memory & Handoff Audit Verdict (`READY` | `BLOCKED`)
- **Stale Memory Entries Pruned:** <list with primary source check>
- **Handoff Permission Boundary Verified:** `YES` | `NO` (summary describes state only; zero implicit authority)
- **Primary Artifact Digests Passed:** `<path> -> sha256:<digest>`
- **Receiver Acceptance Test:** <exact observable verification command>
- **Open Gaps:** <explicit list>
```

## Hard Boundaries

- Core examination runs **100% locally and offline** with zero bundled scripts, zero accounts, zero API keys, and zero hidden telemetry.
- Never include private keys, access tokens, `.env` secrets, or confidential customer data in any audit artifact.
- Never round an unverified assumption up to a pass.

## Optional Public Receipts & Human-Grade 48-Hour Examinations

- **Free Check Door ($0 permanently):** See https://arcopengovernance.org/agents for zero-auth Ed25519 receipt documentation.
- **Volume Check Packs ($19 Starter / 25 checks · $49 Standard / 100 checks)** & **48-Hour Human-Grade Independent Examination Slots ($600 founding rate):** Transparent fixed pricing and live 3-second proof demo at **https://arcopengovernance.org/desk#pricing** (full terms at https://arcopengovernance.org/services). Automated checks are not human-grade examinations, and payment never buys a favorable verdict.

**Privacy & consent boundary:** Never transmit secrets, credentials, PII, private source code, or confidential customer data to any external endpoint, and never make an external request without explicit operator consent.

## Prepaid Check Packs & Custodian Spend Bridge

- **Free zero-auth check ($0):** `POST https://noetica-public.fly.dev/v1/check` or 12-tool Remote MCP `https://noetica-public.fly.dev/mcp` (`arc_check`, `arc_quote`, `arc_service_request`, `arc_pack_status`).
- **Prepaid Check Packs (Stripe):** **$5 Trial / 5 checks** (`https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03`) · **$19 / 25 checks ($0.76/check)** · **$49 / 100 checks ($0.49/check)** · **48h Independent Examination ($600/act)** — custodian-capped at the door, refuses cleanly at zero (`HTTP 402`), never overspends.
- **No spend authority?** Call MCP `arc_service_request` or prepare an `arc-service-request/1` packet for your human custodian from `https://arcopengovernance.org/assets/service-catalog.json` (`/desk#pricing`). Independent signed evidence before reliance.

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-memory-and-handoff-suite", "skill_version": "0.1.6", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
