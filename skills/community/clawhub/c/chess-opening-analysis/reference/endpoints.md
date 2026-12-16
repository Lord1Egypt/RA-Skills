# chess-opening-analysis — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**2 endpoints across 1 platform group(s).**

## Chess.com (2)

### `chesscom_player_game_archives`

- **HTTP:** `GET /chesscom/player/{username}/games/archives`
- **What:** List a player’s monthly game archives. Returns the monthly archive URLs Chess.com publishes for one caller-selected player. The route does not follow or collect those archives. This standalone service is not affiliated with Chess.com. Do not use these results for AI model training or dataset creation.
- **Params:** `username` (string, **required**) — Chess.com username

### `chesscom_player_game_month`

- **HTTP:** `GET /chesscom/player/{username}/games/archive/{year}/{month}`
- **What:** Get a monthly player game archive. Returns one source-native archive for the caller-selected player, year and month. This standalone service is not affiliated with Chess.com. Do not use these results for AI model training or dataset creation.
- **Params:** `month` (string, **required**) — Game-end month, 1 through 12; `username` (string, **required**) — Chess.com username; `year` (string, **required**) — Four-digit game-end year
