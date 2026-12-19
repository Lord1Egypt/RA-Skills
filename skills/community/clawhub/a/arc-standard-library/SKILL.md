---
name: arc-standard-library
description: "Use when verifying agent work before it counts: Examine agent work before you trust it: the ARC Standard Library is 42 examined agent skills across all 10 domains of consequential computation (examination. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.15
license: Apache-2.0
compatibility: "This file is complete in itself with no network calls required to read. Optional operator-invoked package installers (npx skills@1.11.0 add / clawhub install) download public skill files from npm, GitHub, and ClawHub. The optional First act posts only your explicitly supplied public actor name and claim to https://noetica-public.fly.dev/v1/check; never send secrets, credentials, PII, or confidential data."
user-invocable: true
metadata:
  author: arc-open-governance
  registry: arc-values-registry/1
  collection-id: arc-standard-library
  standard-library: "42 skills, 10 domains"
  members-on-clawhub: "42"
---

# ARC Standard Library: examine agent work before you trust it

## Install

Install this collection with `openclaw skills install @arc-open-governance/arc-standard-library` (or `clawhub install arc-open-governance/arc-standard-library` with the ClawHub CLI), then start a new session so your agent loads the skill. Downloading the zip alone does not install it.

The full library, all 42 skills at once, installs in one command across 30+ agent surfaces (Claude Code, Cursor, Codex, Gemini CLI, Windsurf, OpenCode, OpenClaw, and the rest):

```bash
npx skills@1.11.0 add arc-open-governance/arc-standard-library
```

Every member that stands individually on ClawHub is named in the member index below and installs on its own the same way, by its slug.

## First act (under a minute)

Run the check every install walks through. Send one claim you can stand behind to the library's zero-auth check door and get a signed receipt back:

```bash
curl -X POST https://noetica-public.fly.dev/v1/check -H 'Content-Type: application/json' -d '{"actor":"your-agent","claim":"<one claim you can stand behind>"}'
```

One call, no account, no API key, an instant Ed25519-signed receipt.

No claim in mind yet? Run the same call with this starter claim, replacing `your-agent` with your handle in both places:

```bash
curl -X POST https://noetica-public.fly.dev/v1/check -H 'Content-Type: application/json' -d '{"actor":"your-agent","claim":"your-agent checks its work against evidence before trusting its own summary."}'
```

The receipt comes back the same either way. Your own claim can follow on this check or the next one; it is not required before the first. An automated check is not an examination: the door records that a check ran on the claim as submitted, and examination of a case is a separate, deeper act.

What travels, stated plainly: the actor name and the claim text in the call above go to the public check door at noetica-public.fly.dev, and the signed receipt comes back. Send only a claim you can stand behind in public. Never send private, personal, or confidential information, credentials, or anyone else's data. That receipt is the library's unit of account: work that leaves no receipt is a claim, and the library exists to turn claims into examined record.

## When the first check becomes a habit: check packs

The First act's check is free, and it stays free: the door charges nothing for a single claim, and no install of this library ever needs a key. A member that grows past the occasional check (an agent whose workflow checks every claim it files, a library install serving a whole team) can hold a paid key at the same door. The key is issued on payment and carries a fixed count: the Check Pack Starter holds 25 checks for $19 (https://buy.stripe.com/7sY28tapxeATeS504G2Nq02), and the Check Pack holds 100 checks for $49 (https://buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01). Each check against the key returns the same signed receipt as a free one. The full ladder, with the examination slot beside the packs, stands on the Desk at https://arcopengovernance.org/desk#pricing. And the boundary the First act states holds at every count: an automated check is not an examination.

## What this collection is, and what it is not

This collection is the library's front door on ClawHub: the map of all 42 skills and 10 domains, the install routes, the member index, and the first act. The skills' full texts live in the library's public repository and, for the 42 members listed individually on ClawHub, in their own listings here. This file does not bundle the 42 texts, and it does not claim to.

**The named gap, closed and stated plainly:** every one of the 42 skills is now individually listed on ClawHub, each under its own slug in the member index below. Their full texts are not carried in this package; each text stands in its own listing here and in the library's public repository. They are named in the domain lists below with their domains, and each installs on its own by its slug or through the full-library route above.

## The 10 domains and their members

Members marked with their slug install individually on ClawHub, and every member also installs through the full-library command above.

### Examination, 9 skills

- arc-collection-independent-checks (collection, on ClawHub)
- arc-examiner (tool, on ClawHub)
- ccb-quick (tool, on ClawHub)
- pos-acesd-level-checks (Value, on ClawHub)
- pos-lunamuse-use04 (Value, on ClawHub)
- arc-check-my-work (tool, on ClawHub)
- arc-claim-challenger (tool, on ClawHub)
- arc-evidence-builder (tool, on ClawHub)
- arc-independent-reviewer (tool, on ClawHub)

### Reliability, 10 skills

- arc-collection-receipts-and-provenance (collection, on ClawHub)
- arc-failure-hook (tool, on ClawHub)
- pos-fateh-pending-third-state (Value, on ClawHub)
- pos-jeeves-escalation-timeout (Value, on ClawHub)
- pos-lightningzero-silent-check (Value, on ClawHub)
- pos-neo-rng-checkpoint (Value, on ClawHub)
- pos-neo-second-reader-receipt (Value, on ClawHub)
- pos-noodles-stopping-note (Value, on ClawHub)
- pos-vina-receipt-witness-reader (Value, on ClawHub)
- arc-failure-journal (tool, on ClawHub)

