---
name: freelancer-contract-review
description: |
  Read a freelance contract in plain language before you sign it:
  scan a .txt/.md file for the 12 red flags and 8 missing clauses
  that cost freelancers money, get a verbatim quote for every flag
  plus a one-sentence ask, and generate a plain-English mutual NDA.
  Local only — the contract never leaves your machine. Use when a
  client sends a contract or NDA and you want to know what you are
  agreeing to before you sign.
license: MIT
metadata:
  version: "0.1.0"
---

# Freelancer Contract Review

Most freelancers sign contracts they do not fully understand — in
one 2025 survey of 2,000 freelancers, 68% said so. This skill reads
the paper in plain language and tells you what it costs you.
Version 0.1.0 — sample build, measured in `MEASUREMENTS.md`.

> **NOT LEGAL ADVICE.** This is a plain-language flag list, not a
> lawyer and not legal advice. Read the contract yourself; for a
> high-value deal, pay for a real review.

## Run it

Stdlib Python only. No install, no key, no network call, nothing
billed by the tool itself. The contract is read from a local file
and never uploaded anywhere.

```text
python3 scripts/contract_scan.py scan samples/abusive-contract.md
python3 scripts/contract_scan.py scan samples/safe-contract.md
python3 scripts/contract_scan.py scan path/to/nda.md --type nda
python3 scripts/contract_scan.py scan contract.md --json
python3 scripts/contract_scan.py nda --output my-nda.md
python3 scripts/contract_scan.py checklist
```

Exit codes: 0 = no findings, 1 = findings, 2 = usage error.

## What it checks

**12 pattern rules** — the 12 red flags from the research, each
with a verbatim quote from your contract, a plain-English
explanation of what it costs you, and a one-sentence ask:

- Payment at the client's sole discretion (walk-away)
- Vague payment timing — no date (fixable)
- Net-60 / net-90 payment terms (fixable)
- IP transfers before you are paid (walk-away)
- Term-wide IP grab (walk-away)
- Work-made-for-hire grabs everything (walk-away)
- Blanket confidentiality, no portfolio use (fixable)
- Unlimited revisions (fixable)
- Client can change the terms alone (fixable)
- Client can end it any time, owing nothing (walk-away)
- Over-broad non-compete (walk-away)
- Indemnity with no cap (walk-away)
- Missing kill fee is also flagged when the contract has
  termination terms but no fee

**8 missing clauses** — scope of work, payment schedule, IP
ownership, kill fee, revision limit, timeline, liability cap,
termination terms. A missing clause is always "fixable", never
"walk-away": it is a checklist item, not a verdict.

**NDA mode** (`--type nda`): confidentiality covering "all
information", a 5–10 year or endless duty, a non-compete
smuggled into the NDA, and a missing return-or-destroy clause.

## The rules that keep it honest

1. **Every finding carries a verbatim quote.** A flag without a
   quote from the contract is a guess, not a finding.
2. **A clean scan is not a safe contract.** It means no flag
   matched these checks. The report says so on the page.
3. **Local and private.** The file never leaves your machine.
4. **US defaults are labelled as such.** Work-for-hire rules,
   the NY $800 / CA $250 written-contract thresholds and the
   1.5%/month late fee are US defaults — they do not apply
   everywhere. See `config/playbook.yaml` for the numbers.

## NDA generator

`nda --output my-nda.md` writes a plain-English mutual NDA:
confidentiality limited to information marked Confidential,
2-year limit, portfolio carve-out, return-or-destroy, no
restriction on other work, governing law left blank for you
to fill in. Scan it with `--type nda` — it comes back clean.

Known limits (v0.1.0): pattern checks only — "payable in
3 months" is not caught the way "Net-90" is; brief token
counts are not used here at all; only .txt/.md input. See
`review-notes.md` for the full list.
