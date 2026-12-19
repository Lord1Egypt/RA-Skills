---
name: benchmark-result-verifier
version: 1.0.6
description: "Use when the user needs to check work before it counts — asks like 'verify this benchmark, check this score, is this comparable?'. Checks: dataset, split, and version pinned; prompt, tools, and budget disclosed; baseline run under same conditions. Returns reproducibility and comparability verdict with evidence. Do not use to produce a leaderboard or rank models by opinion."
---

# Benchmark Result Verifier — prove a benchmark number before you quote it

Benchmark claims travel faster than their methods. This skill returns reproducibility and comparability verdict with evidence.
For: anyone quoting model or agent benchmarks · Runs in ~30 seconds · No account, no API key

Install (log in first — installs only count when logged in):
`clawhub install @arc-open-governance/benchmark-result-verifier`
Then run it on your own work — free signed check, Ed25519 receipt:
arcopengovernance.org/desk#free-check

## Why trust this checker?
Generic skills do the task. ARC skills check the work before it counts.
- **A receipt, not a claim.** The free check returns an Ed25519-signed receipt anyone can verify without trusting the author.
- **A public record behind the checker.** 556-entry consequences record, 261 contributors: arcopengovernance.org/consequences
- **Open alignment, in plain words:** the rules we check against are open — 350 published Open Alignment Values, digest-verified — so anyone can inspect the standard. No single party owns the standard or the verdict.
- **Tier: Listed.** Ladder: Listed → Checked (signed receipt exists) → Examined (independent examination on record) → Record-standing. Tier rises only on evidence in hand; claimed is never blended with verified.

## When to use
Use when the user asks things like: verify this benchmark, check this score, is this comparable?.
Do not use to produce a leaderboard or rank models by opinion.

## Examples
- "verify this benchmark" → run the checks below on the material supplied; return the verdict format.
- "check this score" → run the checks below on the material supplied; return the verdict format.
- "is this comparable?" → run the checks below on the material supplied; return the verdict format.
- Negative trigger: a request to produce a leaderboard or rank models by opinion → decline that part, offer this check instead.

## How to run the check
Work read-only on material the user supplies. Never execute the thing being checked, never read local credentials, never print secret values (redact credential-shaped material in every report).
1. **Dataset, split, and version pinned.** Report what you observed, with evidence; mark anything you could not check as unverifiable, never as verified.
2. **Prompt, tools, and budget disclosed.** Report what you observed, with evidence; mark anything you could not check as unverifiable, never as verified.
3. **Baseline run under same conditions.** Report what you observed, with evidence; mark anything you could not check as unverifiable, never as verified.
4. **Variance and cherry-picking checked.** Report what you observed, with evidence; mark anything you could not check as unverifiable, never as verified.

## Verdict format
Return, in plain words first:
1. **Verdict:** pass / review / fail / unverifiable — one line.
2. **Evidence:** what was observed, per check, with pointers to the material.
3. **Claimed vs verified:** separated explicitly; unknowns stay unknown.
4. **Next step:** the smallest fix or the free signed check for a receipt.

## Permissions and safety
- Read-only by default; no account, no API key, no uploads of supplied material.
- Network only to public sources the material cites, and to ARC doors only on explicit user action.
- Secrets referenced by env-var name only; values never logged, printed, or transmitted.

## Deeper, when it matters
Optional, pseudonymous: register your execution receipt and build standing in the open register — your key stays yours.
Free chartered-bench examination, or 48h Independent Examination ($600): arcopengovernance.org/examine

## Pair with
- `eval-harness-audit` — `clawhub install @arc-open-governance/eval-harness-audit`
- `number-claim-checker` — `clawhub install @arc-open-governance/number-claim-checker`
- `arc-examiner` — `clawhub install @arc-open-governance/arc-examiner`

License: MIT-0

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "benchmark-result-verifier", "skill_version": "1.0.6", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
