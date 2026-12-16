# board-game-recommender — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**3 endpoints across 1 platform group(s).**

## BoardGameGeek (3)

### `boardgamegeek_game`

- **HTTP:** `GET /boardgamegeek/game/{id}`
- **What:** Get a BoardGameGeek game's detail, ratings and links. Returns one BoardGameGeek game by its numeric item id: primary and alternate names, player counts, play time, minimum age, description and wiki text, official website, images, and the typed link map (designers, artists, publishers, categories, mechanics, families, expansions, versions, honors). Community ratings, rank lines, poll answers, and ownership/play counters are merged in, and the item's field schema is included. Uses BoardGameGeek's anonymous website JSON API; no token or login is involved.
- **Params:** `id` (string, **required**) — BoardGameGeek game (thing) id, positive integer; Catan is 13

### `boardgamegeek_hotness`

- **HTTP:** `GET /boardgamegeek/hotness`
- **What:** Get BoardGameGeek's current hotness list. Returns the site's ranked hotness list for one object type: games (thing), people or companies, with the object identifier, name, rank position, rank delta since the previous day, year published (games only), short description (games only) and images. The list length is requested with showcount; the source caps it at 50.
- **Params:** `objecttype` (string, optional) — Object type; one of thing (games), person or company; `showcount` (integer, optional) — Requested list length, 1-50; the source caps the list at 50

### `boardgamegeek_recommendations`

- **HTTP:** `GET /boardgamegeek/recommendations/{id}`
- **What:** Get BoardGameGeek recommendations for a game. Returns BoardGameGeek's "fans also like" recommendations for one game: each suggested item's identity, name and image, plus the source's similarity rating, rank, voter count, year published and fan count. An unknown game id yields a valid empty list with count 0 rather than an error.
- **Params:** `id` (string, **required**) — BoardGameGeek game id, positive integer; Catan is 13; `showcount` (integer, optional) — Maximum number of recommendations, 1-50
