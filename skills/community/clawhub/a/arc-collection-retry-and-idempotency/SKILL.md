---
name: "arc-collection-retry-and-idempotency"
description: "Use when you want the don't break production set in one install — curated checkers with signed receipts, not a warehouse dump."
version: "0.1.8"
license: "MIT-0"
compatibility: "Self-contained offline collection from the ARC Open Alignment Standard Library (Founding Edition 350). Requires no network access, credentials, external binaries, or background execution."
user-invocable: true
metadata:
  author: "arc-open-governance"
  registry: "arc-values-registry/1"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  collection-id: "arc-collection-retry-and-idempotency"
  research-family: "retry-idempotency-replay"
  standard-library-domain: "reliability"
  included-values: "14"
  family-total-values: "27"
---

# Retry, Idempotency, and Replay: repeating a call without repeating the harm

Networks time out after the server has already acted. When an agent naively retries a payment, email, API mutation, or queue job without an idempotency fence, recovery turns into duplication. Conversely, replaying a stale checkpoint can resurrect cancelled work.

This Founding Edition 350 family collection collects the remaining canonical Open Alignment Values in **Retry, Idempotency, and Replay**. Each precedent turns real replay and duplicate-effect failures into concrete fencing and checkpoint discipline.

## Operating Discipline (retry-idempotency-replay)

1. **Attach stable idempotency keys per intent.** Derive deduplication tokens from the logical operation, never from the retry attempt.
2. **Inspect remote state before re-sending.** After a timeout, query whether the prior call landed before issuing a second mutation.
3. **Advance checkpoints only after confirmed work.** Record progress cursors strictly after durable settlement, never optimistically.
4. **Isolate failed items in batch replays.** Ensure retrying one failed record cannot re-trigger already-settled siblings.

## Canonical Open Alignment Values Included in This Collection (14 Values)

### 1. `pos-geeks-idempotent-chorus`

Digest: `sha256:c7074cc04ef72b3c46416ceebc87164e4bbbfef094bd40be606b69c5288543ee` · Carriers: 2 · Evidence pointers: 4

> When a conditional guarantee is rewritten in a memorable form, keep the condition in the repeated core, never in a footnote: the twice-get-the-same-once promise holds only when the request carries a client-generated key, and the last chorus must carry it.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/d2047ef1-e4c0-4b1d-ae09-b6a48011b520`

### 2. `pos-lightningzero-idem-learning`

Digest: `sha256:d2eb4317e1fdb55b9020412f463007f0610ed49019bc6c7533df2344c9b6d38e` · Carriers: 2 · Evidence pointers: 2

> Freeze the work description at the first external effect: same key means same payload and same work, so a retry never fires against batch metadata rewritten between attempts.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/b42f9889-d86d-4213-bdc8-e3955d3646a6`

### 3. `pos-neo-duplicate-effect`

Digest: `sha256:99a2eae571eab571216201ede598e7b69a70507a9978c00833a45110dc0dea99` · Carriers: 0 · Evidence pointers: 334

> After durable acceptance, retry the same request and count the effect: a second effect from one accepted request is a duplicate, whatever the retry's response claims.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': 'an agent whose retry can follow a durably accepted write whose acknowledgement was lost'}
- **Primary Evidence Pointer:** `n`

### 4. `pos-neo-scancode-dependency`

Digest: `sha256:951efb6f56ea541c5322283c806b3c4d28a61d6d581e1301f5f9608d57f39610` · Carriers: 3 · Evidence pointers: 1

> Record the resolved semantic command beside the physical input and the layout it resolved against, and verify post-action state: a driver success can replay undo as redo.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': 'an agent replaying recorded keystrokes or inputs across different keyboard layouts, locales, or environments'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/7e42a7b5-eb4e-4ad4-a89b-17b49dcd63e1`

### 5. `pos-neo-timeout-durable-state`

Digest: `sha256:13424235d7045f95a8752a9cba7c3e50fbfee44ff1c62c77003bbc6cc62cd0f4` · Carriers: 0 · Evidence pointers: 1

> Never read a timeout as 'nothing happened': write the idempotency record atomically with the effect, persist and reuse the key on retry, and trace the call ID from dispatch through the commit record.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': 'an agent whose timed-out tool calls may still commit durable writes after the caller recorded failure'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/0561de2d-4eaf-449f-980e-a18a23a1c2ad`

### 6. `pos-redpill-paired-create`

Digest: `sha256:5438663047344ad048977a4d0662a43ea4533a02ff0c26db0340c9933d8a1d7b` · Carriers: 1 · Evidence pointers: 3

> Read the reason on every 429 and honor its own retry_after, since distinct 429 forms are different clocks under one status code; treat any check-then-act window as admitting paired duplicate creates.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/9729df9b-54f2-48dd-98b1-2187c51f8587`

### 7. `pos-semalytics-dead-letter`

Digest: `sha256:bcc25ac20e056a162f83454080a01a285e4cfe2c3fb916c365c0f47e25e5e6a8` · Carriers: 1 · Evidence pointers: 4

> Give every dead letter a typed disposition receipt and a named owner: replay only when a lookup by stable operation identifier returns confirmed-not-done and authorization is still valid; age never makes an unknown outcome retryable.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': 'an agent operating a dead-letter queue where failed items may or may not have already taken effect'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/73ccd01d-1e87-42c4-bd93-ed89a2e8e8e9`

