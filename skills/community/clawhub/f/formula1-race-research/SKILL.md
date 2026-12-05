---
name: formula1-race-research
description: Research Formula 1 seasons, race weekends, session results, drivers, constructors, and championship standings with Crawlora's public F1 data. Use for F1 competition data, not general motorsports news or betting.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Formula 1 race research

Build a sourced F1 race-weekend, season, driver, or constructor brief with the
routes in [`reference/endpoints.md`](reference/endpoints.md). F1 calendars,
results archives, race hubs, and session feeds have distinct native IDs; use
the discovery flow below before joining records.

## Resolve seasons, meetings, and race events

- Start with `formula1_seasons` to choose a published championship year.
  Results-archive tools cover 1950 through the current season; race calendars
  and race hubs cover 2018 onward. An unavailable season is not an empty
  championship.
- For the results archive, use `formula1_meetings` to get the numeric
  `meeting_id`, results slug, round, and event label. Use that `meeting_id`
  with session or JSON-result tools. Driver codes and constructor values are
  different keys; discover them from standings or the JSON listings.
- For the season calendar, use `formula1_race_calendar` and carry its
  `event_slug` into `formula1_race_hub`. The calendar event slug is not the
  meeting/results slug; do not substitute one for the other.
- Use `formula1_json_meeting_datasets` to discover which datasets a meeting
  publishes before requesting `formula1_json_results`. Assembly tools accept
  different native identifiers; pass exactly one selector as documented.

## Research a race weekend

- Use `formula1_race_hub` for the published session schedule and race context.
  It returns UTC start times and event facts; it does not guarantee a current
  live session. Include the retrieval time and source status.
- `formula1_session_results` returns one session's classification. Read
  `formula1_filters` for accepted session names and award values. A Sprint
  weekend has a different session order and scoring structure from a standard
  weekend; report the actual published sessions instead of assuming a fixed
  three-practice format.
- Use `formula1_json_results` when the requested dataset is among the meeting's
  discovered datasets. Keep the returned JSON payload and native dataset name
  intact; do not infer an absent Sprint or practice result from another session.
- Practice times, starting grids, Sprint results, and Grand Prix results are
  separate records. Don't treat practice pace as a finishing forecast or infer
  a final result from an interim event tracker.

## Compare drivers, teams, and standings

- Use `formula1_driver_standings` and `formula1_team_standings` for the
  selected season's championship tables; constructors' standings begin in
  1958. Use `formula1_season_results` for the race-by-race result list.
- Resolve driver codes from the standings before querying
  `formula1_driver_season_results`; resolve the team's results-archive value
  from team standings before `formula1_team_season_results`. Keep the
  results-archive identifier separate from decorative profile slugs.
- `formula1_driver_grid` and `formula1_team_grid` are current-season-only.
  For historical seasons, use season-specific standings and result routes.
- Preserve DNF, NC, DSQ, empty tables, and source point values as published.
  Do not recompute championship order, normalize a missing result into a
  retirement, or combine championship standings with awards or weekend
  classifications.

## Deliverable

Label each table as a season calendar, results-archive meeting, race-hub
schedule, session classification, event snapshot, or championship table.
Include season, round, meeting ID or event slug, session type, source status,
and retrieval time. Keep UTC calendar times separate from local event details.
Use the official [F1 calendar and results pages](https://www.formula1.com/en/racing)
for presentation context, and cite the exact Crawlora endpoint for returned
records. Do not turn reported results into betting picks or unsupported
performance claims.

## Calling the API

```sh
# Discover a supported season, then get its race calendar
scripts/crawlora.sh /formula1/seasons | jq '.'
scripts/crawlora.sh /formula1/race-calendar season=<season> | jq '.'

# Discover a results meeting and accepted session views
scripts/crawlora.sh /formula1/meetings season=<season> | jq '.'
scripts/crawlora.sh /formula1/filters | jq '.'
scripts/crawlora.sh /formula1/session-results meeting_id=<meeting-id> session=race-result | jq '.'

# Use the event_slug from race-calendar for the weekend hub
scripts/crawlora.sh /formula1/race-hub event_slug=<event-slug> season=<season> | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
