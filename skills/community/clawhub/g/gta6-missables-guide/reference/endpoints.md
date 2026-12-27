# gta6-missables-guide — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**3 endpoints across 1 platform group(s).**

## GTABase (3)

### `gtabase_guide`

- **HTTP:** `GET /gtabase/guide`
- **What:** Read a GTABase guide. Returns a public GTABase article page's visible text and markup, with author/date, breadcrumb category, tag, media and link metadata when present. Paths come from /gtabase/guides, /gtabase/news or /gtabase/games.
- **Params:** `path` (string, **required**) — GTABase article path from /gtabase/guides.

### `gtabase_guides`

- **HTTP:** `GET /gtabase/guides`
- **What:** List GTABase guides. Returns article links from a game's GTABase guide index and the page links GTABase publishes. Use /gtabase/guide with a returned path to read an article. No additional topic or tag filters are applied.
- **Params:** `game` (string, **required**) — Game hub.; `page` (integer, optional) — Page from GTABase's guide index. Defaults to 1.

### `gtabase_sections`

- **HTTP:** `GET /gtabase/sections`
- **What:** List GTABase game sections. Returns the live navigation links for every GTABase game hub with a typed REST/MCP route target per path. Only validated feed pages point to /gtabase/database, static map pages to /gtabase/map-guide, and the GTA 6 interactive map to /gtabase/map. Other public content paths point to /gtabase/guide. guide_index explicitly reports available or unavailable for this game without an extra upstream request.
- **Params:** `game` (string, **required**) — Game hub.
