# wta-tennis-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**28 endpoints across 1 platform group(s).**

## WTA (28)

### `wta_coach`

- **HTTP:** `GET /wta/coaches/{id}`
- **What:** Get a WTA coach profile. Returns the native coach profile, including the players coached with their dates. Unknown IDs return 404.
- **Params:** `id` (integer, **required**) — Native coach ID from the coach directory

### `wta_coaches`

- **HTTP:** `GET /wta/coaches`
- **What:** List the WTA coach directory. Returns one native page of the WTA coach directory with its pageInfo: each coach's id, names, country, birth date and place, headshot, biography, career dates and metadata, ordered by last name. Every published field is kept.
- **Params:** `page` (integer, optional) — Zero-based native page; `page_size` (integer, optional) — Native page size; `sort` (string, optional) — Last-name order

### `wta_countries`

- **HTTP:** `GET /wta/countries`
- **What:** Discover WTA ranking country and region codes. Returns the source codes and labels used by player rankings. ALL omits the nationality filter. Team race rankings do not have a country selector.
- **Params:** _none_

### `wta_match_point_by_point`

- **HTTP:** `GET /wta/tournaments/{group_id}/{year}/matches/{match_id}/point-by-point`
- **What:** Read the point-by-point record of one WTA match. Returns the native point-by-point record of one match as published: match status, contestants and every point with its number, set and game, server, winner, timestamp and the score after the point, including tie-break scores. A match without a record is a 404. The match ID comes from the MatchID field of the tournament matches feed and is matched case-insensitively.
- **Params:** `group_id` (integer, **required**) — Native tournament group ID from the calendar; `match_id` (string, **required**) — Native match ID such as LS010 from the tournament matches feed MatchID field; `year` (integer, **required**) — Native season from tournament season discovery

### `wta_match_states`

- **HTTP:** `GET /wta/match-states`
- **What:** Discover WTA match-feed state selectors. Lists the accepted native state query values and labels. Query states U,L,C differ from raw response MatchState values; response values are retained unchanged.
- **Params:** _none_

### `wta_match_stats`

- **HTTP:** `GET /wta/tournaments/{group_id}/{year}/matches/{match_id}/stats`
- **What:** Read the per-set statistics of one WTA match. Returns the native statistics rows of one match as published: one row for the whole match (setnum 0) and one per set, with aces, double faults, points played and won on the first serve, points won on serve, break points played and converted, service games played and total points won for each side (suffix a and b), plus the event and match identity. A match the source holds no statistics for (unknown, not yet played or not tracked) is a 404. The match ID comes from the MatchID field of the tournament matches feed and is matched case-insensitively.
- **Params:** `group_id` (integer, **required**) — Native tournament group ID from the calendar; `match_id` (string, **required**) — Native match ID such as LS010 from the tournament matches feed MatchID field; `year` (integer, **required**) — Native season from tournament season discovery

### `wta_player`

- **HTTP:** `GET /wta/players/{id}`
- **What:** Get a WTA player's identity. Returns the native player record: id, first/last/full name, country code, date of birth and metadata. Unknown IDs return 404.
- **Params:** `id` (integer, **required**) — Native WTA player ID

### `wta_player_detailed`

- **HTTP:** `GET /wta/players/{id}/detailed`
- **What:** Get a WTA player's full profile. Returns the native detailed profile: the player record plus the complete published biography (career highlights, titles, win/loss records, rankings, prize money, physical and equipment details, residence, social links). Every source field is kept. Unknown IDs return 404.
- **Params:** `id` (integer, **required**) — Native WTA player ID

### `wta_player_head_to_head`

- **HTTP:** `GET /wta/players/{id}/head-to-head/{opponent_id}`
- **What:** Get the WTA head-to-head of two players. Returns the native head-to-head: both players' full biographies, the win/loss summary and every meeting with tournament, round, score, seeds, ranks and points. sort, surface and finals_only are native filters. An unknown player returns 404; two players who never met return an empty summary and meeting list.
- **Params:** `finals_only` (boolean, optional) — true counts only meetings in finals; `id` (integer, **required**) — Native WTA player ID; `opponent_id` (integer, **required**) — Native WTA player ID of the opponent; `sort` (string, optional) — Meeting order; `surface` (string, optional) — Surface filter

