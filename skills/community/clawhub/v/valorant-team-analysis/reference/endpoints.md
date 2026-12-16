# valorant-team-analysis — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**4 endpoints across 1 platform group(s).**

## VLR (4)

### `vlr_rankings`

- **HTTP:** `GET /vlr/rankings`
- **What:** VLR.gg Valorant team rankings by region. Returns VLR.gg's team ranking for one region: rank, team, country, rating, record, streak, earnings and last match. `region` is one of north-america, europe, brazil, asia-pacific, korea, china, japan, la-s, la-n, oceania, mena, gc, collegiate. `limit` returns the top 1 to 250 teams (default 50).
- **Params:** `limit` (integer, optional) — Number of top teams to return, 1 to 250; defaults to 50; `region` (string, optional) — Ranking region; one of north-america, europe, brazil, asia-pacific, korea, china, japan, la-s, la-n, oceania, mena, gc, collegiate; defaults to north-america

### `vlr_team`

- **HTTP:** `GET /vlr/team`
- **What:** VLR.gg Valorant team profile and roster. Returns one VLR.gg team: name, tag, country, links, the roster (players with captain flag, plus coach, manager and analyst staff, each with a player id) and recent matches with scores and results, plus related news. Use vlr-player with a roster `id`.
- **Params:** `id` (string, **required**) — Numeric VLR team id from vlr-rankings, vlr-event or vlr-match

### `vlr_team_maps`

- **HTTP:** `GET /vlr/team-maps`
- **What:** VLR.gg Valorant team map win rates. Returns a team's per-map record from VLR.gg: maps played, win percent, wins and losses, plus attack-side and defense-side round win percent, rounds won and lost and first-round counts. Use it to compare map strengths; vlr-team-matches lists the underlying matches.
- **Params:** `id` (string, **required**) — Numeric VLR team id from vlr-rankings, vlr-event or vlr-match

### `vlr_team_matches`

- **HTTP:** `GET /vlr/team-matches`
- **What:** VLR.gg Valorant team match history. Returns a team's complete match history from VLR.gg, 50 per page, newest first: event, stage, opponent, series score, win or loss and date. Use vlr-match with a returned `id` for map detail, or vlr-team for the roster.
- **Params:** `group` (string, optional) — Match group; one of completed (default), upcoming; `id` (string, **required**) — Numeric VLR team id from vlr-rankings, vlr-event or vlr-match; `page` (integer, optional) — 1-based page number; defaults to 1
