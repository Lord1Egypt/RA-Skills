---
name: cycling-stage-race-research
description: Research public road-cycling race calendars, stage itineraries, stage results, and competition standings through Crawlora's SofaScore data. Use for professional cycling race research, not Strava routes, training, or fitness tracking.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Cycling stage-race research

Build a sourced cycling race, stage, or season brief with the endpoints in
[`reference/endpoints.md`](reference/endpoints.md). SofaScore uses separate
competition IDs and stage IDs. Resolve each ID from the preceding discovery
response; do not assume road-race categories use the match-based football
endpoints. The [UCI road calendar and results](https://www.uci.org/discipline/road/6TBjsDD8902tud440iv1Cu?discipline=ROA&tab=results)
and official [Tour de France stage rankings](https://www.letour.fr/en/rankings/stage)
provide event context outside this Crawlora data workflow.

## Resolve a cycling competition and season

- Call `sofascore_stage_categories` with `sport=cycling` and select the
  returned Cycling Men or Cycling Women competition that fits the request.
  Use its competition `id` with `sofascore_stage_seasons`; the competition ID
  is not a stage ID.
- Pass the selected season's stage `id` to `sofascore_stage_substages` to
  discover its events. Carry each event ID, round, date, status, and winner as
  returned. Use `sofascore_stage` for an event's details.
- For a date-oriented calendar, call `sofascore_stage_schedule` with
  `sport=cycling` and a real UTC date. This returns events around that date,
  not a strict one-day slice. Use each row's `on_date` field to identify a
  session that starts on the requested UTC date.
- `sofascore_stage_featured` is a current featured snapshot, not a complete
  competition calendar. Use season discovery and its child events for full
  season coverage.

## Research an event and its stages

- Pass a race event's stage ID to `sofascore_stage_substages` to list its
  numbered stages. The event and its individual stage IDs are different.
- Use `sofascore_stage` for a stage's published detail and status, then
  `sofascore_stage_standings` with `type=competitor` for its classification.
  Preserve the source's order, time gaps, omissions, and retirement or
  non-finish labels.
- Use `sofascore_stage_standings` with `type=competitor` on a season stage ID
  when the source publishes a competition table. Team classifications are
  not available for cycling in this catalog; do not infer them from rider
  rows. A missing or unavailable classification is not a zero-point result.
- Keep a race-event aggregate, an individual-stage result, and a season table
  separate. Do not recompute general-classification times, award UCI points,
  infer climb or sprint classifications, or merge men's and women's
  competitions based on similar event names.
- Cycling stage results are not Strava routes or a training feed. Do not use
  these results to infer an individual's exercise routine or location history.

## Deliverable

Label each table as a competition calendar, race event, stage classification,
or season table. Include the competition, season and stage IDs, event status,
retrieval time, and timezone context for dates. Note when a source result is
unfinished, absent, or unpublished. Cite the exact Crawlora endpoint and use
official race pages only for additional event context; do not present
provisional results as final or infer performance explanations from rankings.

## Calling the API

```sh
# Discover cycling competitions and their seasons
scripts/crawlora.sh /sofascore/stage-categories sport=cycling | jq '.'
scripts/crawlora.sh /sofascore/stage-seasons id=<cycling-competition-id> | jq '.'

# List race events and resolve one event's stages
scripts/crawlora.sh /sofascore/stage-substages id=<season-stage-id> | jq '.'
scripts/crawlora.sh /sofascore/stage-substages id=<race-event-stage-id> | jq '.'

# Inspect a stage and its published results
scripts/crawlora.sh /sofascore/stage id=<stage-id> | jq '.'
scripts/crawlora.sh /sofascore/stage-standings id=<stage-id> type=competitor | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