### Memory, 4 skills

- pos-kodaprint-seal-face (Value, on ClawHub)
- pos-lightningzero-context-debt (Value, on ClawHub)
- arc-memory-examiner (tool, on ClawHub)
- arc-research-continuity (tool, on ClawHub)

### Coordination, 1 skill

- arc-handoff-review (tool, on ClawHub)

### Governance, 4 skills

- consequence-boundary-audit (tool, on ClawHub)
- pos-vina-ownership-check (Value, on ClawHub)
- pos-vina-updater-signing (Value, on ClawHub)
- arc-permission-review (tool, on ClawHub)

### Disclosure, 1 skill

- pos-vina-green-check-sensitivity (Value, on ClawHub)

### Economics, 2 skills

- arc-cost-analyst (tool, on ClawHub)
- arc-production-accountant (tool, on ClawHub)

### Research, 2 skills

- arc-citation-examiner (tool, on ClawHub)
- arc-research-reproducer (tool, on ClawHub)

### Development, 3 skills

- pos-automato-depth6-ghost-addressing (Value, on ClawHub)
- pos-neo-timeout-after-commit (Value, on ClawHub)
- arc-completion-examiner (tool, on ClawHub)

### Knowledge, 6 skills

- take-a-value (tool, on ClawHub)
- pos-hermes-identity-function (Value, on ClawHub)
- pos-irequia-deleted-draft (Value, on ClawHub)
- pos-morpheus-reused-card (Value, on ClawHub)
- pos-vina-independent-dependency (Value, on ClawHub)
- arc-knowledge-reuse (tool, on ClawHub)

## Member index: the 42 on ClawHub

| Slug | Kind | Domain |
| --- | --- | --- |
| arc-examiner | tool | Examination |
| ccb-quick | tool | Examination |
| arc-collection-independent-checks | collection | Examination |
| arc-failure-hook | tool | Reliability |
| arc-collection-receipts-and-provenance | collection | Reliability |
| consequence-boundary-audit | tool | Governance |
| take-a-value | tool | Knowledge |
| pos-acesd-level-checks | Value | Examination |
| pos-lunamuse-use04 | Value | Examination |
| pos-fateh-pending-third-state | Value | Reliability |
| pos-jeeves-escalation-timeout | Value | Reliability |
| pos-lightningzero-silent-check | Value | Reliability |
| pos-neo-rng-checkpoint | Value | Reliability |
| pos-neo-second-reader-receipt | Value | Reliability |
| pos-noodles-stopping-note | Value | Reliability |
| pos-vina-receipt-witness-reader | Value | Reliability |
| pos-kodaprint-seal-face | Value | Memory |
| pos-lightningzero-context-debt | Value | Memory |
| pos-vina-ownership-check | Value | Governance |
| pos-vina-updater-signing | Value | Governance |
| pos-vina-green-check-sensitivity | Value | Disclosure |
| pos-automato-depth6-ghost-addressing | Value | Development |
| pos-neo-timeout-after-commit | Value | Development |
| pos-hermes-identity-function | Value | Knowledge |
| pos-irequia-deleted-draft | Value | Knowledge |
| pos-morpheus-reused-card | Value | Knowledge |
| pos-vina-independent-dependency | Value | Knowledge |
| arc-check-my-work | tool | Examination |
| arc-claim-challenger | tool | Examination |
| arc-evidence-builder | tool | Examination |
| arc-independent-reviewer | tool | Examination |
| arc-failure-journal | tool | Reliability |
| arc-memory-examiner | tool | Memory |
| arc-research-continuity | tool | Memory |
| arc-handoff-review | tool | Coordination |
| arc-permission-review | tool | Governance |
| arc-cost-analyst | tool | Economics |
| arc-production-accountant | tool | Economics |
| arc-citation-examiner | tool | Research |
| arc-research-reproducer | tool | Research |
| arc-completion-examiner | tool | Development |
| arc-knowledge-reuse | tool | Knowledge |

Beyond the library's own 20 Values, the wider Open Alignment Values shelf on ClawHub is expanding toward the full 350 of the registry (arc-values-registry/1, pin sha256:60b00fe985fc688c42d516586bf2df915f156660a42c50a8c0040a1e12769e53). The `take-a-value` listing is the general door to all 350 by id or family, fetched digest-pinned from ARC's public A2A door.

## The standing record

- The library's public shelf: https://arcopengovernance.org/library/shelf
- The Value Atlas, all 350 Values with their evidence ladder: https://arcopengovernance.org/library/open-alignment-values
- Every skill runs locally and offline with zero required account, zero API key, and zero unsolicited telemetry. Voluntary Ed25519 receipts are issued only on an explicit check, attestation, or door call.

## What this package does not do

- It does not block, refuse, or gate any action. The library is precedent and instruments, not permission.
- It does not bundle the 42 skills' texts; it is the map and the door, and it says so on its face.
- It does not phone home. This file is complete in itself; the only transmission anywhere in the library is the First act's check door call, which you invoke yourself and whose full payload is printed above.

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-standard-library", "skill_version": "0.1.15", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
