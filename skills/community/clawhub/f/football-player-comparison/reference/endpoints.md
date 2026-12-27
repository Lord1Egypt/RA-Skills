# football-player-comparison — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**4 endpoints across 1 platform group(s).**

## FotMob (4)

### `fotmob_match`

- **HTTP:** `GET /fotmob/match`
- **What:** FotMob mobile match facts. Returns the Android app match-facts bundle for one match id. JSON sections are decoded under sections; compact upstream sections such as the lineup text, event feed, and head-to-head rows are preserved under raw_sections.
- **Params:** `id` (string, **required**) — Numeric FotMob match id

### `fotmob_player`

- **HTTP:** `GET /fotmob/player`
- **What:** FotMob mobile player profile. Returns the Android app player profile bundle for one player id, preserving the upstream JSON. The profile includes identity, team membership, season overview, trophies, traits and career fields supplied by the app.
- **Params:** `id` (string, **required**) — Numeric FotMob player id

### `fotmob_player_matches`

- **HTTP:** `GET /fotmob/player-matches`
- **What:** FotMob mobile player match history. Returns one page of the Android app player match-history records, preserving the upstream JSON. Empty league_id/team_id become all/all; before is the numeric cursor from a previous response.
- **Params:** `before` (string, optional) — Numeric timestamp cursor from a previous response; `league_id` (string, optional) — Numeric league filter or all; defaults to all; `player_id` (string, **required**) — Numeric FotMob player id; `team_id` (string, optional) — Numeric team filter or all; defaults to all

### `fotmob_search`

- **HTTP:** `GET /fotmob/search`
- **What:** FotMob mobile search suggestions. Returns the Android app grouped search suggestions for a free-form term. The upstream response is preserved under data; groups can include matchSuggest, teamSuggest, leagueSuggest, and squadMemberSuggest, and a query with no results returns total 0 with no groups.
- **Params:** `term` (string, **required**) — Search phrase, 1 to 50 characters
