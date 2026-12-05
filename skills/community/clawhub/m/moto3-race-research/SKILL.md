---
name: moto3-race-research
description: Research Moto3 season calendars, Grand Prix weekends, Q1/Q2 sessions, race classifications, and championship standings through Crawlora's public SofaScore data. Use for Moto3 competition research, not betting or predictions.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Moto3 race research

Build a sourced Moto3 season or Grand Prix brief with the endpoints in
[`reference/endpoints.md`](reference/endpoints.md). SofaScore stage IDs are
distinct from competition IDs. The official [Moto3 page](https://www.motogp.com/en/moto3)
and [MotoGP calendar](https://www.motogp.com/en/calendar) provide context for
event naming and scheduling.

## Resolve the season and Grand Prix

- Call `sofascore_stage_categories` with `sport=motorsport`; select the Moto3
  competition and pass its competition `id` to `sofascore_stage_seasons`.
  Do not use the category ID or a season stage ID as the competition ID.
- Pass the requested season stage `id` to `sofascore_stage_substages` for its
  events. Keep events without a championship round number, such as official
  tests, separate from Grand Prix rounds. Preserve their returned names,
  statuses, and timestamps; a test status does not establish a race result.
- Use `sofascore_stage_schedule` for date-based discovery. It returns nearby
  events, not a strict one-day filter; use `on_date` to identify events with a
  session starting on the requested UTC date. `sofascore_stage_featured` is a
  current snapshot, not a season calendar.

## Research a Grand Prix weekend

- Pass a season event's stage `id` to `sofascore_stage_substages` to discover
  the sessions the source publishes. Follow the returned IDs; do not assume a
  fixed session list or order. Moto3 weekends can include split Q1/Q2 sessions.
- Use `sofascore_stage` for a selected event or session's status, parent,
  start time, circuit, and published race facts. For a classification, pass
  the exact session ID to `sofascore_stage_standings` with `type=competitor`.
  Q1 and Q2 timing orders are separate from the race classification.
- For season standings, use the season stage ID with
  `sofascore_stage_standings`. SofaScore returned no `team` standings for the
  sampled 2026 season; if the requested season still lacks a team table,
  report it as unavailable and do not derive team totals from rider rows.
- Preserve source row order, points, time/gap, non-finish and omitted fields.
  Do not recompute points, reorder a classification, or treat practice,
  qualifying, or a test as race results.

## Deliverable

Label tables as a season calendar, weekend schedule, session classification,
or championship standings. Include competition, season, event, and session
IDs, source status, retrieval time, and UTC context for timestamps. Note when
data is unfinished, missing, or unpublished. Cite the exact Crawlora endpoint
and link MotoGP's official pages for context. Do not turn results into betting
picks or unsupported performance explanations.

## Calling the API

```sh
# Discover the Moto3 competition and its seasons
scripts/crawlora.sh /sofascore/stage-categories sport=motorsport
scripts/crawlora.sh /sofascore/stage-categories sport=motorsport | jq '.'
scripts/crawlora.sh /sofascore/stage-seasons id=<moto3-competition-id> | jq '.'

# Discover a season calendar, then one Grand Prix weekend's sessions
scripts/crawlora.sh /sofascore/stage-substages id=<season-stage-id> | jq '.'
scripts/crawlora.sh /sofascore/stage-substages id=<event-stage-id> | jq '.'

# Read stage details and a session classification or season table
scripts/crawlora.sh /sofascore/stage id=<session-stage-id> | jq '.'
scripts/crawlora.sh /sofascore/stage-standings id=<session-stage-id> type=competitor | jq '.'
scripts/crawlora.sh /sofascore/stage-standings id=<season-stage-id> type=competitor | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
