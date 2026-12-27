# Changelog

## 0.1.0 - data re-verified 2026-11-17 (no code change)

- IHL Group 2026 Inventory Distortion Study ($1.7 trillion, 6.2%
  of global retail sales, out-of-stocks 65.6% of the cost) stands;
  annual study, no newer edition. DeHoratius and Raman 2008 is a
  dated paper, quoted as such.
- Tests re-run 2026-11-17: 41/41 green. No version bump.

## 0.1.0 - 2026-11-12

First release.

- CLI reorder plan from two CSV exports: sales history and current stock.
  Per-SKU velocity, safety stock, reorder point, order quantity, urgency
  (URGENT / ORDER NOW / OK), ABC class, a supplier-grouped purchase list,
  and a dead-stock plus overstock cash report.
- Safety stock by the standard Z x sigma x square root of lead time
  formula (default 95% service), with a labelled ROUGH fallback
  (max-minus-average) when the sales window is under 7 days.
- Order quantity covers the review cycle plus lead time, minus on hand,
  plus safety stock, rounded up to the case pack and at least the MOQ.
  No EOQ: small shops do not have ordering and holding costs, and the
  guide says so.
- DEAD at 90 days with no sale, OVERSTOCK at over 90 days of supply for
  class C, NEW at first sale inside 7 days with judgment only and no
  computed order.
- Two worked samples with hand-computed expectations: CornerMart (14
  days, order total 340.00, dead cash 135.00, overstock cash 800.00) and
  BikeParts (5 days, rough safety stocks, order total 270.00).
- Config file for service level, review cycle, dead and overstock days,
  new days, and the Z table, so policy changes need no code change.
- Stdlib only, offline, no network, never places an order or contacts a
  supplier.
