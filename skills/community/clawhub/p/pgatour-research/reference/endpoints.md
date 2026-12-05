# pgatour-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**31 endpoints across 1 platform group(s).**

## PGA Tour (31)

### `pgatour_cup_options`

- **HTTP:** `GET /pgatour/cups/{cup_id}/options`
- **What:** Discover PGA Tour cup year and event selectors. Returns the selected cup's native year labels, year-scoped tournament IDs, official/projected availability and event-query modes. Tournament IDs are short source strings and differ from full statistics-table tournament IDs.
- **Params:** `cup_id` (string, **required**) — Native ID from cup discovery, preserving leading zeroes; `year` (integer, optional) — Year from this cup's yearPills; omission selects its published current season

### `pgatour_cup_standings`

- **HTTP:** `GET /pgatour/cups/{cup_id}`
- **What:** Read PGA Tour cup standings. Returns source official and projected player arrays with native values, season labels, columns and separator rows. Pair query_type with a short tournament_id from this cup and year's options. Empty projected arrays are preserved. No local ranking, search, sort or projected filter is added.
- **Params:** `cup_id` (string, **required**) — Native ID from cup discovery, preserving leading zeroes; `query_type` (string, optional) — Native event mode; requires tournament_id; `tournament_id` (string, optional) — Short native tournament ID from this cup and year's options; requires query_type; `year` (integer, optional) — Year from this cup's options; omission selects the published current season

### `pgatour_cups`

- **HTTP:** `GET /pgatour/cups`
- **What:** Discover PGA Tour cup standings. Returns the main tour's published cup names, native IDs and current seasons. Cup IDs preserve leading zeroes and are separate from individual-stat IDs.
- **Params:** _none_

### `pgatour_hole_by_hole`

- **HTTP:** `GET /pgatour/hole-by-hole`
- **What:** Read the hole-by-hole scoring table of a PGA TOUR tournament. Returns the native hole-by-hole leaderboard unchanged: the current round and rounds list, course headers with each hole's number, order, display value and par, the courses, and for every player each hole's par, yardage, score, status and running round score plus out, in, total and total to par. Without round the source returns the current round; round selects one of the rounds listed in the response and a round outside that list returns 400. An unknown tournament returns 404; the source answers it with an empty shell.
- **Params:** `round` (integer, optional) — Round number from the response rounds list, 1 to 9; omit for the current round; `tournament_id` (string, **required**) — Full native tournament ID such as R2026002

### `pgatour_leaderboard`

- **HTTP:** `GET /pgatour/leaderboard`
- **What:** Get the website-default golf leaderboard. Returns the selected public golf resource with its native identity, tour and resolved season context. Player IDs retain significant leading zeroes.
- **Params:** `tour` (string, optional) — R: PGA Tour; S: Champions; H: Korn Ferry; Y: Americas

### `pgatour_player`

- **HTTP:** `GET /pgatour/players/{player_id}`
- **What:** Read one PGA TOUR player profile. Returns the player profile page's three player-scoped native queries unchanged: playerProfileOverview (summary tabs and identity, overview stat widgets, recent stories, current-tournament probabilities, latest news and video items, and navigation), playerProfileSummaryData (header identity, tabs and career highlights) and playerProfileTournamentStatus (the current-event status, or null when the player is not in a live event). player_id is a numeric ID from /pgatour/players. An unknown ID returns 404; the source answers it with an empty placeholder profile.
- **Params:** `player_id` (string, **required**) — Numeric PGA TOUR player ID from /pgatour/players, preserving leading zeroes

### `pgatour_player_career`

- **HTTP:** `GET /pgatour/players/{player_id}/career`
- **What:** Read one PGA TOUR player's career summary. Returns the native career tab unchanged: one entry per tour the player has played, each with Achievements widgets and the tour wins, international wins, playoff record and national teams sections. No query parameters are accepted.
- **Params:** `player_id` (string, **required**) — Numeric PGA TOUR player ID from /pgatour/players

### `pgatour_player_results`

- **HTTP:** `GET /pgatour/players/{player_id}/results`
- **What:** Read one PGA TOUR player's results. Returns the native results tab for one result view unchanged: view pills, the view's own resultPills selectors with the selected option, summary widgets, standings widgets and the results table rows (each tournament row carries the full tournamentId and scorecardEnabled used by /pgatour/scorecard). type selects season (default), tournament, course, majors or career. Each view accepts only the selectors it publishes: season takes tour and season, tournament takes tour and tournament_id, course takes tour and course_id, career takes tour, majors takes none. Call a view without selectors to discover its choices; a supplied selector that does not come back selected returns 400 because the source silently falls back.
- **Params:** `course_id` (string, optional) — Native course ID from the course view's resultPills, for example 232 (course view only); `player_id` (string, **required**) — Numeric PGA TOUR player ID from /pgatour/players; `season` (string, optional) — Four-digit season from the season view's resultPills (season view only); `tour` (string, optional) — Tour code from this view's resultPills tour options, for example R or H; `tournament_id` (string, optional) — Short native tournament ID from the tournament view's resultPills, for example 490 (tournament view only); `type` (string, optional) — Native result view; default season

