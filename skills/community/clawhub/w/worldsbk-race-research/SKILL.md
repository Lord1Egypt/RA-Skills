---
name: worldsbk-race-research
description: Research WorldSBK season calendars, round weekends, Superpole sessions, race classifications, and championship standings through Crawlora's public SofaScore data. Use for WorldSBK competition research, not betting or predictions.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# WorldSBK race research

Build a sourced WorldSBK season or round brief with the endpoints in
[`reference/endpoints.md`](reference/endpoints.md). SofaScore's stage
competition IDs and season, round, and session stage IDs are separate. For
official schedules and terminology, use the [WorldSBK calendar](https://www.worldsbk.com/en/calendar)
and [WorldSBK glossary](https://www.worldsbk.com/en/glossary).

## Resolve the WorldSBK season and round

- Call `sofascore_stage_categories` with `sport=motorsport`; select the
  `Superbike` category's `Superbike` competition and pass that competition's
  `id` to `sofascore_stage_seasons`. Do not substitute the category ID or a
  season stage ID for the competition ID. In the current catalog, this
  competition is distinct from MotoGP, Moto2, and Moto3.
- Pass a requested season stage `id` to `sofascore_stage_substages` to list
  rounds. Retain the returned round number, status, country, circuit, dates,
  and winner. SofaScore may include future rounds; an unstarted round has no
  result yet. Use the returned list instead of hardcoding the official round
  count or order.
- Use `sofascore_stage_schedule` for date-based discovery. It returns nearby
  events, not a strict one-day filter; use `on_date` for events with a session
  starting on the requested UTC date. `sofascore_stage_featured` is a current
  snapshot, not a season calendar.
- WorldSBK weekends can share a venue with WorldSSP, WorldSPB, and WorldWCR.
  Keep the selected Superbike competition and its event IDs attached to every
  table; similarly named rounds from another class are separate records.

## Research a round weekend

- Pass a round's event stage `id` to `sofascore_stage_substages` and follow
  the sessions and stage IDs returned by the API. Do not assume the list is a
  complete broadcast timetable or includes every free practice session.
- Use `sofascore_stage` for a returned event or session's status, parent,
  timestamp, circuit, and published race facts. For results, pass the exact
  session ID to `sofascore_stage_standings` with `type=competitor`.
- Keep Tissot Superpole timing, Race 1, the Superpole Race, and Race 2
  separate. In observed 2026 data, the `Superpole 1` stage was typed as
  `Race`, while its standings contained lap times. Use the session name and
  returned fields to identify a timing order; do not treat that order as a
  race finish. Use each explicit race session for its own classification.
- For season standings, use the season stage ID with
  `sofascore_stage_standings`. SofaScore returned no `team` standings for the
  sampled 2026 season; if the selected season still lacks a team table, report
  it as unavailable and do not derive team totals from rider rows.
- Preserve upstream row order, points, time/gap, status, retirements, and
  omitted fields. Do not recompute points or convert observed performance into
  predictions.

## Deliverable

Label tables as a season calendar, round schedule, session classification, or
championship standings. Include competition, season, round, and session IDs,
source status, retrieval time, and UTC context for timestamps. Note when data
is unfinished, missing, or unpublished. Cite the exact Crawlora endpoint and
use WorldSBK's official calendar and glossary for schedule context and terms.
Do not turn results into betting picks or unsupported performance claims.

## Calling the API

```sh
# Discover the Superbike competition and its seasons
scripts/crawlora.sh /sofascore/stage-categories sport=motorsport
scripts/crawlora.sh /sofascore/stage-seasons id=<superbike-competition-id> | jq '.'

# Discover the season's rounds and one round's published sessions
scripts/crawlora.sh /sofascore/stage-substages id=<season-stage-id> | jq '.'
scripts/crawlora.sh /sofascore/stage-substages id=<round-event-stage-id> | jq '.'

# Read stage details and a session or season classification
scripts/crawlora.sh /sofascore/stage id=<session-stage-id> | jq '.'
scripts/crawlora.sh /sofascore/stage-standings id=<session-stage-id> type=competitor | jq '.'
scripts/crawlora.sh /sofascore/stage-standings id=<season-stage-id> type=competitor | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
