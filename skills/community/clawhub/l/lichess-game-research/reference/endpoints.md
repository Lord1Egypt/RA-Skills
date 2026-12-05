# lichess-game-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**7 endpoints across 1 platform group(s).**

## Lichess (7)

### `lichess_broadcast`

- **HTTP:** `GET /lichess/broadcast`
- **What:** Get a Lichess broadcast tournament. Returns one official broadcast tournament by its eight-character ID: tour metadata and description, every round with its ID, slug, start time and state, the default round ID, and player photos keyed by FIDE ID. Requests use the shared cross-replica serial gate and honor Lichess's 60-second minimum cooldown after HTTP 429.
- **Params:** `id` (string, **required**) — Eight-character broadcast tournament ID

### `lichess_broadcast_round_pgn`

- **HTTP:** `GET /lichess/broadcast/round/pgn`
- **What:** Export a Lichess broadcast round as PGN. Returns the PGN of every game in one broadcast round, with the number of games. clocks and comments (both default true) control the [%clk] and analysis comments. The export is bounded by the service's 8 MB response cap. Requests use the shared cross-replica serial gate and honor Lichess's 60-second minimum cooldown after HTTP 429.
- **Params:** `clocks` (boolean, optional) — Include clock comments; source default true; `comments` (boolean, optional) — Include analysis comments; source default true; `id` (string, **required**) — Eight-character broadcast round ID

### `lichess_broadcasts`

- **HTTP:** `GET /lichess/broadcasts`
- **What:** List official Lichess broadcasts. Returns official broadcasts as source JSON records (tour, rounds, group, default round), active ones first sorted by tier, then finished ones by most recent sync, bounded by nb (1 through 100, default 20). live restricts the list to broadcasts with a round in progress and html converts each description from markdown to HTML. Requests use the shared cross-replica serial gate and honor Lichess's 60-second minimum cooldown after HTTP 429.
- **Params:** `html` (boolean, optional) — Convert each description from markdown to HTML; `live` (boolean, optional) — Only broadcasts with a round in progress; `nb` (integer, optional) — Number of broadcasts, 1 through 100; default 20

### `lichess_broadcasts_search`

- **HTTP:** `GET /lichess/broadcasts/search`
- **What:** Search Lichess broadcasts. Searches Lichess's official broadcast tournaments by free-text term and returns the source paginated results (24 per page, pages 1 through 20) with tour and round records. Requests use the shared cross-replica serial gate and honor Lichess's 60-second minimum cooldown after HTTP 429.
- **Params:** `page` (integer, optional) — Source page 1 through 20; default 1; `q` (string, **required**) — Search term

### `lichess_game`

- **HTTP:** `GET /lichess/game`
- **What:** Export one Lichess game. Returns one game by ID as a source JSON record with players, ratings, status, winner, clock, moves, opening and analysis summary. Accepts the 8-character game ID or the 12-character full ID. Ongoing games are delayed by three moves. Flags choose the moves, full PGN, tags, clocks, evaluations, accuracy, opening, division and annotations. Person-level records (usernames, names, ratings) are returned as published under the maintainer's 2026-11-23 approval. Requests use the shared cross-replica serial gate and honor Lichess's 60-second minimum cooldown after HTTP 429.
- **Params:** `accuracy` (boolean, optional) — Include accuracy percent when available; source default false; `clocks` (boolean, optional) — Include clock times; source default true; `division` (boolean, optional) — Include the middlegame and endgame plies; source default true; `evals` (boolean, optional) — Include analysis evaluations when available; source default true; `id` (string, **required**) — Lichess game ID: 8 characters, or the 12-character full ID; `literate` (boolean, optional) — Insert textual annotations into the pgn field; source default false; `moves` (boolean, optional) — Include the moves; source default true; `opening` (boolean, optional) — Include the opening name; source default true; `pgnInJson` (boolean, optional) — Include the full PGN in a pgn field; source default false; `tags` (boolean, optional) — Include the PGN tags in the pgn field; source default true

### `lichess_user_games`

- **HTTP:** `GET /lichess/user/games`
- **What:** Export games of a Lichess user. Exports a user's games as source JSON records, newest first, bounded by max (1 through 100, default 20). Filters narrow by time (since and until epoch milliseconds), opponent (vs), rated or casual, speed or variant (perfType, one or more comma-separated values), color, computer analysis and ongoing or finished state; flags add the full PGN, clocks, evaluations, accuracy, opening, division, annotations and the last FEN. The anonymous source stream is throttled to 20 games per second. Person-level records (usernames, names, ratings) are returned as published under the maintainer's 2026-11-23 approval. Requests use the shared cross-replica serial gate and honor Lichess's 60-second minimum cooldown after HTTP 429.
- **Params:** `accuracy` (boolean, optional) — Include each player's accuracy percent when available; source default false; `analysed` (boolean, optional) — true for games with a computer analysis only, false for games without; `clocks` (boolean, optional) — Include clock times in a clocks field; source default false; `color` (string, optional) — Only games the user played as this color; `division` (boolean, optional) — Include the plies that mark the start of the middlegame and endgame; source default false; `evals` (boolean, optional) — Include analysis evaluations in an analysis field when available; source default false; `finished` (boolean, optional) — Include finished games; false returns ongoing games only; source default true; `lastFen` (boolean, optional) — Include the X-FEN of the last position; source default false; `literate` (boolean, optional) — Insert textual annotations into the pgn field; source default false; `max` (integer, optional) — Number of games, 1 through 100; default 20; `moves` (boolean, optional) — Include the moves; source default true; `ongoing` (boolean, optional) — Include ongoing games, delayed by 3 to 60 seconds; source default false; `opening` (boolean, optional) — Include the opening name; source default false; `perfType` (string, optional) — One or more comma-separated speeds or variants: ultraBullet, bullet, blitz, rapid, classical, correspondence, chess960, crazyhouse, antichess, atomic, horde, kingOfTheHill, racingKings, threeCheck; `pgnInJson` (boolean, optional) — Include the full PGN in a pgn field of each game; source default false; `rated` (boolean, optional) — true for rated games only, false for casual games only; `since` (integer, optional) — Earliest game time as epoch milliseconds, at least 1356998400070; `sort` (string, optional) — Sort order; the source default is dateDesc; `tags` (boolean, optional) — Include the PGN tags in the pgn field; source default true; `until` (integer, optional) — Latest game time as epoch milliseconds, at least 1356998400070; `username` (string, **required**) — Lichess username whose games are exported; `vs` (string, optional) — Only games played against this opponent username

### `lichess_user_rating_history`

- **HTTP:** `GET /lichess/user/rating-history`
- **What:** Get a Lichess user's rating history. Returns one user's rating history per perf as the source's [year, month (0-based), day, rating] points. Users without rated history return an empty list. Person-level records (usernames, names, ratings) are returned as published under the maintainer's 2026-11-23 approval. Requests use the shared cross-replica serial gate and honor Lichess's 60-second minimum cooldown after HTTP 429.
- **Params:** `username` (string, **required**) — Lichess username
