# modrinth-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**7 endpoints across 1 platform group(s).**

## Modrinth (7)

### `modrinth_dependencies`

- **HTTP:** `GET /modrinth/project/{id}/dependencies`
- **What:** Get project dependency metadata. Returns the native public Modrinth metadata for this resource. See the endpoint reference for exact request and response behavior.
- **Params:** `id` (string, **required**) — Native id

### `modrinth_project`

- **HTTP:** `GET /modrinth/project/{id}`
- **What:** Get a Modrinth project. Returns the native public Modrinth metadata for this resource. See the endpoint reference for exact request and response behavior.
- **Params:** `id` (string, **required**) — Native id

### `modrinth_project_disclosures`

- **HTTP:** `GET /modrinth/project/{id}/disclosures`
- **What:** Get Modrinth public project disclosures. Returns all current public declarations, their type-specific fields and timestamps. Empty declarations are valid. Public AI/system/telemetry/derivative/paid-feature/archive metadata is preserved; moderation, authorship, lock and deletion controls are omitted. No credentials, private/member view or write operation is used.
- **Params:** `id` (string, **required**) — Native project ID or canonical slug

### `modrinth_project_versions`

- **HTTP:** `GET /modrinth/project/{id}/version`
- **What:** List project versions. Returns the native public Modrinth metadata for this resource. See the endpoint reference for exact request and response behavior.
- **Params:** `featured` (boolean, optional) — Native featured selector; false is distinct from omission; `game_versions` (string, optional) — JSON array of game versions from the game_version tag catalog; `id` (string, **required**) — Native id; `include_changelog` (boolean, optional) — Include changelog fields; `loaders` (string, optional) — JSON array of loader names from the loader tag catalog

### `modrinth_search`

- **HTTP:** `GET /modrinth/search`
- **What:** Search Modrinth projects. Returns the native public Modrinth metadata for this resource. See the endpoint reference for exact request and response behavior.
- **Params:** `facets` (string, optional) — Native JSON array of OR groups joined by AND; see the full facet reference; `index` (string, optional) — Native search order; `limit` (integer, optional) — Native result limit, zero to 100; `offset` (integer, optional) — Native result offset, at least zero; `query` (string, optional) — Search text

### `modrinth_tags`

- **HTTP:** `GET /modrinth/tag/{type}`
- **What:** Discover Modrinth catalog values. Returns the native public Modrinth metadata for this resource. See the endpoint reference for exact request and response behavior.
- **Params:** `type` (string, **required**) — Native type

### `modrinth_version`

- **HTTP:** `GET /modrinth/version/{id}`
- **What:** Get a version by ID. Returns the native public Modrinth metadata for this resource. See the endpoint reference for exact request and response behavior.
- **Params:** `id` (string, **required**) — Native id