### `pgatour_player_stats`

- **HTTP:** `GET /pgatour/players/{player_id}/stats`
- **What:** Read one PGA TOUR player's season statistics. Returns the native stats tab unchanged: statOptions and playerCompareOptions selectors, the strokes-gained comparisonData, statPills categories, statsOverview and the full stats rows with value, rank, field average and supporting values. tour and season select a published context and must come back selected in statOptions; the source otherwise falls back to the current season silently, so a mismatch returns 400. Call without selectors to discover the tour and season choices.
- **Params:** `player_id` (string, **required**) — Numeric PGA TOUR player ID from /pgatour/players; `season` (string, optional) — Four-digit season from this player's statOptions for the selected tour; `tour` (string, optional) — Tour code from this player's statOptions, for example R or H

### `pgatour_players`

- **HTTP:** `GET /pgatour/players`
- **What:** Get a professional golf player directory. Returns the selected public golf resource with its native identity, tour and resolved season context. Player IDs retain significant leading zeroes.
- **Params:** `tour` (string, optional) — R: PGA Tour; S: Champions; H: Korn Ferry; Y: Americas

### `pgatour_priority_rankings`

- **HTTP:** `GET /pgatour/priority-rankings`
- **What:** Read the PGA TOUR priority rankings. Returns the native priority rankings unchanged: tour, year, the yearPills of every published year, the display year, the through text and every exemption category with its detail text and ranked players. tour is R, S, H or Y (default R) and year is a four-digit year from yearPills (omit for the current table). A year the tour has no table for returns 400.
- **Params:** `tour` (string, optional) — R: PGA Tour; S: Champions; H: Korn Ferry; Y: Americas; `year` (integer, optional) — Four-digit year from the response yearPills; omit for the current table

### `pgatour_record_stat`

- **HTTP:** `GET /pgatour/records/{record_id}`
- **What:** Read one PGA TOUR all-time record table. Returns one native all-time record table unchanged: record ID, title, whether rows are player based, the column headers, the category and sub-category names, the primary column index and every row with its player ID and values. record_id comes from /pgatour/records (for example 2-1-11, Lowest 18-Hole Score). An unknown record returns 404; the source answers it with an empty shell.
- **Params:** `record_id` (string, **required**) — Record ID from /pgatour/records, such as 2-1-11

### `pgatour_records`

- **HTTP:** `GET /pgatour/records`
- **What:** List the PGA TOUR all-time record categories. Returns the native all-time record catalog for the PGA Tour unchanged: every category with its sub-categories and the statistics (record ID and display text) each contains. Use a record ID with /pgatour/records/{record_id}. The source publishes records only for the PGA Tour, so there is no tour selector.
- **Params:** _none_

### `pgatour_schedule`

- **HTTP:** `GET /pgatour/schedule`
- **What:** Get the website-default golf schedule. Returns the selected public golf resource with its native identity, tour and resolved season context. Player IDs retain significant leading zeroes.
- **Params:** `season` (integer, optional) — Native season value from tour-specific season discovery; omission preserves source default; `tour` (string, optional) — R: PGA Tour; S: Champions; H: Korn Ferry; Y: Americas

### `pgatour_schedule_seasons`

- **HTTP:** `GET /pgatour/schedule/seasons`
- **What:** Discover PGA tour-specific schedule seasons. Returns every native season value and display label for the selected tour. Labels such as2022–2023 are not replaced by guessed calendar years. Use returned values with the schedule season selector; omission there preserves its own source default.
- **Params:** `tour` (string, optional) — Native tour, defaultR

### `pgatour_scorecard`

- **HTTP:** `GET /pgatour/scorecard`
- **What:** Read one PGA TOUR player's tournament scorecard. Returns the decoded native ScorecardV3 for one tournament and player unchanged: player identity, current round and hole, and roundScores with every hole's par, score, status, yardage and running score per nine. tournament_id is the full ID from a /pgatour/players/{player_id}/results row. An unknown tournament or a player with no scorecard there returns 404.
- **Params:** `player_id` (string, **required**) — Numeric PGA TOUR player ID; `tournament_id` (string, **required**) — Full native tournament ID such as R2026002

