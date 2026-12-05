---
name: formula-e-race-research
description: Research Formula E season calendars, race weekends, practice, qualifying and race classifications, and championship standings through Crawlora's public SofaScore data. Use for Formula E event research, not general motorsport betting or predictions.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Formula E race research

Build a sourced Formula E race-weekend, season, or championship brief with
the endpoints in [`reference/endpoints.md`](reference/endpoints.md). The
source models competitions, seasons, E-Prix weekends, sessions, and session
parts as separate stages. Resolve each ID from the preceding response and
preserve the source's event hierarchy. The official [Formula E calendar](https://www.fiaformulae.com/en/calendar)
and [rules and regulations](https://www.fiaformulae.com/en/rules-and-regulations)
provide context outside this SofaScore data workflow.

## Resolve the competition and season

- Call `sofascore_stage_categories` with `sport=motorsport` and select the
  returned Formula E competition. Use that competition `id` with
  `sofascore_stage_seasons`; a competition ID is not a stage ID.
- Pass the selected season's stage `id` to `sofascore_stage_substages` to
  list its E-Prix events. Carry event IDs, rounds, dates, status, circuits,
  and winners as published. Use `sofascore_stage` for an event's detail.
- For date-based discovery, call `sofascore_stage_schedule` with
  `sport=motorsport` and a real UTC date. Its results cover events around that
  date, not a strict one-day slice; use each row's `on_date` field to identify
  sessions starting on the requested day.
- `sofascore_stage_featured` is a current featured-event snapshot, not a full
  Formula E calendar. Use competition and season discovery for complete
  season coverage.

## Research a race weekend

- Call `sofascore_stage_substages` with the E-Prix event ID to discover the
  sessions and any qualifying parts. A double-header may contain multiple
  races and grids; use the returned child stages instead of assuming one
  fixed weekend schedule.
- Use `sofascore_stage` for an individual session's status and detail, then
  `sofascore_stage_standings` with `type=competitor` for its published timing
  order or classification. Preserve the source's rows, DNF/retirement state,
  and omitted fields.
- On a season stage ID, `sofascore_stage_standings` with
  `type=competitor` may return the published championship table. A missing
  team classification is not a zero-score table; do not infer team results
  from driver rows.
- Session formats and points rules can change by season. Do not hard-code a
  session order, weekend format, qualifying points, or scoring rule into a
  current-season summary. Report the source's session labels and points as
  returned. The SofaScore results endpoints do not verify the championship's
  current regulations; if an answer depends on a rule, state that limitation
  and use a separately verified current official rules source.
- Practice results, qualifying positions, grids, race results, and season
  standings are distinct records. Do not treat a practice time or starting
  grid as a finishing result or prediction.

## Deliverable

Label each table as a season calendar, E-Prix event, session classification,
or championship table. Include the competition, season, event, and session
IDs, source status, retrieval time, and UTC context for timestamps. Report
missing, unfinished, or unpublished data explicitly. Cite the exact Crawlora
endpoint and keep historical seasons separate from current rules; do not
turn race results into betting picks or unsupported claims about performance.

## Calling the API

```sh
# Resolve Formula E's competition and season stage IDs
scripts/crawlora.sh /sofascore/stage-categories sport=motorsport | jq '.'
scripts/crawlora.sh /sofascore/stage-seasons id=<formula-e-competition-id> | jq '.'

# Discover E-Prix weekends and one weekend's sessions
scripts/crawlora.sh /sofascore/stage-substages id=<season-stage-id> | jq '.'
scripts/crawlora.sh /sofascore/stage-substages id=<e-prix-event-stage-id> | jq '.'

# Read a session result and current season classification
scripts/crawlora.sh /sofascore/stage-standings id=<session-stage-id> type=competitor | jq '.'
scripts/crawlora.sh /sofascore/stage-standings id=<season-stage-id> type=competitor | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
