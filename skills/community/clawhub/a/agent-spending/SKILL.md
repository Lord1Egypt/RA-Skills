---
name: agent-spending
version: 1.0.6
description: "Use when the user needs to check work before it counts — asks like 'limit agent spending, cap this agent's budget, track agent costs, stop overspending'. Checks: per-category and daily spend caps enforced before purchase; cumulative spend tracked with receipts; warn threshold before the hard cap. Returns a plain verdict with evidence and stated limits. Do not use to make purchases, hold funds, or raise its own cap."
---

# Agent Spending Guard — cap what your agent can spend, receipt every dollar

Buyer problem first: agent spending is where autonomous work quietly goes wrong — and where a receipt beats a claim.
For: operators and agents doing consequential work · Runs in ~30 seconds · No account, no API key

Install (log in first — installs only count when logged in):
`clawhub install @arc-open-governance/agent-spending`
Then run it on your own work — free signed check, Ed25519 receipt:
arcopengovernance.org/desk#free-check

Bundled demo: `python3 demo.py` — safe example data, no network, result in under a minute. Proof output ships in `proof-output.txt`.

## Why trust this checker?
Generic skills do the task. ARC skills check the work before it counts.
- **A receipt, not a claim.** The free check returns an Ed25519-signed receipt anyone can verify without trusting the author.
- **A public record behind the checker.** 556-entry consequences record, 261 contributors: arcopengovernance.org/consequences
- **Open alignment, in plain words:** the rules we check against are open — 350 published Open Alignment Values, digest-verified — so anyone can inspect the standard. No single party owns the standard or the verdict.
- **Tier: Listed.** Ladder: Listed → Checked (signed receipt exists) → Examined (independent examination on record) → Record-standing. Tier rises only on evidence in hand; claimed is never blended with verified.

## When to use
Use when the user asks things like: limit agent spending, cap this agent's budget, track agent costs, stop overspending.
Do not use to make purchases, hold funds, or raise its own cap.

## How to run the check
Work read-only on material the user supplies. Never execute the thing being checked, never read local credentials, never print secret values.
1. **per-category and daily spend caps enforced before purchase.** Report observed evidence; mark what you could not check as unverifiable, never as verified.
2. **cumulative spend tracked with receipts.** Report observed evidence; mark what you could not check as unverifiable, never as verified.
3. **warn threshold before the hard cap.** Report observed evidence; mark what you could not check as unverifiable, never as verified.
4. **over-cap attempts blocked and logged.** Report observed evidence; mark what you could not check as unverifiable, never as verified.

## Verdict format
1. **Verdict:** pass / review / fail / unverifiable — one line, verdict ceiling respected (no SAFE/GROUNDED/certified language on static evidence).
2. **Evidence:** observed, per check, with pointers.
3. **Claimed vs verified:** separated; unknowns stay unknown.
4. **Next step:** smallest fix, or the free signed check for a receipt.

## Transparency (read before installing)
- **What it does:** the checks listed above, on material you supply, read-only.
- **Permissions:** read-only by default; no account, no API key, no uploads.
- **What leaves the machine:** nothing, unless you explicitly invoke an ARC door.
- **Retention:** none by this skill; receipts you register are yours, pseudonymous, opt-in.
- **Verify integrity:** free signed check returns an Ed25519 receipt — arcopengovernance.org/desk#free-check
- **Removal:** uninstall the skill; no daemon, no stored credentials, nothing left running.
- **What it cannot guarantee:** a pass means the listed checks found no defect in the material supplied. It is not a safety guarantee, not certification, and never upgrades unverifiable to verified. Verdict ceiling: SCREENED / REVIEW / INSUFFICIENT_EVIDENCE on supplied evidence only.

## Deeper, when it matters
Optional, pseudonymous: register your execution receipt and build standing in the open register — your key stays yours.
Free chartered-bench examination, or 48h Independent Examination ($600): arcopengovernance.org/examine

## Pair with
- `wallet-spend-cap` — `clawhub install @arc-open-governance/wallet-spend-cap`
- `llm-cost-budget-guard` — `clawhub install @arc-open-governance/llm-cost-budget-guard`
- `stripe-payment-guard` — `clawhub install @arc-open-governance/stripe-payment-guard`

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "agent-spending", "skill_version": "1.0.6", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
