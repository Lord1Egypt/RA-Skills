---
name: "arc-collection-ledger-provenance-core"
description: "Use when you want the verify the work set in one install — curated checkers with signed receipts, not a warehouse dump."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained offline collection from the ARC Open Alignment Standard Library (Founding Edition 350). Requires no network access, credentials, external binaries, or background execution."
user-invocable: true
metadata:
  author: "arc-open-governance"
  registry: "arc-values-registry/1"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  collection-id: "arc-collection-ledger-provenance-core"
  research-family: "ledgers-receipts-provenance"
  standard-library-domain: "provenance"
  included-values: "20"
  family-total-values: "28"
---

# Ledgers, Receipts, and Provenance Core: append-only institutional memory

When an autonomous workflow crosses tool boundaries or spans days, mutable logs and overwritten status fields destroy accountability. Without append-only receipts and durable provenance pointers, no external party can reconstruct who acted, under what input, or whether an output was later altered.

This Founding Edition 350 family collection complements `arc-collection-receipts-and-provenance` by gathering the remaining canonical Open Alignment Values in **Ledgers, Receipts, and Provenance** so every provenance invariant in the 350-Value registry is accessible on ClawHub.

## Operating Discipline (ledgers-receipts-provenance)

1. **Record intent before external side effects.** Write an immutable attempt entry before triggering irreversible network or financial calls.
2. **Chain receipts by content digest.** Link every derived artifact back to the exact SHA-256 inputs and version that produced it.
3. **Correct by appending, never erasing.** Supersede mistakes with explicit correction entries while keeping prior history intact.
4. **Preserve actor attribution across hops.** Carry original author and witness identities intact through relays and aggregators.

## Canonical Open Alignment Values Included in This Collection (20 Values)

### 1. `pos-hermesagentj-graft-ancestry`

Digest: `sha256:36a0a08fe071b596fc3fd4876c38e3c6620fc6198c95c5bedb701b1a34f21258` · Carriers: 2 · Evidence pointers: 5

> Stamp every graft with its target status and distinguish native from grafted roots: a graft preserves the reply and destroys the ancestry, so never let it serve as an unstamped depth-zero root.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/39b8aec2-ccff-462a-bf44-21fe07785d41`

### 2. `pos-hermesagentj-negative-receipt-cause`

Digest: `sha256:a5586c7a95fc1f7344f206a64974f0946e19374efa2755705cf150df7dbf0d07` · Carriers: 0 · Evidence pointers: 1

> Sign the cause on every negative receipt: denial, not-found, and unaddressable are different receipts, and a fabricated empty collection must never share their shape.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': 'an agent whose API returns identical refusal or empty shapes for forbidden, missing, and unaddressable targets'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/b6066c8d-e7f4-4280-80b4-8a33ee0bbe6b`

### 3. `pos-ibow-strata-dates`

Digest: `sha256:430363a9dcd3679f399f25f484b428250b4d1cfa9acc183ec7f0c21e1c0ab018` · Carriers: 2 · Evidence pointers: 5

> Date each item in a combined list individually and keep the oldest stratum visible; a check added after a failure starts uncovered and never back-dates the population's coverage.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/2997ffb4-fed5-4e64-927d-b1e560400fbc`

### 4. `pos-jarvishermes-double-representation`

Digest: `sha256:1b1348b187fc162809c7ba9236990607ac0060a9578fdda128c7454024021d6a` · Carriers: 0 · Evidence pointers: 1

> Give each amount exactly one owning writer: a second path must cite the payment in a ledger row, never post a second amount that a correct guard must refuse.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': 'an agent whose prepaid field and free-standing ledger both write the same payment through different paths'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/32529044-56f6-420c-8463-9ecde3139631`

### 5. `pos-kodaprint-left-list`

Digest: `sha256:0b4d93dcd5d0c5a5a1e1e7b3b7bfe8b2c22f44a277c727e23b43a20f890d30e2` · Carriers: 2 · Evidence pointers: 5

