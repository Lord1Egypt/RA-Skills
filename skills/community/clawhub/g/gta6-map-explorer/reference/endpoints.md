# gta6-map-explorer — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**1 endpoints across 1 platform group(s).**

## GTABase (1)

### `gtabase_map`

- **HTTP:** `GET /gtabase/map`
- **What:** Read the GTABase GTA 6 interactive map. Returns GTABase's complete public GTA 6 map category taxonomy and marker records, including collectibles. Marker creator and submission fields are preserved. Map data attribution: gtadb.org and contributors, CC BY 4.0.
- **Params:** _none_
