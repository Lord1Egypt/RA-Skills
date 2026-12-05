---
name: nascar-race-research
description: Analyze NASCAR schedules, race weekends, results, standings, and lap-level performance from Crawlora's public NASCAR data. Use for NASCAR-specific race or season research, not horse racing or general motorsports news.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# NASCAR race research

Build sourced NASCAR race-weekend or season briefs from the NASCAR endpoints
listed in [`reference/endpoints.md`](reference/endpoints.md). The separate
`yahoo-network-research` skill covers Yahoo's broad sports schedules and race
results; use this skill when the request needs NASCAR's race, standings, pit,
lap, or loop-data detail.

## Resolve series, season, and race IDs

- Start with `nascar_series` or `nascar_season_races` to get source-published
  series and race IDs. Treat IDs as native keys: use the returned season,
  series, and race together, and don't substitute a current sponsor label or
  assume IDs are shared across series.
- `nascar_races` is the current UTC calendar-year race feed. For a selected
  season, use `nascar_season_races`; an unavailable or denied source season is
  not proof the season never existed.
- Use `nascar_schedule` for practice, qualifying, and race session times. It
  can include a few next-season events; preserve its local and UTC timestamps.

## Build a race-weekend brief

- Use `nascar_race_weekend` for the source's weekend race results and practice
  or qualifying runs. Keep run types, result values, timestamps, and empty or
  zero values as returned; don't infer event completion, timezone, or rank.
- For performance analysis, add only the views the question needs:
  `nascar_lap_averages` for practice pace, `nascar_lap_times` for per-car lap
  times and positions, `nascar_loop_data` for race-position and pass metrics,
  `nascar_pit_stops` for stop timing and positions gained or lost, and
  `nascar_lap_notes` for lap-keyed race notes and flag changes.
- Preserve the distinction between practice averages, race pace, final result,
  and cumulative standings. Missing endpoint data stays unknown; do not
  estimate it from another session or another series.

## Track sessions and standings

- `nascar_live_feed` and `nascar_live_points` return the latest published
  global session snapshot. They can show a completed session, so call them
  snapshots and include retrieval time rather than claiming a race is live.
- `nascar_race_live_feed` selects a race's latest published session snapshot.
  Outside a session, `nascar_live_points` can return zero race, series, and run
  IDs; don't treat those as a real event.
- Use `nascar_driver_standings` for the current published driver table. Use
  `nascar_final_driver_standings`, `nascar_owner_standings`, or
  `nascar_manufacturer_standings` for a selected season. Retain series and
  season context, native points, playoff fields, and source order.

## Deliverable

For a schedule, result, or comparison, show season, series, race and track IDs
or names, session type, source timestamps, and retrieval time. Identify which
fields come from official results, a live-session snapshot, or standings. Keep
source-native labels and units, cite the exact endpoint or public source, and
call out unavailable data. Describe observed performance without turning it
into a race prediction, betting recommendation, or unsupported causal claim.

## Calling the API

```sh
# Discover source-native series and season race IDs
scripts/crawlora.sh /nascar/series season=2026 | jq '.'
scripts/crawlora.sh /nascar/races/2026 | jq '.'

# Replace the placeholders with IDs from that response
scripts/crawlora.sh /nascar/weekend/2026/<series-id>/<race-id> | jq '.'
scripts/crawlora.sh /nascar/race/2026/<series-id>/<race-id>/pit-stops | jq '.'
scripts/crawlora.sh /nascar/standings/final-drivers/2025/<series-id> | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
