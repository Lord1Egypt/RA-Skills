# Changelog

## 0.1.0 - data re-verified 2026-11-17 (no code change)

- No dated external claims in the skill; lane re-checked, no new
  dedicated feedback-triage skill found. Themes config unchanged.
- Tests re-run 2026-11-17: 32/32 green. No version bump.

## 0.1.0 - 2026-11-12

First release.

- CLI feedback triage: reads a feedback CSV, classifies every row
  (bug, complaint, feature, praise, question, other) with ordered
  keyword rules, first match wins, rule recorded on the row.
- Theme grouping from a config file of keyword lists, with distinct
  customer counting, recent window (30 days from the newest date),
  demand bands (HIGH DEMAND 5+, EMERGING 2-4, SINGLE VOICE 1), and
  uncategorized feature requests listed.
- Dedup on same customer plus same normalized text; rows with no
  customer id never deduped.
- Outputs: Markdown report, theme table CSV, classified rows CSV,
  JSON. Default run prints the report and writes nothing.
- Two fabricated samples (CareBook booking app, 27 rows; BrightClean
  cleaning business, 12 rows with flexible headers).
- 32 tests, hand-computed expectations, all green.
