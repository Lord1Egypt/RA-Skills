# Freelancer Contract Review

Read a freelance contract in plain language before you sign it.

```text
python3 scripts/contract_scan.py scan samples/abusive-contract.md
python3 scripts/contract_scan.py scan samples/safe-contract.md
python3 scripts/contract_scan.py nda --output my-nda.md
```

The scanner flags the 12 red flags and 8 missing clauses that cost
freelancers money — sole-discretion payment, Net-90 terms, IP that
transfers before you are paid, term-wide IP grabs, unlimited
revisions, one-sided termination, over-broad non-competes, uncapped
indemnity — and gives you a verbatim quote for every flag plus a
one-sentence ask. Four of the twelve are walk-away clauses unless
rewritten; the rest are fixable with one or two sentences.

## Why this exists

In a 2025 survey of 2,000 freelancers, 68% had accepted a contract
without fully understanding every clause. The two most reported
client problems are being asked to work for free (52%) and not
being paid on time (51%) — the exact outcomes these clauses write
into paper. Meanwhile the agent-skill lane is nearly empty: 30
repos for `agent skill legal contract`, effectively one real entry
at 1,825 stars (verified live via the GitHub API, 2026-11-11).
The serious tools are either $20+/month cloud uploads or
enterprise Word add-ins. This skill is the opposite: local,
private, free, and every flag is quoted.

## What it does

- **Scan** a local `.txt`/`.md` contract — 12 pattern rules + 8
  missing-clause checks; exit 0 clean, 1 findings, 2 usage error.
- **NDA check** (`--type nda`) — broad confidentiality, long
  duties, smuggled non-competes, missing return-or-destroy.
- **Generate** a plain-English mutual NDA (`nda --output`),
  2-year limit, portfolio carve-out, no restriction on other work.
- **Checklist** — print the 12 flags + 8 clauses.

## What it never does

It never uploads your contract anywhere, and it never pretends
to be a lawyer: **not legal advice** appears in the SKILL.md,
the CLI help, every report, and the NDA template. US defaults
(work-for-hire rules, NY/CA thresholds, 1.5%/month late fee)
are labelled as US defaults in `config/playbook.yaml`.

## Layout

- `scripts/contract_scan.py` — the CLI (Python stdlib only)
- `tests/test_contract_scan.py` — 15 tests, run with
  `python3 -m unittest tests.test_contract_scan -v`
- `samples/` — a clean contract, an abusive contract, a
  generated NDA, and the real scan report
- `docs/` — red-flag checklist + NDA guide
- `config/playbook.yaml` — the default positions, labelled US

Version 0.1.0 (sample, 2026-11-11). See `MEASUREMENTS.md` for the
real test run and `review-notes.md` for the adversarial review
and known limits.