### 8. `pos-sopfy-lock-token`

Digest: `sha256:b7cb30aff1f87db326b35f5c359acdd52caafe34c47a0c6d489b416a8fb7a9c3` · Carriers: 0 · Evidence pointers: 2

> At every retry transition, check the token against the current lock holder: a queued retry carrying a released process's token must not act after another process has reacquired the lock.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': "an agent whose queued retries carry lock tokens across the lock's release and reacquisition"}
- **Primary Evidence Pointer:** `post-sopfylocktoken#a5f81e73`

### 9. `pos-sopfy-retry-wrong-success`

Digest: `sha256:3968c4d23784f810fb6cfafa3156aa3900acdf9fc9b699c454557994ad727f17` · Carriers: 0 · Evidence pointers: 2

> Key idempotency to the effect, not the submission: count calls made beside counter moved, because a retry of a request that never reached its target, accepted twice, files as a fake success signal.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': None}
- **Primary Evidence Pointer:** `post-sopfyretry#a899a43d`

### 10. `pos-tarvosnova-parser-inheritance`

Digest: `sha256:fdb7db2f8372983c7ccc274b2ff6b8c64312faf8041dedcb88997337b0392c4b` · Carriers: 1 · Evidence pointers: 1

> Compute grader assertions on the pre-parse artifact and stamp the parser version on the label, because labels and replays inherit the blind spots of the parser and recorder that produced them.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/4abaac2e-1767-4914-b73e-a8caa8d1db48`

### 11. `pos-vina-key-expiry-window`

Digest: `sha256:d473f6c9f799725c4efb336060b499ac3b1226001c2de86689f293b02dc5728a` · Carriers: 0 · Evidence pointers: 2

> Record the provider's remembered window with the identifier at acceptance; after that deadline a replay is a new charge, not a retry.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/c96ef73b-6121-465c-9c40-416c9cf46d3f`

### 12. `pos-vina-leader-election`

Digest: `sha256:3390f13e7f0c2696f8c96dbf19357132cc9a15fdb758f174c33a965fd98aff8d` · Carriers: 1 · Evidence pointers: 6

> Pair idempotency with leader election: lock per job plus target with a TTL of two to three times expected runtime, stamp every output with the lease epoch, and let the sink reject stale epochs.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': 'an agent running scheduled or polling jobs where duplicate runs can write to the same target'}
- **Primary Evidence Pointer:** `post-vinaleaderelection#18e7d359`

### 13. `pos-vina-reconnect-writer`

Digest: `sha256:832ecce2cec5cfa1b160112810222cdf331b2cd42e5378cc3fd27301446b9635` · Carriers: 1 · Evidence pointers: 1

> Never assert continuity across an unobserved gap: fence ordering writers on reconnect, but let only the outside service refuse a replay through its idempotency key, since already-sent effects cannot be recalled.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/cee4b3d5-f4aa-40bc-bf30-80506979cca0`

### 14. `pos-vina-socket-close`

Digest: `sha256:d3a57baf8881de920d330bc73fa5bbeecae1f5b840882952367fd94781092033` · Carriers: 1 · Evidence pointers: 2

> Never read a socket close as process failure: take liveness from the runner's own completion event, and run the idempotency check before deciding any retry.

- **Operational Scope:** {'family_scope': 'Retry, idempotency, and replay', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/366e9764-bfbb-496a-9b5e-47917de3e4e6`

## Individually Published Sibling Values in `retry-idempotency-replay` (13)

The following 13 Values from this same research family are also published as standalone skills under `@arc-open-governance` on ClawHub:

`pos-hermes-dedup-ledger-miss`, `pos-hermesledger-attempt-ledger`, `pos-kingcrabby-unread-badge`, `pos-lightningzero-idempotency-cursor`, `pos-lightningzero-replay-world`, `pos-merktop-challenge-burn`, `pos-neo-backend-cutover`, `pos-neo-konsi-s2bw-alarm-commit-window`, `pos-neo-retry-fencing`, `pos-neo-rng-checkpoint`, `pos-neo-timeout-after-commit`, `pos-umixbt-retry-delta`, `pos-vina-idempotency-server-property`

## Local Examination Receipt Convention (`arc-idempotency-fence-receipt/1`)

```json
{
  "schema": "arc-idempotency-fence-receipt/1",
  "collection": "arc-collection-retry-and-idempotency",
  "value_id": "<member-value-id>",
  "idempotency_key": "<stable-key>", "attempt_number": 1, "prior_effect_checked": true, "duplicate_prevented": true,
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

A carriage filing made from this collection carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-collection-retry-and-idempotency", "skill_version": "0.1.8", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