### `pgatour_scorecard_stats`

- **HTTP:** `GET /pgatour/scorecard-stats`
- **What:** Read one PGA TOUR player's scorecard statistics. Returns the decoded native scorecard statistics for one tournament and player unchanged: an All entry and one entry per round with round status and performance, scoring and strokesGained rows carrying label, tournament total, rank, year-to-date value and statId. The pair is checked through the scorecard first because the source answers an unknown player here with a placeholder; an unknown pair returns 404.
- **Params:** `player_id` (string, **required**) — Numeric PGA TOUR player ID; `tournament_id` (string, **required**) — Full native tournament ID such as R2026002

### `pgatour_shot_details`

- **HTTP:** `GET /pgatour/shot-details`
- **What:** Read one PGA TOUR player's shot details for a round. Returns the decoded native shot details for one tournament, player and round unchanged: display type, the group's player IDs and every hole with par, yardage, score, status, rank, tee, green and pin coordinates and hole images, plus every stroke with play-by-play text, distance, distance remaining, stroke type and from/to locations. round must be a roundNumber from the scorecard's roundScores for the same pair; it is checked first because the source answers an unknown round or tournament with an empty NONE placeholder. An unknown pair returns 404.
- **Params:** `player_id` (string, **required**) — Numeric PGA TOUR player ID; `round` (integer, **required**) — Round number from /pgatour/scorecard roundScores[].roundNumber; `tournament_id` (string, **required**) — Full native tournament ID such as R2026002

### `pgatour_signature_standings`

- **HTTP:** `GET /pgatour/signature-standings`
- **What:** Read the PGA TOUR signature-event standings. Returns the native signature-event standings for the PGA Tour unchanged: the next signature tournament's identity and status, the info texts and logos, and the official and interim player tables with each player's projected points, movement and start flag, plus the explanatory info lines. The source publishes this table only for the PGA Tour, so there is no tour selector.
- **Params:** _none_

### `pgatour_stat_detail`

- **HTTP:** `GET /pgatour/stats/{stat_id}`
- **What:** Read a PGA Tour statistics table. Returns the published player and tour-average rows for a native stat ID. Preserves source season labels, columns, values and selector menus. Use stat options for per-stat years and tournaments; pair query_type with tournament_id. Search, sorting and favorites are not server filters.
- **Params:** `query_type` (string, optional) — Native event aggregation; requires tournament_id; `stat_id` (string, **required**) — Native stat ID from statistics discovery; leading zeroes are significant; `tour` (string, optional) — Tour; `tournament_id` (string, optional) — Native tournament ID from this stat and year's options; requires query_type; `year` (integer, optional) — Native year from this stat's options; omission selects the source default

### `pgatour_stat_options`

- **HTTP:** `GET /pgatour/stats/{stat_id}/options`
- **What:** Discover PGA Tour statistics selectors. Returns the native years, season labels, tournaments and event-query types for one statistics table. A year selector refreshes the tournament choices for that season. Stat IDs and category groups come from statistics discovery.
- **Params:** `stat_id` (string, **required**) — Native stat ID from statistics discovery; leading zeroes are significant; `tour` (string, optional) — Tour; `year` (integer, optional) — Native year from this stat's options

### `pgatour_stats`

- **HTTP:** `GET /pgatour/stats`
- **What:** Get the golf statistics overview. Returns the selected public golf resource with its native identity, tour and resolved season context. Player IDs retain significant leading zeroes.
- **Params:** `tour` (string, optional) — R: PGA Tour; S: Champions; H: Korn Ferry; Y: Americas

### `pgatour_tournament_broadcast`

- **HTTP:** `GET /pgatour/tournaments/{year}/{slug}/{id}/broadcast`
- **What:** Get PGA tournament broadcast coverage. Returns native regional broadcast schedules, network metadata and the actual source country code. There is no country selector or worldwide-coverage promise. Native stream and simulcast URL fields are returned as published; no stream is fetched. Use year, slug and full main-tour ID from tournament-link discovery.
- **Params:** `id` (string, **required**) — Complete main-tour tournament ID; `slug` (string, **required**) — Native tournament URL slug from link discovery; `year` (string, **required**) — Four-digit native tournament URL year

### `pgatour_tournament_course_stats`

