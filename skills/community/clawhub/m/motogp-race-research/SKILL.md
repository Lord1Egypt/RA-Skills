---
name: motogp-race-research
description: Research MotoGP season calendars, race sessions, classifications, starting grids, standings, riders, and circuits through Crawlora's public MotoGP data. Use for MotoGP competition research, not tickets or prediction games.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# MotoGP race research

Build a sourced MotoGP race, season, rider, or circuit brief with the routes
in [`reference/endpoints.md`](reference/endpoints.md). The source exposes
separate result metadata, content events, and rider profiles. Keep their ID
spaces distinct when combining records. The official [MotoGP calendar](https://www.motogp.com/en/Calendar)
is useful for event naming and schedule context.

## Resolve seasons, categories, events, and sessions

- Start with `motogp_seasons` and use its result-season UUID with
  `motogp_events`. Discover result categories from that season or event with
  `motogp_categories`, then use the result event/category UUID pair for
  `motogp_sessions` and `motogp_standings`.
- `motogp_content_events` and `motogp_content_categories` are a different
  content API. Their UUIDs are not result UUIDs. Use a content event ID with
  `motogp_entry_grid_options` to resolve the event/category IDs and exact
  starting-grid selector tuple; do not substitute a similarly named result
  event.
- For classifications, select a session UUID from the event/session flow and
  pass it to `motogp_classifications`. Test sessions are distinct; use the
  native `test` selector and preserve the source's test/GP label.

## Build a race-weekend brief

- Use `motogp_entries` for the published entry list and the exact selectors
  returned by `motogp_entry_grid_options` for `motogp_starting_grid`. Entry
  lists, grids, session classifications, and championship standings are
  different resources and can disagree without being invalid.
- `motogp_latest_session` reports the source's latest session metadata; it may
  be a completed session. `motogp_next_live_session` gives the source's next
  scheduled live-session metadata. Neither is a timing feed or proof that a
  race is running now. Include retrieval time and the source's session status.
- Use `motogp_event_files` for published reports and results; preserve the
  source report link and its session/category context. Don't infer a result
  from a report link or an empty classification.
- Keep season-year schedule dates, session dates, local/UTC values, and source
  timestamps as published. Don't merge a test session with a Grand Prix or
  infer a completed event from the event's scheduled date.

## Compare riders, teams, and circuits

- `motogp_riders` returns Riders API profile UUIDs and numeric `legacy_id`
  values. Use the UUID with `motogp_rider`; use the numeric `legacy_id` with
  `motogp_rider_stats` and `motogp_rider_statistics`. These IDs are not
  interchangeable.
- `motogp_world_standings` has separate rider, team, and constructor tables
  for the selected season/category. Preserve the entity type, row order,
  source points, and category. `motogp_standings` and
  `motogp_world_standings` are separate native resources; don't combine or
  recompute them.
- Circuit poles, records, and wins use result-circuit identifiers and
  source-category names. Keep them attached to the selected circuit/category;
  preserve pagination and source ordering instead of aggregating new totals.
- Use `motogp_bmw_award` as its own source classification. It is not a
  championship table or a race result.

## Deliverable

Label each table as a calendar event, result event, content event, entry list,
grid, session classification, rider profile, season standings, or circuit
record. Include season, category, session/event IDs, source status and
retrieval time. State when a resource is unpublished or empty; keep test events
and Grand Prix rounds separate. Cite the exact Crawlora endpoint or public
source. Do not convert observed performance into a prediction, betting pick,
ticket purchase, or unsupported causal claim.

## Calling the API

```sh
# Discover result seasons, events, and categories
scripts/crawlora.sh /motogp/seasons | jq '.'
scripts/crawlora.sh /motogp/events season_uuid=<season-uuid> | jq '.'
scripts/crawlora.sh /motogp/categories season_uuid=<season-uuid> | jq '.'

# Discover sessions for the returned event and category, then get a result
scripts/crawlora.sh /motogp/sessions event_uuid=<event-uuid> category_uuid=<category-uuid> | jq '.'
scripts/crawlora.sh /motogp/classifications session_uuid=<session-uuid> | jq '.'

# Content events use a different UUID space; resolve entry/grid options first
scripts/crawlora.sh /motogp/content/events season_year=2026 | jq '.'
scripts/crawlora.sh /motogp/entry-grid-options/<content-event-uuid> | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