### `wta_player_matches`

- **HTTP:** `GET /wta/players/{id}/matches`
- **What:** Get a WTA player's match history. Returns one native page of a player's match history, each match with tournament context, round, score, opponent and partner, seeds, ranks, entry types, points and prize money. Filters are native: type, year, tournament_group_id, surface and finals_only. The resource has no pageInfo; an exhausted page returns an empty matches list.
- **Params:** `finals_only` (boolean, optional) — true returns finals only; `id` (integer, **required**) — Native WTA player ID; `page` (integer, optional) — Zero-based native page; `page_size` (integer, optional) — Native page size; `sort` (string, optional) — Date order; `surface` (string, optional) — Surface filter; `tournament_group_id` (integer, optional) — Tournament group ID from tournament-groups or the calendar; `type` (string, optional) — Singles or doubles; `year` (integer, optional) — Four-digit season filter

### `wta_player_performance`

- **HTTP:** `GET /wta/players/{id}/performance`
- **What:** Get a WTA player's performance summary. Returns the native career and year-to-date summary: singles/doubles wins, losses, titles and tournaments played, plus WTA 125 and ITF title counts, with the source's own key spelling. Takes no query parameters.
- **Params:** `id` (integer, **required**) — Native WTA player ID

### `wta_player_ranking_history`

- **HTTP:** `GET /wta/players/{id}/ranking-history`
- **What:** Get a WTA player's ranking history. Returns the native ranking history: weeklyRankings (singles, doubles and race ranks per publication), yearlyRankings (year-end ranks) and topRankingsYearByYear (best rank per year). from/to bound the window and aggregation selects which collections are filled; an unselected collection comes back empty.
- **Params:** `aggregation` (array, optional) — Unique comma-separated native aggregations; omitted fills all three; `from` (string, optional) — Inclusive YYYY-MM-DD start; `id` (integer, **required**) — Native WTA player ID; `to` (string, optional) — Inclusive YYYY-MM-DD end

### `wta_player_records`

- **HTTP:** `GET /wta/players/{id}/records`
- **What:** Get a WTA player's career records. Returns the native career records: byTournamentLevel, byTournament and bySurface, each with matches played, wins, losses, win percentage, titles, finals and best result. type, surface and level are native filters. The full record is large (about 150 KB).
- **Params:** `id` (integer, **required**) — Native WTA player ID; `level` (string, optional) — Native tournament level; `surface` (string, optional) — Surface filter; `type` (string, optional) — Singles or doubles; omitted combines both

### `wta_player_search`

- **HTTP:** `GET /wta/players/search`
- **What:** Search the WTA player directory. Returns one native page of the WTA player directory with its pageInfo. name is matched by the source against first, last and full names (case-insensitive, Unicode spellings matched); nationality takes a code from country discovery; sort orders by last name. Rows keep every published field, including date of birth. Use the returned id with the other player routes.
- **Params:** `nationality` (string, optional) — WTA country code from /wta/countries; ALL omits the filter; `page` (integer, optional) — Zero-based native page; `page_size` (integer, optional) — Native page size; `q` (string, optional) — Player name text, e.g. Sabalenka; sent to the source as name; `sort` (string, optional) — Last-name order

### `wta_player_tournament_groups`

- **HTTP:** `GET /wta/players/{id}/tournament-groups`
- **What:** List the WTA tournaments a player has played. Returns the native list of tournament groups (id, name, level, metadata) the player has played, optionally for one season. These ids feed tournament_group_id on the match history and the tournament routes.
- **Params:** `id` (integer, **required**) — Native WTA player ID; `year` (integer, optional) — Four-digit season filter

### `wta_player_year`

