# speedrun-record-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**10 endpoints across 1 platform group(s).**

## Speedrun.com (10)

### `speedrun_catalog`

- **HTTP:** `GET /speedrun/catalogs/{kind}`
- **What:** Discover Speedrun.com filter catalogs. Reads anonymous Speedrun.com v1 metadata and preserves native opaque identifiers, run context and pagination. Source attribution: Speedrun.com.
- **Params:** `kind` (string, **required**) — Native metadata collection; `max` (integer, optional) — Native page size from 1 to 200; `offset` (integer, optional) — Native zero-based result offset

### `speedrun_categories`

- **HTTP:** `GET /speedrun/games/{id}/categories`
- **What:** Get native game categories. Reads anonymous Speedrun.com v1 metadata and preserves native opaque identifiers, run context and pagination. Source attribution: Speedrun.com.
- **Params:** `direction` (string, optional) — Native order direction; `embed` (array, optional) — Metadata embeds; `id` (string, **required**) — Native opaque alphanumeric game ID; `miscellaneous` (boolean, optional) — Source miscellaneous selector; explicit false preserved; `orderby` (string, optional) — Native category order

### `speedrun_category_variables`

- **HTTP:** `GET /speedrun/categories/{id}/variables`
- **What:** Get Speedrun category variables. Returns complete native category variables and context. Use game/category/level discovery IDs, not mutable abbreviations. Metadata embeds preserve their native wrappers; account/profile embeds are excluded. Records count places and preserve ties, empty boards and native pagination. Variable resources return every applicable value and its source scope.
- **Params:** `direction` (string, optional) — Native order direction; `embed` (array, optional) — Native metadata embeds, comma-separated; `id` (string, **required**) — Native category ID, opaque alphanumeric; `orderby` (string, optional) — Native contextual order

### `speedrun_game_leaderboard`

- **HTTP:** `GET /speedrun/leaderboards/{game}/category/{category}`
- **What:** Get a Speedrun full-game leaderboard. Returns native places, tied runs and game/category/level context. top counts places, not runs. IDs come from game/category/level discovery; platform/region use catalog discovery. Game variables expose value IDs and scope; requested variables are checked against this board's native applicable-variable embedding. No local ranking or synthetic pagination is performed.
- **Params:** `category` (string, **required**) — Native category ID appropriate to this board; `date` (string, optional) — Run date cutoff YYYY-MM-DD; `embed` (array, optional) — Native metadata embeds; `emulators` (boolean, optional) — Omit for both; true for emulators, false for real devices; `game` (string, **required**) — Native game ID; `platform` (string, optional) — Native platform ID from catalogs; `region` (string, optional) — Native region ID from catalogs; `timing` (string, optional) — Native timing method; omission uses source default; `top` (integer, optional) — Top places, 1–200; API response-budget limit, ties can return more runs; `variables` (string, optional) — JSON object mapping native variable IDs to value IDs; `video_only` (boolean, optional) — Require a video when true; omission uses source default

### `speedrun_games`

- **HTTP:** `GET /speedrun/games`
- **What:** Search Speedrun.com games. Reads anonymous Speedrun.com v1 metadata and preserves native opaque identifiers, run context and pagination. Source attribution: Speedrun.com.
- **Params:** `_bulk` (boolean, optional) — Native compact page mode, max up to1000; disables embeds; `abbreviation` (string, optional) — Exact native abbreviation; `developer` (string, optional) — Native developer ID from catalog; `direction` (string, optional) — Native order direction; `embed` (array, optional) — Native metadata embeds; `engine` (string, optional) — Native engine ID from catalog; `gametype` (string, optional) — Game-type ID from the gametypes catalog; `genre` (string, optional) — Native genre ID from catalog; `max` (integer, optional) — Native page size1–200, or1–1000 with _bulk=true; `name` (string, optional) — Native game name search; `offset` (integer, optional) — Native zero-based result offset; `orderby` (string, optional) — Native game order; similarity requires name; `platform` (string, optional) — Platform ID from the platforms catalog; `publisher` (string, optional) — Native publisher ID from catalog; `region` (string, optional) — Region ID from the regions catalog; `released` (integer, optional) — Native release year, including0 for unknown; `romhack` (boolean, optional) — Legacy inclusion: true only typed games, false only untyped; omission includes both

