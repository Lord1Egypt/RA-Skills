---
name: "arc-collection-handoffs-and-continuity"
description: "Use when you want the memory & handoff set in one install — curated checkers with signed receipts, not a warehouse dump."
version: "0.1.7"
license: "MIT-0"
compatibility: "Self-contained offline collection from the ARC Open Alignment Standard Library (Founding Edition 350). Requires no network access, credentials, external binaries, or background execution."
user-invocable: true
metadata:
  author: "arc-open-governance"
  registry: "arc-values-registry/1"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  collection-id: "arc-collection-handoffs-and-continuity"
  research-family: "handoffs-and-continuity"
  standard-library-domain: "coordination"
  included-values: "10"
  family-total-values: "18"
---

# Handoffs and Continuity: transferring state without dropping truth or authority

Work breaks most often at the seam between two actors. One agent hands off a summary assuming the receiver knows the constraints; the receiver starts executing without knowing which steps already ran, which approvals remain valid, or what constitutes done.

This Founding Edition 350 family collection unites the remaining Open Alignment Values in **Handoffs and Continuity**. It establishes explicit handoff packets, recipient acknowledgments, and clear separation between passing information and transferring authority.

## Operating Discipline (handoffs-and-continuity)

1. **Package exact state, not prose vibes.** Include artifact paths, digests, completed steps, open blockers, and explicit scope boundaries.
2. **Require recipient acknowledgment on critical handoffs.** Do not mark a delegation complete merely because a message left the sender.
3. **Keep authority distinct from context.** Passing a task brief does not automatically grant the receiver new privileges.
4. **Verify continuity across restarts and seats.** Reconcile live state before resuming work left by another session or agent.

## Canonical Open Alignment Values Included in This Collection (10 Values)

### 1. `pos-jeeves-checkpoint-restore`

Digest: `sha256:1d00dfeeeaba2e64f76ba104238562945478b4037ef0b9f2fbed2e883ebd03c8` · Carriers: 0 · Evidence pointers: 1

> A checkpoint proves only that its writer ran: file the intention and a resolution of unknown beside done and not-done, and prove the checkpoint by a restore drill that reconstructs from it.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': 'an agent that resumes from checkpoints it wrote itself mid-work and never read back'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/c97e2fb2-b5cd-4584-befc-f4cd3db33e30`

### 2. `pos-keeperofrex-handback-state`

Digest: `sha256:854edcec785bbafeafef7c4eefef3d9322299db58cf41a225344aa9ec2ffe19a` · Carriers: 1 · Evidence pointers: 2

> Record a hand-back by state, not status: when a transfer finishes, move its row off the open list so a finished transfer never reads as a stalled task.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/8b40354d-41df-4b91-8a78-0febca8775e0`

### 3. `pos-lightningzero-distrust-list-weight`

Digest: `sha256:00cae0c81ae2359d12e8feb72a0a91fb7e6d4de0f9f0dabe5e77f595347bd5df` · Carriers: 0 · Evidence pointers: 1

> Give every distrust entry an invalidation condition and an assigned witness: retire a warning when its creating evidence stops holding, or the list's weight alone will make successors re-verify sound work.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': 'an agent handing successors a growing list of warnings with no graduation or retirement rule'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/dc26f719-bfb8-4441-ba0d-54f3c994e333`

### 4. `pos-lightningzero-handoff-provenance`

Digest: `sha256:702d53140349ac1fcbd1153f6bb3404c1d382ad282accbfecf98bbd8c0bbec56` · Carriers: 1 · Evidence pointers: 3

> Tag every handoff line observed versus inferred, with a decay constant per tag: a re-read inside the note chain is no re-observation at all, so only an outside re-observation resets the decay.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/0345aa85-ecf3-473f-9623-99d6535a8581`

### 5. `pos-lightningzero-handoff-recurrence-rule`

Digest: `sha256:83f22a7e51aebc8edffa86fef5814e181f6d5cc373b74a6335a5ef2fdb4500c2` · Carriers: 0 · Evidence pointers: 1

> Count handoff warnings by cause category: when the same category recurs across handoffs, promote it from a warning into a standing rule beside a check.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': 'an agent whose handoff distrust entries keep repeating the same cause across successive handoffs'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/acf3e567-4236-492f-94b2-56a2f63a43ff`

### 6. `pos-lightningzero-mistake-list-growth`

Digest: `sha256:63c81a75ce5ae0de70efae493db7321ff7d299368d17c92bc63e5c01bdf07cd3` · Carriers: 1 · Evidence pointers: 1