- **HTTP:** `GET /wta/players/{id}/year/{year}`
- **What:** Get a WTA player's season statistics. Returns the native season statistics for one player and year: serve/return counts and percentages, match count, ranks and the tour-wide AggregateData averages/maxima/minima. surface and finals_only are native filters. A season without statistics returns the player with no stats object.
- **Params:** `finals_only` (boolean, optional) — true restricts the statistics to finals; `id` (integer, **required**) — Native WTA player ID; `surface` (string, optional) — Surface filter; `year` (integer, **required**) — Four-digit season

### `wta_rankings`

- **HTTP:** `GET /wta/rankings/{view}`
- **What:** Get WTA player or team rankings. Returns native ranks, points, tournament counts, movement and player identity, with every other published player field (dateOfBirth, metadata) returned unchanged. Player views preserve the actual published rankedAt value. Team rows retain both players and do not fabricate a ranking date.
- **Params:** `at` (string, optional) — Requested date YYYY-MM-DD; player views only; omission uses latest publication; `country` (string, optional) — WTA code from country discovery; player views only; ALL omits nationality; `page` (integer, optional) — Zero-based native page; page * page_size must stay below 5000; `page_size` (integer, optional) — API page size, 1 to 50; `sort` (string, optional) — Sort direction; defaults to asc for players or desc for teams; `type` (string, optional) — Native sort key; supported values depend on view; `view` (string, **required**) — Native ranking view

### `wta_season_stats`

- **HTTP:** `GET /wta/season-stats/{year}/{metric}`
- **What:** Read a WTA season statistics table. Reads the native statistics resource for one source-menu year and statistic. Preserves every published player row and statistic value, including nulls; no percentage, rank or position is computed. Use season-stats/options for the current statistics years, which differ from calendar years. page is native zero-based paging; page_size maps to native pageSize. Defaults match the native list: page 0, size 20, sort asc. No player-name, surface or tournament filter is offered by this resource.
- **Params:** `metric` (string, **required**) — Native statistic used to order the full table; `page` (integer, optional) — Native zero-based page; `page_size` (integer, optional) — Native pageSize; bounded to 1..100; `sort` (string, optional) — Native direction; `year` (integer, **required**) — Native statistics year from season-stats/options

### `wta_season_stats_options`

- **HTTP:** `GET /wta/season-stats/options`
- **What:** Discover WTA season statistics options. Returns current native statistics years and complete supported statistic/direction choices. The statistics hub supplies its current year and canonical table link, and that table supplies the year menu and serving/returning metric choices. Years refresh automatically through a five-minute metadata cache; calendar-year availability is not substituted. Takes no query parameters.
- **Params:** _none_

### `wta_tournament`

- **HTTP:** `GET /wta/tournaments/{group_id}/{year}`
- **What:** Read a WTA tournament season. Returns the tournament's native season metadata, live scoring identifier, announcements, group metadata and published singles/doubles champions with every published player field (dateOfBirth, metadata). Group and season-specific levels remain separate. Use the tournament calendar and season discovery for IDs and years.
- **Params:** `group_id` (integer, **required**) — Native tournament group ID from the calendar; `year` (integer, **required**) — Native season from tournament season discovery

### `wta_tournament_draws`

- **HTTP:** `GET /wta/tournaments/{group_id}/{year}/draws`
- **What:** Read a WTA tournament draw resource. Returns all event draws published in the native tournament resource, including available singles, doubles and qualifying draws. Decodes the native nested JSON into objects while preserving field case, cardinality, scores, seeds, byes, groups and source round data. Native null draw data remains null. Every published field is returned, including each event's supervisor details and the tournament announcements; the payload can be several hundred KB. UI tab/round choices do not add server filters or computed bracket advancement.
- **Params:** `group_id` (integer, **required**) — Native tournament group ID from the calendar; `year` (integer, **required**) — Native season from tournament season discovery

### `wta_tournament_matches`

