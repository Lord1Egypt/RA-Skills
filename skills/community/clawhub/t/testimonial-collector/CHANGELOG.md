# Changelog

## 0.1.0 — data re-verified 2026-11-17 (no code change)

- BrightLocal Local Consumer Review Survey 2026 re-confirmed as the
  current edition (1,002 US adults; 97% read reviews, 41% always;
  45% used AI tools for local recommendations). The 28%-83%
  expected-reviews range stands.
- Tests re-run 2026-11-17: 39/39 green. No version bump.

## 0.1.0 — 2026-11-12

First release.

- CLI collection plan from a customer CSV: ASK NOW, FOLLOW UP, WAIT,
  RECOVERY, DONE, TOO LATE and DO NOT ASK tiers, ordered by a readiness
  score that falls with service age.
- One short, personal ask per customer (email and SMS variants), naming
  the customer, the service and the date, with one review link. No
  incentives, no star-rating asks, no drafted reviews.
- No-gating design: satisfaction changes when and how the ask goes out,
  never whether a customer gets asked. Unhappy customers go to a recovery
  track first, and the plan shows that count separately.
- Expected-reviews range (28% to 83%, BrightLocal 2026), always labelled
  as a survey-based estimate.
- Tracking CSV output to a new file; the input is never overwritten.
- Three fabricated sample datasets (dental clinic, cleaning company,
  plumbing trade) with full expected values in the test suite.
- 39 tests, hand-computed expectations, all green.
