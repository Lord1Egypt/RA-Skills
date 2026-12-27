# Changelog

## 0.1.0 — data re-verified 2026-11-17 (no code change)

- Klaviyo benchmarks (via conversion.studio) and the Eightx +
  Klaviyo compilation (July 2026) stand; no newer benchmark
  published since the build. The 3% / 5% / 10% scenario table is
  unchanged.
- Tests re-run 2026-11-17: 46/46 green. No version bump.

## 0.1.0 — 2026-11-12

First release.

- CLI win-back plan from a customer CSV: WIN BACK NOW, FOLLOW UP, WAIT,
  RECOVERY, ACTIVE, LET GO and DO NOT CONTACT tiers, ordered by an
  RFM-lite score (recency 50, frequency 25, value 25).
- One short, personal message per customer (email and SMS variants),
  naming the customer, the last service and the date. Touch 1 never
  contains an offer; touch 2 may carry the business's own offer.
- Recovery track for customers who left over a bad experience, and a hard
  stop for anyone who opted out or moved away.
- Expected-return scenario table at 3%, 5% and 10% (Klaviyo range),
  computed from the contacted customers' own average order value, always
  labelled as scenarios.
- Run cap of 50 win-back customers per run; the rest wait for next week.
- Tracking CSV output to a new file; the input is never overwritten.
- Three fabricated sample datasets (dental clinic, cleaning company,
  plumbing trade) with full expected values in the test suite.
- 46 tests, hand-computed expectations, all green.