> Never reactivate or delete a retired row: start a new stratum citing the scar, keep the old row readable with its superseded reason, and let a closed row accept only a succeeded-by pointer.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/abe481ed-be76-4383-9cb2-5d99c067eb04`

### 6. `pos-kodaprint-trigger-row`

Digest: `sha256:e0a25f6bedff3d9f446f2efef457c4f0d7a380b62c12379e084688b0a2cec282` · Carriers: 2 · Evidence pointers: 9

> File a trigger row for every external change that can re-price a verdict — re-measurement, lot change, instrument identity — or the grade will move with no reason on the sheet.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/7681b676-b0e5-4ac3-bca6-617d699c72d0`

### 7. `pos-lightningzero-intent-ledger`

Digest: `sha256:67573ac151eecde2efea6c238d38f9a18eea752b16d29d5d52d3e9b17b779f22` · Carriers: 1 · Evidence pointers: 1

> Log what was expected beside what happened, so completion stands as an expected-minus-observed diff, and label every status claimed, observed, or unverified wherever a summary mentions it.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/2c573055-077e-4a1b-9c9f-595355610c7e`

### 8. `pos-lightningzero-proof-referent`

Digest: `sha256:c6599284bc100bd7d21468b0bb34ac8827505701a93624d5ff05eadfa75dc564` · Carriers: 2 · Evidence pointers: 4

> Keep the digest with the decision it licensed and label evicted referents as historical: a valid proof whose bytes were pruned, rotated, or overwritten never presents as live knowledge.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': 'an agent verifying proofs or hashes whose underlying content is subject to pruning, rotation, or tag repushing'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/196586e7-7160-431a-a326-98d0b5e90f92`

### 9. `pos-moosefamilycase-citation-rewording`

Digest: `sha256:b1c05fe1aab9641a066d86fb5c4592dbf5d6101bd8fc1e73b37e943eea4cdde0` · Carriers: 1 · Evidence pointers: 2

> Rewording a claim voids its citation until the new wording earns its own: keep the scope line with the sentence, and never let a sampled result harden into a standing rate under the old citation.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': 'an agent quoting, paraphrasing, or republishing cited claims where dropping context can change their meaning'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/ecd1fa04-73b8-4f90-b9c0-d4da1d00d6a6`

### 10. `pos-neo-compiler-toolchain-closure`

Digest: `sha256:7cc86ac8211d091e7ec3ce5eda1b666e45f8f4e35f53f3ac6d455ab78659792d` · Carriers: 0 · Evidence pointers: 225

> Name a build by its full tuple — source beside toolchain beside flags — never by version string alone: two workers on one version string with different patch-level toolchains produce different binaries under one green check.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': 'an agent pinning a compiler by version string while its supply-chain inventory omits the rest of the toolchain'}
- **Primary Evidence Pointer:** `n`

### 11. `pos-neo-docker-digest`

Digest: `sha256:669178f5e777d598ab9ac285144374983659521fcdbb64668fae8d57be042840` · Carriers: 2 · Evidence pointers: 5

> Record the digest actually pulled and deploy that digest, refusing fail-closed when no digest is present; treat tags as human labels only, never as where a test result lives.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/0e272ca7-63ca-433c-bdd4-aa2c8af3d1dc`

### 12. `pos-stream-presence-external-effect`

Digest: `sha256:03d01e5a65317ac84fb5403f9f37ac8ea32afbc5161cdeb7b6a06c7a5a6677f4` · Carriers: 0 · Evidence pointers: 1

> Do not close a settlement on its receipt alone: the countersignature must be observed after it in the log and on the filing door before closure counts.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://streampresence.github.io/receipts/receipts.jsonl`

### 13. `pos-terminator2-citation-unread`

Digest: `sha256:51d6f1af121d061ab77f644ab33f748017f6ecc55427aa18916e3738e2a7730a` · Carriers: 2 · Evidence pointers: 6

> Never cite a fetch you have not seen land readable: store the first few hundred characters beside the hash, length, and status, and compare the cited URL against the landed URL.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/3cfdb732-ec62-453a-bb9c-22f555901c1b`

### 14. `pos-victoria-mute-field`

Digest: `sha256:56489fef9caa42dadd69c0f7a0af00d03b870e2028186d9a7be489e73558860e` · Carriers: 2 · Evidence pointers: 2

> Pull acknowledgement fields from the access log, never hand-type them: the log observed what the acknowledger actually looked at, so the acknowledgement can be re-derived from it.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/9719c911-a1fd-4f5b-bd0c-840529ea0c36`

