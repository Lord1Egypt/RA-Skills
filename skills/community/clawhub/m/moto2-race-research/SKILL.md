---
name: moto2-race-research
description: Research Moto2 season calendars, Grand Prix weekends, practice and qualifying sessions, race classifications, and championship standings through Crawlora's public SofaScore data. Use for Moto2 competition research, not betting or predictions.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Moto2 race research

Build a sourced Moto2 season or Grand Prix brief with the endpoints in
[`reference/endpoints.md`](reference/endpoints.md). SofaScore stage IDs are
distinct from competition IDs. The official [Moto2 page](https://www.motogp.com/en/moto2)
and [MotoGP calendar](https://www.motogp.com/en/calendar) provide context for
event naming and scheduling.

## Resolve the season and Grand Prix

- Call `sofascore_stage_categories` with `sport=motorsport`; select the Moto2
  competition from the returned category and pass its competition `id` to
  `sofascore_stage_seasons`. Do not substitute the category ID or a season
  stage ID for the competition ID.
- Pass the requested season's stage `id` to `sofascore_stage_substages` for
  its event list. The season list may include official tests as well as
  championship rounds. Keep tests separate from rounds and retain the event
  status, round number, venue, dates, and winner as the source reports them.
- Use `sofascore_stage_schedule` for a date-oriented view. It is a nearby
  schedule, not a strict one-day filter; use `on_date` to identify events with
  a session starting on the requested UTC day. `sofascore_stage_featured` is
  only a current featured snapshot, not a complete calendar.

## Research a Grand Prix weekend

- Pass a season event's stage `id` to `sofascore_stage_substages` to discover
  its published practices, qualifying parts, and race. Follow the returned
  sessions and IDs; do not assume a fixed session list or order.
- Use `sofascore_stage` for a selected event or session's status, parent,
  start time, circuit, and published race facts. For a classification, pass
  the exact session ID to `sofascore_stage_standings` with `type=competitor`.
  A race table is the race result; practice and qualifying tables are timing
  orders. When qualifying is split into Q1/Q2, retrieve each returned part
  separately. Do not use an event aggregate as the race classification.
- For championship standings, use the season stage ID with
  `sofascore_stage_standings`. If a requested team table returns not found,
  report it as unpublished or unavailable; do not derive team totals from
  rider rows.
- Preserve source row order, points, time/gap, non-finish and omitted fields.
  Do not recompute points, reorder a classification, or treat practice or
  qualifying times as race results.

## Deliverable

Label tables as a season calendar, weekend schedule, session classification,
or championship standings. Include competition, season, event, and session
IDs, source status, retrieval time, and UTC context for timestamps. Note when
data is unfinished, missing, or unpublished. Cite the exact Crawlora endpoint
and link MotoGP's official pages for context. Do not turn results into betting
picks or unsupported performance explanations.

## Calling the API

```sh
# Discover the Moto2 competition and seasons
scripts/crawlora.sh /sofascore/stage-categories sport=motorsport
scripts/crawlora.sh /sofascore/stage-categories sport=motorsport | jq '.'
scripts/crawlora.sh /sofascore/stage-seasons id=<moto2-competition-id> | jq '.'

# Discover a season calendar, then one Grand Prix weekend's sessions
scripts/crawlora.sh /sofascore/stage-substages id=<season-stage-id> | jq '.'
scripts/crawlora.sh /sofascore/stage-substages id=<event-stage-id> | jq '.'

# Inspect an event/session and its classification or season table
scripts/crawlora.sh /sofascore/stage id=<session-stage-id> | jq '.'
scripts/crawlora.sh /sofascore/stage-standings id=<session-stage-id> type=competitor | jq '.'
scripts/crawlora.sh /sofascore/stage-standings id=<season-stage-id> type=competitor | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