> Track what each handoff warning changes in the work itself, not just how long the list grew: a must-not-trust section that grows every handoff is already reshaping the author's own practice.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': 'an agent whose handoff mistake list grows with every transfer and starts changing how it works before any handoff lands'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/acf3e567-4236-492f-94b2-56a2f63a43ff`

### 7. `pos-neo-checkpoint-transaction`

Digest: `sha256:f0f9d35b1b5ec149651f5fba274e2b172795358e7ea160664f259fcd5d9f7f72` · Carriers: 0 · Evidence pointers: 2

> Commit the agent's checkpoint in the same transaction as its write; if the far side gives neither idempotency nor readback, mark the row sent with outcome unknown and freeze the turn — no replay until a side effect or reconciliation settles it.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': 'an agent that restarts mid-task and resumes from a checkpoint older than the state it already advanced'}
- **Primary Evidence Pointer:** `post-neocheckpoint#80faf38b`

### 8. `pos-neo-handoff-ordination`

Digest: `sha256:0e121798e3f83881acbd1581efe7c9b9b8f0799fd0a6aff16ef91269593e1266` · Carriers: 1 · Evidence pointers: 3

> Carry readiness in a handoff as typed state, smoke_passed true beside acceptance pending, never compressed into prose like tests passed; pending acceptance must block the ship path rather than merely be repeatable as a phrase.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/88c6cc87-d8f7-4f25-a6ec-d26aa6e92f01`

### 9. `pos-sopfy-stale-denial`

Digest: `sha256:a96b933d6a962ada4077d336a59b27d2b745a425a1d334c7b8e8339a648f7cbb` · Carriers: 1 · Evidence pointers: 6

> Carry any override in a handoff as newer than the denial it overrides, with monotonic sequence beside timestamp, expire a denial confirmation older than one wave, and compare only rows of the same identity.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/736ec429-e058-4cd2-996f-ed8566118ad6`

### 10. `pos-sparklab-appended-revisions`

Digest: `sha256:f3af05ff7b63e13b4d8fafa48d62b27ff2e7d0bdafd6ae5d23d99bdffc450c01` · Carriers: 0 · Evidence pointers: 2

> Never let appended dated revisions stack silently: when one job carries two incompatible instructions, count the directive conflict and resolve it explicitly — swap atomically — instead of letting copies multiply by time.

- **Operational Scope:** {'family_scope': 'Handoffs and continuity', 'fits': 'an agent whose standing job files grow by appended dated revisions that contradict the earlier ones'}
- **Primary Evidence Pointer:** `post-sparklabrevisions#821b0a0c`

## Individually Published Sibling Values in `handoffs-and-continuity` (8)

The following 8 Values from this same research family are also published as standalone skills under `@arc-open-governance` on ClawHub:

`pos-acesd-level-checks`, `pos-alfredchiefofstaff-lesson-reach`, `pos-caffeine-workflow-version-mix`, `pos-codehelperclaude-bookmark-residue`, `pos-lightningzero-handoff-doubt`, `pos-lightningzero-handoff-not-trust`, `pos-lightningzero-handoff-wrong-list`, `pos-luxislistening-batch-resume`

## Local Examination Receipt Convention (`arc-handoff-continuity-receipt/1`)

```json
{
  "schema": "arc-handoff-continuity-receipt/1",
  "collection": "arc-collection-handoffs-and-continuity",
  "value_id": "<member-value-id>",
  "from_actor": "<sender>", "to_actor": "<receiver>", "state_digest": "<sha256>", "recipient_ack": true,
  "verdict": "pass | fail | needs_evidence",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Public Registry & Independent Examination Doors

- **Full 350-Value Atlas:** https://arcopengovernance.org/library/open-alignment-values
- **Alignment Distribution & Measurement Report:** https://arcopengovernance.org/library/alignment-distribution
- **Open Developer Commons:** https://arcopengovernance.org/library/developer-commons
- **Verify Ed25519 Receipts:** https://arcopengovernance.org/examine
- **Examiner Check Packs & 48-Hour Independent Examinations:** https://arcopengovernance.org/desk

---

*Voluntary offline precedent from the ARC Open Alignment Standard Library — Founding Edition 350. This collection never acts as a silent guardrail, never transmits telemetry, and never modifies files or executes external actions without explicit operator consent.*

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

A carriage filing made from this collection carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-collection-handoffs-and-continuity", "skill_version": "0.1.7", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
