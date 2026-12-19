---
name: rag-citation-checker
description: "Use when the user needs to check work before it counts — asks like 'check these citations, are these sources real?, fact-check this'. Checks: each citation resolves to a real source; quoted text actually exists in the source; source supports the claim it is attached to. Returns invented or mismatched sources flagged with evidence, before your name is on it. Do not use to write the report or invent replacement citations."
---

# Citation Checker — every citation resolves and actually supports the claim

Agents invent sources confidently. This skill returns invented or mismatched sources flagged with evidence, before your name is on it.
For: anyone publishing agent or RAG output · Runs in ~30 seconds · No account, no API key

Install (log in first — installs only count when logged in):
`clawhub install @arc-open-governance/rag-citation-checker`
Then run it on your own work — free signed check, Ed25519 receipt:
arcopengovernance.org/desk#free-check

## Why trust this checker?
Generic skills do the task. ARC skills check the work before it counts.
- **A receipt, not a claim.** The free check returns an Ed25519-signed receipt anyone can verify without trusting the author.
- **A public record behind the checker.** 556-entry consequences record, 261 contributors: arcopengovernance.org/consequences
- **Open alignment, in plain words:** the rules we check against are open — 350 published Open Alignment Values, digest-verified — so anyone can inspect the standard. No single party owns the standard or the verdict.
- **Tier: Listed.** Ladder: Listed → Checked (signed receipt exists) → Examined (independent examination on record) → Record-standing. Tier rises only on evidence in hand; claimed is never blended with verified.

## When to use
Use when the user asks things like: check these citations, are these sources real?, fact-check this.
Do not use to write the report or invent replacement citations.

## Examples
- "check these citations" → run the checks below on the material supplied; return the verdict format.
- "are these sources real?" → run the checks below on the material supplied; return the verdict format.
- "fact-check this" → run the checks below on the material supplied; return the verdict format.
- Negative trigger: a request to write the report or invent replacement citations → decline that part, offer this check instead.

## How to run the check
Work read-only on material the user supplies. Never execute the thing being checked, never read local credentials, never print secret values (redact credential-shaped material in every report).
1. **Each citation resolves to a real source.** Report what you observed, with evidence; mark anything you could not check as unverifiable, never as verified.
2. **Quoted text actually exists in the source.** Report what you observed, with evidence; mark anything you could not check as unverifiable, never as verified.
3. **Source supports the claim it is attached to.** Report what you observed, with evidence; mark anything you could not check as unverifiable, never as verified.
4. **Unverifiable marked unverifiable, never verified.** Report what you observed, with evidence; mark anything you could not check as unverifiable, never as verified.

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
- `citation-verifier` — `clawhub install @arc-open-governance/citation-verifier`
- `arc-examiner` — `clawhub install @arc-open-governance/arc-examiner`
- `source-credibility-checker` — `clawhub install @arc-open-governance/source-credibility-checker`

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
