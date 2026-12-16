# gta6-vehicle-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**3 endpoints across 1 platform group(s).**

## GTABase (3)

### `gtabase_database`

- **HTTP:** `GET /gtabase/database`
- **What:** Read a GTABase database. Returns every public record from a GTABase game database page, together with the filter field definitions used by that page's own client-side controls. Section paths are listed by /gtabase/sections. Record attributes preserve the source's values; this endpoint does not apply server-side filtering.
- **Params:** `game` (string, **required**) — Game hub.; `section` (string, **required**) — Exact same-host page path from /gtabase/sections, such as /grand-theft-auto-v/vehicles/.

### `gtabase_database_item`

- **HTTP:** `GET /gtabase/item`
- **What:** Read a GTABase database item. Returns public item detail from the exact path in a database record's url field, including visible text and markup, authorship/date metadata, categories, tags, media, and links.
- **Params:** `game` (string, **required**) — Game hub.; `path` (string, **required**) — Item detail path from /gtabase/database records.

### `gtabase_sections`

- **HTTP:** `GET /gtabase/sections`
- **What:** List GTABase game sections. Returns the live navigation links for every GTABase game hub with a typed REST/MCP route target per path. Only validated feed pages point to /gtabase/database, static map pages to /gtabase/map-guide, and the GTA 6 interactive map to /gtabase/map. Other public content paths point to /gtabase/guide. guide_index explicitly reports available or unavailable for this game without an extra upstream request.
- **Params:** `game` (string, **required**) — Game hub.