- **HTTP:** `GET /wta/tournaments/{group_id}/{year}/matches`
- **What:** Read a WTA tournament match-feed snapshot. Returns all rows in the published native response with professional match, score, timing and participant fields. Optional states is a unique CSV of U,L,C from match-state discovery. No local date/type filtering, sorting, bracket updates or incremental cursor is added. Raw MatchState codes and padded EventID/MatchID strings are preserved, and every published field is returned, including BinPacketBase64 (null for a finished match, a base64 packet for a live one) and the tournament announcements and group metadata.
- **Params:** `group_id` (integer, **required**) — Native tournament group ID from the calendar; `states` (string, optional) — Unique comma-separated native query states U,L,C; omit for the source default; `year` (integer, **required**) — Native season from tournament season discovery

### `wta_tournament_order_of_play`

- **HTTP:** `GET /wta/tournaments/{group_id}/{year}/order-of-play`
- **What:** Read a WTA tournament order of play. Decodes the whole native order-of-play resource into structured objects, preserving source days, courts, match order, participant structures, display/ISO dates and court UTC offsets. Native null schedules remain null. Every published field is returned, including the tournament officials, referees, supervisors and per-match official IDs. No generated calendar, latest-day calculation or timezone conversion is performed.
- **Params:** `group_id` (integer, **required**) — Native tournament group ID from the calendar; `year` (integer, **required**) — Native season from tournament season discovery

### `wta_tournament_players`

- **HTTP:** `GET /wta/tournaments/{group_id}/{year}/players`
- **What:** Read a WTA tournament's published entry list. Returns every published event and entry in source order, preserving singles, doubles teams, qualifying entries, string seeds and native status flags. Every published participant field (ID, names, country code, dateOfBirth, metadata) is returned. The native tournament context is validated before accepting this context-less roster resource. No draw reconciliation, active-player filtering or inferred winner status is added.
- **Params:** `group_id` (integer, **required**) — Native tournament group ID from the calendar; `year` (integer, **required**) — Native season from tournament season discovery

### `wta_tournament_seasons`

- **HTTP:** `GET /wta/tournament-seasons`
- **What:** Discover WTA tournament calendar seasons. Returns every season currently offered by the tournament calendar, preserving source order. Historical calendar availability does not imply ranking-date availability.
- **Params:** _none_

### `wta_tournament_standings`

- **HTTP:** `GET /wta/tournaments/{group_id}/{year}/standings`
- **What:** Read a WTA tournament's group-stage standings resource. Returns the native standings resource: the tournament season context and standingInfo. Every season sampled on 2026-11-28 (WTA Finals 2019-2026, BJK Cup 2019) published standingInfo null; a non-null value is passed through unchanged. Use the tournament calendar and season discovery for IDs and years.
- **Params:** `group_id` (integer, **required**) — Native tournament group ID from the calendar; `year` (integer, **required**) — Native season from tournament season discovery

### `wta_tournament_winners`

- **HTTP:** `GET /wta/tournaments/{group_id}/winners`
- **What:** List a WTA tournament's champions by season. Returns the native champions list of one tournament group, newest season first: each season's tournament metadata with the singles champion and doubles team (player records and seeds). year narrows it to one season; a season without champions returns 404.
- **Params:** `group_id` (integer, **required**) — Native tournament group ID from the calendar; `year` (integer, optional) — Four-digit season filter

### `wta_tournaments`

- **HTTP:** `GET /wta/tournaments`
- **What:** Get WTA tournament calendar events. Returns one native page of up to100 events for a discovered calendar season, including lower tiers when no level is supplied. Level and surface filter the upstream resource. Event levels can differ from tournament-group defaults. Raw pageInfo is preserved even when numPages is zero with additional entries. Every other field the source publishes on an event (liveScoringId, announcements, group metadata, winners with each player's dateOfBirth and metadata) is returned unchanged next to the typed fields.
- **Params:** `from` (string, optional) — Inclusive YYYY-MM-DD start, required with to when season omitted; `level` (array, optional) — Native season-specific levels, comma-separated OR; `page` (integer, optional) — Zero-based native page; `page_size` (integer, optional) — Positive native page size, default100; source caps at100; `season` (integer, optional) — Season from discovery; mutually exclusive with from/to; `surface` (array, optional) — Native court surfaces, comma-separated OR; `to` (string, optional) — Inclusive YYYY-MM-DD end, required with from when season omitted
