---
name: wta-tennis-research
description: Research WTA rankings, tournament schedules and draws, player records, and match-level results with Crawlora's WTA data. Use for women's professional tennis data, not betting odds or general tennis news.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# WTA tennis research

Build a sourced WTA tour, tournament, player, or match brief with the routes in
[`reference/endpoints.md`](reference/endpoints.md). This skill uses WTA data
tools, which provide tournament and player detail beyond broad sports-score or
news skills.

## Resolve rankings, players, and tournaments

- Start with `wta_rankings` for singles, doubles, race-singles, or race-doubles.
  Use `wta_countries` to discover valid nationality codes. Preserve the
  published `rankedAt`; it can be earlier than a requested `at` date. Race
  doubles does not accept country or date filters.
- For ranking methodology, consult the current [WTA Rankings Explained](https://www.wtatennis.com/rankings-explained)
  page and WTA rulebook. Treat the API's published rank and points as the
  result; don't recompute a current ranking from tournament outcomes.
- Find player IDs with `wta_player_search` or a ranking row before using the
  player profile, history, records, statistics, or head-to-head routes. Keep
  ranking publication dates, seasons, surfaces, singles/doubles type, and
  source pagination with each comparison.
- Discover the calendar with `wta_tournament_seasons` and `wta_tournaments`.
  Use a tournament `group_id` and its exact `year` for season-specific tools;
  a group ID is not a season ID, and one available season does not guarantee
  every draw, match, or standings resource exists.

## Follow a tournament or match

- Use `wta_tournament` for season context and champions, `wta_tournament_draws`
  for published draws, `wta_tournament_players` for the published entry list,
  and `wta_tournament_order_of_play` for the published schedule. An entry list
  is not a reconciled active draw: do not infer withdrawals, replacements, or
  draw membership from its flags.
- `wta_tournament_matches` is one source snapshot. Discover its query-state
  codes with `wta_match_states` (`U`, `L`, `C`); those are not the raw response
  `MatchState` values. Do not claim a match is live from a stale snapshot or
  poll without a user-requested monitoring workflow.
- Use a match's `MatchID` with `wta_match_stats` or
  `wta_match_point_by_point`. An unavailable statistics or point record means
  that source resource was not published; do not fill it from a scoreboard.
- Keep the tournament's published local dates, court UTC offsets, and any
  display/ISO timestamps as separate source fields. Do not invent a timezone
  conversion or substitute an alternate fixture source.

## Compare player seasons and careers

- `wta_player_matches` returns zero-based pages; an exhausted page has an empty
  match list and no `pageInfo`. Carry the tournament group, year, surface,
  round, score, and opponent with every row.
- Use `wta_player_year` for one player's season stats and
  `wta_season_stats_options` before `wta_season_stats` for tour-wide tables.
  Statistics years can differ from calendar years. Preserve source values and
  nulls; do not calculate ranks, percentages, or missing statistics.
- Use `wta_player_records` for source-published career records and
  `wta_player_ranking_history` for weekly, year-end, and best-by-year rankings.
  Note the source update/publication timestamps and any selected filters.
- For coaching history, discover coaches with `wta_coaches`, then pass a
  returned coach ID to `wta_coach`; preserve the source's player/date ranges.
- Use tournament standings only when `standingInfo` is populated. Several
  sampled WTA Finals and Billie Jean King Cup seasons returned `null`; do not
  reconstruct standings from matches or draws.

## Deliverable

State whether each table is a ranking snapshot, tournament calendar, draw,
published entry list, order of play, match feed, or historical record. Include
retrieval time, ranking date or tournament season, source IDs, surface, and
singles/doubles context where relevant. Show unavailable fields as unavailable
and cite the Crawlora endpoint or source page. Describe observed results and
records without turning them into match predictions, betting advice, or
unsupported explanations.

## Calling the API

```sh
# Discover WTA calendar seasons and select a tournament group/year
scripts/crawlora.sh /wta/tournament-seasons | jq '.'
scripts/crawlora.sh /wta/tournaments season=2026 page=0 page_size=100 | jq '.'

# Use the returned group ID and year
scripts/crawlora.sh /wta/tournaments/<group-id>/2026/draws | jq '.'
scripts/crawlora.sh /wta/tournaments/<group-id>/2026/matches states=L | jq '.'

# Ranking views and player discovery
scripts/crawlora.sh /wta/rankings/singles page=0 page_size=20 | jq '.'
scripts/crawlora.sh /wta/players/search q="<player name>" | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
