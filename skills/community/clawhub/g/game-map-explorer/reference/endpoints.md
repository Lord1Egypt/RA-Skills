# game-map-explorer — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**4 endpoints across 1 platform group(s).**

## Map Genie (4)

### `mapgenie_games`

- **HTTP:** `GET /mapgenie/games`
- **What:** List Map Genie's public games and map catalog. Returns the complete public game catalog from Map Genie's own GET /api/v1/games/ JSON response, including each game's original fields and its nested maps. Use the returned game and map slugs for page discovery, and map IDs for map data, search and heatmap requests. Map availability and premium flags are preserved so restricted maps can be identified.
- **Params:** _none_

### `mapgenie_map_data`

- **HTTP:** `GET /mapgenie/maps/{map_id}/data`
- **What:** Read a map's public POIs, regions, tags and counts. Returns Map Genie's complete public GET /api/v1/maps/{map_id}/data payload, including POIs, regions, routes, tags, map styles and premium-category count metadata (Map Genie sends an empty array when no premium categories exist and an ID-to-count object otherwise). `tagsById` is an ID-keyed object for maps with tags and an empty array for maps with none. The map ID comes from mapgenie_games. Map-level unavailable or premium maps return 404; premium POI bodies are not included by Map Genie's own response.
- **Params:** `map_id` (integer, **required**) — Map ID from mapgenie_games

### `mapgenie_map_page`

- **HTTP:** `GET /mapgenie/games/{game_slug}/maps/{map_slug}`
- **What:** Read a public map's categories and map configuration. Returns the public map page's embedded map configuration, including its complete groups, categories, category flags and map metadata. The game and map slugs come from mapgenie_games. Map-level unavailable or premium maps return 404.
- **Params:** `game_slug` (string, **required**) — Game slug from mapgenie_games; `map_slug` (string, **required**) — Map slug from the selected game's maps

### `mapgenie_map_search`

- **HTTP:** `GET /mapgenie/maps/{map_id}/search`
- **What:** Search locations on one Map Genie map. Runs Map Genie's own map-scoped GET /api/v1/search request and returns its location and note ID arrays. This is not a global game search. Pass a map ID from mapgenie_games; use mapgenie_map_data to resolve returned location IDs. The only search parameter is the upstream free-text query.
- **Params:** `map_id` (integer, **required**) — Map ID from mapgenie_games; `query` (string, **required**) — Map Genie free-text search query
