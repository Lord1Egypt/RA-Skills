# Changelog

## 0.1.0 — data re-verified 2026-11-17 (no code change)

- HBR 2011 speed-to-lead figures (7x within an hour, 23% never
  replied, 42-hour average) are historical context, dated in
  docs/evidence.md; no newer edition supersedes them. Fixtures
  unchanged.
- Tests re-run 2026-11-17: 45/45 green. No version bump.

## 0.1.0 — 2026-11-12

First release.

- CLI audit of speed-to-lead from a CSV export: median and P90 first-reply
  time in clock minutes and business minutes, percent within a 5-minute goal
  and a 60-minute SLA, never-answered list with ages, arrival split
  (in-hours vs after-hours), per-source and per-owner tables, follow-up
  cadence, won rate by response-time band, and an illustrative leak scenario.
- Business-hours-aware math that walks day by day, so weekends and
  out-of-hours stretches are handled exactly.
- Messy-CSV tolerance: multiple timestamp formats, timezone offsets,
  duplicates and bad rows reported, never silently dropped. Mixed naive and
  aware timestamps are rejected with a clear error.
- Plain-English Markdown report plus `--json` output. Writes nothing unless
  `--out` is given. Standard library only, no network.
- Three fabricated sample datasets (dental clinic, real-estate team,
  plumbing trade) with full expected values in the test suite.
- 45 tests, hand-computed expectations, all green.
