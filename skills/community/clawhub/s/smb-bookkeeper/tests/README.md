# Tests — smb-bookkeeper

`tests/test_bookkeeper.py` — 44 stdlib-unittest tests, no dependencies.

Run:

```bash
python3 scripts/bookkeeper.py verify          # the supported way
python3 -m unittest discover -s tests -v      # equivalent
python3 tests/adversarial-recheck.py         # independent re-check, 33 checks
```

`tests/adversarial-recheck.py` is the builder's self-check pass: it
replays each of the 20 gaps from `review-notes-v2.md` with the
reviewer's own inputs as subprocess runs (not in-process like the
suite) and prints PASS/FAIL per gap. It writes only under `/tmp/adv/`.

What it covers:

- **Happy paths** — EN/BN invoice totals, tax-inclusive math, the 10%
  discount quote, overdue boundaries (1/0/−1/7/30 days), empty ledgers,
  expense list + CSV export, demo run, no-network / no-credentials /
  no-hard-coded-rate greps.
- **Adversarial inputs (gap_*)** — one test per gap in
  `review-notes-v2.md`: a "paid" invoice with money still owed,
  mixed-currency ledgers, the three crash vectors (non-dict rows,
  1e30 amounts), a final notice on a 41-day-overdue invoice, invalid
  rows, banker's rounding, aggregate-vs-per-line tax, the empty demo
  receipt, drafts in cash flow, paid-without-paid-date, `--month
  2026-1`, wrong day counts, Bengali subjects, "3.00" quantities,
  duplicate numbers, date sanity, dead config fields, quote
  rendering, minus-sign placement, stale next-touch labels.

Each test replays a real CLI run in a temp directory and asserts on
the exit code and the printed output. An independent re-check script
(`tests/adversarial-recheck.py`, 33 checks, subprocess runs with the
reviewer's own inputs) replays the same gaps outside the suite; both
must pass.
