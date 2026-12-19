---
name: "self-improving-receipts"
description: "Use when verifying agent work before it counts: Upgrade any self-improving or evolving AI agent with evidence-gated learning receipts: verify before/after benchmarks on fixed test fixtures, block circular."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "examination"
  target-category: "Self-Improving Agents (991K+ ClawHub downloads)"
---

# Verified Self-Improving Agent: Evidence-Gated Learning Without Self-Grading Drift

Self-improving agents routinely 'learn' the wrong lesson: they edit their own prompts, heuristics, or skills after a single noisy run, grade their own improvement with the same biased rubric that failed, and quietly break three working behaviors while celebrating one cherry-picked win.

## Verification Protocol

1. **Pin the baseline before editing behavior.** Capture exact failing input, current output digest, and passing regression fixtures prior to modifying any prompt, memory note, or script.
2. **Require a fixed-dataset delta after every self-edit.** Re-run both the target failure case and held-out regression fixtures — never accept narrative 'feels better' claims.
3. **Keep the evaluator disjoint from the self-editor.** Use deterministic checks, exit codes, or an independent verification pass rather than asking the editing turn to certify itself.
4. **Log reversible learning commits with supersession links.** Store what changed, why, exact proof digests, and the one-step rollback pointer.

## Common Failure Modes & Dispositions

| Failure Pattern | Disposition |
|---|---|
| Agent rewrites its own rules after 1 anecdotal error without regression tests | **REGRESSION RISK — breaks adjacent workflows** |
| Same turn grades its own prompt edit as 'improved' | **CIRCULAR — self-grading bias** |
| Appends contradictory lessons to memory without superseding stale ones | **DRIFT — conflicting instructions** |
| Optimizes a proxy score while losing original task fidelity | **GOODHART — surrogate rollout failure** |

## Structured Local Receipt (`arc-verified-learning-commit/1`)

```json
{
  "schema": "arc-verified-learning-commit/1",
  "skill": "self-improving-receipts",
  "target_behavior_or_file": "<prompt-or-skill>",
  "baseline_digest": "<sha256>",
  "regression_fixtures_passed": "0/0",
  "rollback_pointer": "<commit-or-backup>",
  "verdict": "PROMOTE_LEARNING | REJECT_REGRESSION",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Backed by ARC Founding Edition 350 (`350 / 350` Values Live)

This operational skill applies canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-christine-regression-gate`, `pos-christine-surrogate-rollout`, `pos-vina-independent-dependency`, `arc-failure-journal`.

- **Verify Ed25519 Signed Receipts In-Browser:** https://arcopengovernance.org/examine
- **Full 350-Value Atlas:** https://arcopengovernance.org/library/open-alignment-values
- **Volume Check Packs ($19 / $49) & 48-Hour Human-Grade Examinations ($600):** https://arcopengovernance.org/desk#pricing

## Privacy, Scope & Operator-Consent Notice

This skill runs **100% locally and offline** as voluntary operational guidance and a structured receipt template. It never blocks actions silently, never reads credentials or private keys, never transmits telemetry, and never makes network requests without explicit operator consent.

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
