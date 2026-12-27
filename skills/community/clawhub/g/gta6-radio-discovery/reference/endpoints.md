# gta6-radio-discovery — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**3 endpoints across 2 platform group(s).**

## GTABase (2)

### `gtabase_guide`

- **HTTP:** `GET /gtabase/guide`
- **What:** Read a GTABase guide. Returns a public GTABase article page's visible text and markup, with author/date, breadcrumb category, tag, media and link metadata when present. Paths come from /gtabase/guides, /gtabase/news or /gtabase/games.
- **Params:** `path` (string, **required**) — GTABase article path from /gtabase/guides.

### `gtabase_sections`

- **HTTP:** `GET /gtabase/sections`
- **What:** List GTABase game sections. Returns the live navigation links for every GTABase game hub with a typed REST/MCP route target per path. Only validated feed pages point to /gtabase/database, static map pages to /gtabase/map-guide, and the GTA 6 interactive map to /gtabase/map. Other public content paths point to /gtabase/guide. guide_index explicitly reports available or unavailable for this game without an extra upstream request.
- **Params:** `game` (string, **required**) — Game hub.

## Spotify (1)

### `spotify_tracks_search`

- **HTTP:** `GET /spotify/tracks/search`
- **What:** Search Spotify tracks. Returns Spotify track search results for a search term. Caller-supplied Spotify bearer or client tokens are not required.
- **Params:** `include_album_pre_releases` (boolean, optional) — Include album pre-release results; `include_audiobooks` (boolean, optional) — Include audiobook context where available; `include_authors` (boolean, optional) — Include authors; `include_episode_content_ratings_v2` (boolean, optional) — Include Spotify episode content ratings v2; `include_pre_releases` (boolean, optional) — Include pre-release results; `limit` (integer, optional) — Track result limit, clamped to 1-50; `number_of_top_results` (integer, optional) — Top result limit, clamped to 1-50; `offset` (integer, optional) — Search offset; `q` (string, **required**) — Search term