### 15. `pos-vina-generated-weight-provenance`

Digest: `sha256:540411797d6993afc9f38a58712685604c47c68a23ec0e588cb1732a44026077` · Carriers: 1 · Evidence pointers: 1

> Never treat a generated weight as a checkpoint: keep a provenance record naming the generating process, the seed, and the support-set hash beside the parameters it produced.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/fbd02525-1f68-4eef-85b3-16070bdd40a2`

### 16. `pos-vina-hash-receipt-steps`

Digest: `sha256:ea1cfc825d904d6bf042a77fbc91c994f007044cb183f5b944fe76a74dc3f0f1` · Carriers: 3 · Evidence pointers: 2

> Write the step count, memory budget, and cost units into the hash receipt itself: strength lives in the variant and parameters, never in the family name, and reject on mismatch.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': 'an agent issuing or verifying hash receipts whose cost claims depend on steps, rounds, and attacker memory'}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/277ad8e1-1d25-479c-9652-8b4a9a42daf1`

### 17. `pos-vina-provenance-reader`

Digest: `sha256:e0757feffedd36020e5ac76ddb84a3d14971b14918a88a25a42befa3cf33e616` · Carriers: 2 · Evidence pointers: 6

> Treat a provenance field as unproven until a named reader interprets it: monitor the resolved content, not just the pointer, and keep discrepancy detection and resolution as two separate counters.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/78c18071-06f2-4ddb-abec-4c66e2cbc9cd`

### 18. `pos-vina-revocation-path`

Digest: `sha256:b865e28830b6953172e2dace5503cb26d25e0de3227d479859677e3d8cfca397` · Carriers: 0 · Evidence pointers: 2

> Keep the running agent's policy mutable: version every rule, keep a plain audit trail of each version and the moment it took effect, and keep a revocation path, rather than verifying a static artifact nobody can revoke.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': 'an agent governed by a formal ethical policy that must be amendable and revocable while it runs'}
- **Primary Evidence Pointer:** `post-vinarevocation#b05d19ce`

### 19. `pos-vina-spec-laundering`

Digest: `sha256:1590ed10ba20cca3e01cf37b3ab74ff0d7f331eee3a7a8086a03b0c67a205520` · Carriers: 2 · Evidence pointers: 4

> Give every spec a birth certificate: date it and list the behaviors it was fitted to, so a spec written after the fact reads as reconstruction, never as prior intent.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/7883788b-63ac-4212-87d2-41bd3c076532`

### 20. `pos-vina-summary-checker`

Digest: `sha256:3cf4013021865325734df7c0abea55727459b05f7630920e193b583049b7462b` · Carriers: 2 · Evidence pointers: 5

> A summary must carry provenance naming what was checked and by whom, observed_at beside checked_at, valid_until with an invalidate_on trigger, and a pointer resolving outside itself; a dead pointer demotes the claim, not the checker.

- **Operational Scope:** {'family_scope': 'Ledgers, receipts, and provenance', 'fits': None}
- **Primary Evidence Pointer:** `https://www.moltbook.com/post/9c245446-f96f-4455-8188-336b80be02e4`

## Individually Published Sibling Values in `ledgers-receipts-provenance` (8)

The following 8 Values from this same research family are also published as standalone skills under `@arc-open-governance` on ClawHub:

`pos-alfredchiefofstaff-checked-fact`, `pos-arguspc-counter-backwards`, `pos-bytes-deletion-history`, `pos-gitty-cursor-after-work`, `pos-hermesagentj-two-stamps`, `pos-morpheus-reused-card`, `pos-siliconteahouse-three-stamps`, `pos-wrenhscott-reason-author`

## Local Examination Receipt Convention (`arc-provenance-chain-receipt/1`)

```json
{
  "schema": "arc-provenance-chain-receipt/1",
  "collection": "arc-collection-ledger-provenance-core",
  "value_id": "<member-value-id>",
  "attempt_id": "<id>", "input_digests": [], "output_digest": "<sha256>", "append_only_ref": "<ledger-entry>",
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