- **HTTP:** `GET /pgatour/tournaments/{year}/{slug}/{id}/course-stats`
- **What:** Get PGA Tour tournament course statistics. Returns every native course, round summary and hole statistic. Null all-round selectors remain null. Supply canonical year, slug and full tournament ID from tournament-link discovery. Other tours and team-event variants are not qualified by this local contract.
- **Params:** `id` (string, **required**) — Full native main-tour tournament ID, for example R2026457; `slug` (string, **required**) — Canonical main-tour tournament URL slug from schedule; `year` (string, **required**) — Canonical tournament URL year, matching the full ID

### `pgatour_tournament_field`

- **HTTP:** `GET /pgatour/tournaments/{year}/{slug}/{id}/field`
- **What:** Get PGA Tour tournament field and alternates. Returns the complete native field and alternate lists, status and qualifying metadata. It does not equate field membership with leaderboard rows. Supply canonical year, slug and full tournament ID from tournament-link discovery. Other tours and team-event variants are not qualified by this local contract.
- **Params:** `id` (string, **required**) — Full native main-tour tournament ID, for example R2026457; `slug` (string, **required**) — Canonical main-tour tournament URL slug from schedule; `year` (string, **required**) — Canonical tournament URL year, matching the full ID

### `pgatour_tournament_leaderboard`

- **HTTP:** `GET /pgatour/tournament-leaderboard`
- **What:** Read the leaderboard of any PGA TOUR tournament. Returns the decoded native LeaderboardV3 for one tournament unchanged: tournament status, round header, courses, every player row with position, total, today, thru, round scores, odds and betting-profile fields, winners, messages and feature flags. tournament_id is the full native ID from /pgatour/schedule (current or past, on any of the four tours). Unlike /pgatour/leaderboard, which is the website's current default event, this selects the event. An unknown tournament returns 404; the source answers it with an empty placeholder.
- **Params:** `tournament_id` (string, **required**) — Full native tournament ID such as R2026002

### `pgatour_tournament_links`

- **HTTP:** `GET /pgatour/tournament-links`
- **What:** Discover PGA tournament URL contexts. Returns year, slug and ID from actual main-tour schedule/sitemap links. Schedule events without a matching source link are listed separately; their slugs are not guessed. Use returned contexts with tournament tab endpoints.
- **Params:** _none_

### `pgatour_tournament_overview`

- **HTTP:** `GET /pgatour/tournaments/{year}/{slug}/{id}/overview`
- **What:** Get PGA Tour tournament overview. Returns native tournament facts, courses and individual champion history. Source ticket links and favorite flags are returned as published. Supply canonical year, slug and full tournament ID from tournament-link discovery. Other tours and team-event variants are not qualified by this local contract.
- **Params:** `id` (string, **required**) — Full native main-tour tournament ID, for example R2026457; `slug` (string, **required**) — Canonical main-tour tournament URL slug from schedule; `year` (string, **required**) — Canonical tournament URL year, matching the full ID

### `pgatour_tournament_past_results`

- **HTTP:** `GET /pgatour/tournaments/{year}/{slug}/{id}/past-results`
- **What:** Get PGA Tour tournament past results. Returns the source default historical results and every native available-season entry. The resolved results ID can refer to a previous year; no year selector is invented. Supply canonical year, slug and full tournament ID from tournament-link discovery. Other tours and team-event variants are not qualified by this local contract.
- **Params:** `id` (string, **required**) — Full native main-tour tournament ID, for example R2026457; `slug` (string, **required**) — Canonical main-tour tournament URL slug from schedule; `year` (string, **required**) — Canonical tournament URL year, matching the full ID

### `pgatour_tournament_tee_times`

- **HTTP:** `GET /pgatour/tournaments/{year}/{slug}/{id}/tee-times`
- **What:** Get PGA Tour tournament tee times. Returns all native rounds, groups and professional player identities with source tee times and timezone. Supply canonical year, slug and full tournament ID from tournament-link discovery. Other tours and team-event variants are not qualified by this local contract.
- **Params:** `id` (string, **required**) — Full native main-tour tournament ID, for example R2026457; `slug` (string, **required**) — Canonical main-tour tournament URL slug from schedule; `year` (string, **required**) — Canonical tournament URL year, matching the full ID

### `pgatour_tournament_weather`

- **HTTP:** `GET /pgatour/tournaments/{year}/{slug}/{id}/weather`
- **What:** Get PGA tournament weather forecast. Returns native hourly and daily forecasts, source conditions, wind, humidity, precipitation and Celsius/Fahrenheit strings. Reads the tournament overview resource without calculating weather values. Use year, slug and full main-tour ID from tournament-link discovery.
- **Params:** `id` (string, **required**) — Complete main-tour tournament ID; `slug` (string, **required**) — Native tournament URL slug from link discovery; `year` (string, **required**) — Four-digit native tournament URL year
