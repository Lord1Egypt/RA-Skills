# fortnite-island-analytics — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**4 endpoints across 1 platform group(s).**

## Fortnite (4)

### `fortnite_genre_rankings`

- **HTTP:** `GET /fortnite/genre-rankings`
- **What:** Get rankings for a Fortnite genre. Returns one upstream genre ranking page. The slug comes from fortnite_genres. Pagination uses the source cursors; `at` selects an hourly snapshot and is limited by the source's seven-day retention.
- **Params:** `after` (string, optional) — Return results after this upstream cursor; `at` (string, optional) — Hourly point-in-time snapshot, at most seven days old; `before` (string, optional) — Return results before this upstream cursor; `size` (integer, optional) — Upstream page size, 1 through 1000; `slug` (string, **required**) — Genre slug from fortnite_genres

### `fortnite_genres`

- **HTTP:** `GET /fortnite/genres`
- **What:** List Fortnite genres. Returns the full live upstream genre list used by genre ranking operations.
- **Params:** _none_

### `fortnite_island`

- **HTTP:** `GET /fortnite/island`
- **What:** Get a Fortnite island. Returns public metadata for one Epic island code or first-party display name. The creator code is omitted.
- **Params:** `code` (string, **required**) — Island code or first-party display name

### `fortnite_island_metrics`

- **HTTP:** `GET /fortnite/island-metrics`
- **What:** Get Fortnite island metrics. Mirrors Epic's daily-range or interval-bucket island metrics. Intervals are `day`, `hour`, and `minute`; minute buckets are ten minutes. Retention is daily only, average minutes per player is unavailable for minute buckets, and low-traffic intervals may contain null values. The upstream history window is seven days.
- **Params:** `code` (string, **required**) — Island code or first-party display name; `from` (string, optional) — Inclusive ISO-8601 start time, within seven days; `interval` (string, optional) — Optional bucket size; `metrics` (array, optional) — Optional repeatable metric filter; `to` (string, optional) — Exclusive ISO-8601 end time