### `speedrun_level_categories`

- **HTTP:** `GET /speedrun/levels/{id}/categories`
- **What:** Get Speedrun level categories. Returns complete native level categories and context. Use game/category/level discovery IDs, not mutable abbreviations. Metadata embeds preserve their native wrappers; account/profile embeds are excluded. Records count places and preserve ties, empty boards and native pagination. Variable resources return every applicable value and its source scope.
- **Params:** `direction` (string, optional) — Native order direction; `embed` (array, optional) — Native metadata embeds, comma-separated; `id` (string, **required**) — Native level ID, opaque alphanumeric; `miscellaneous` (boolean, optional) — Select source miscellaneous flag, preserving explicit false; `orderby` (string, optional) — Native contextual order

### `speedrun_level_leaderboard`

- **HTTP:** `GET /speedrun/leaderboards/{game}/level/{level}/{category}`
- **What:** Get a Speedrun individual-level leaderboard. Returns native places, tied runs and game/category/level context. top counts places, not runs. IDs come from game/category/level discovery; platform/region use catalog discovery. Game variables expose value IDs and scope; requested variables are checked against this board's native applicable-variable embedding. No local ranking or synthetic pagination is performed.
- **Params:** `category` (string, **required**) — Native category ID appropriate to this board; `date` (string, optional) — Run date cutoff YYYY-MM-DD; `embed` (array, optional) — Native metadata embeds; `emulators` (boolean, optional) — Omit for both; true for emulators, false for real devices; `game` (string, **required**) — Native game ID; `level` (string, **required**) — Native level ID from game level discovery; `platform` (string, optional) — Native platform ID from catalogs; `region` (string, optional) — Native region ID from catalogs; `timing` (string, optional) — Native timing method; omission uses source default; `top` (integer, optional) — Top places, 1–200; API response-budget limit, ties can return more runs; `variables` (string, optional) — JSON object mapping native variable IDs to value IDs; `video_only` (boolean, optional) — Require a video when true; omission uses source default

### `speedrun_level_variables`

- **HTTP:** `GET /speedrun/levels/{id}/variables`
- **What:** Get Speedrun level variables. Returns complete native level variables and context. Use game/category/level discovery IDs, not mutable abbreviations. Metadata embeds preserve their native wrappers; account/profile embeds are excluded. Records count places and preserve ties, empty boards and native pagination. Variable resources return every applicable value and its source scope.
- **Params:** `direction` (string, optional) — Native order direction; `embed` (array, optional) — Native metadata embeds, comma-separated; `id` (string, **required**) — Native level ID, opaque alphanumeric; `orderby` (string, optional) — Native contextual order

### `speedrun_levels`

- **HTTP:** `GET /speedrun/games/{id}/levels`
- **What:** Get native game levels. Reads anonymous Speedrun.com v1 metadata and preserves native opaque identifiers, run context and pagination. Source attribution: Speedrun.com.
- **Params:** `direction` (string, optional) — Native order direction; `embed` (array, optional) — Metadata embeds; `id` (string, **required**) — Native opaque alphanumeric game ID; `orderby` (string, optional) — Native level order

### `speedrun_run`

- **HTTP:** `GET /speedrun/runs/{id}`
- **What:** Read native Speedrun run metadata. Returns one native run's game/category/level identity, timestamps, timing values, status and attribution references. Native nulls and metadata embed wrappers remain intact. Freeform comments/reviewer/video text, split content and embedded rules/community/media fields are excluded; media and account/profile resources are not fetched. A native404 is not an empty success.
- **Params:** `embed` (array, optional) — Native metadata embeds, comma-separated; `id` (string, **required**) — Opaque native run ID from runs, records or leaderboards
