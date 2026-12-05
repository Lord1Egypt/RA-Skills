# motogp-race-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**27 endpoints across 1 platform group(s).**

## MotoGP (27)

### `motogp_bmw_award`

- **HTTP:** `GET /motogp/bmw-award`
- **What:** Get MotoGP BMW Award standings. Returns every source classification row and its report URL for a calendar season year. Uses a numeric year, not a season UUID. Native empty classifications remain empty and do not imply that the award existed in that season. Report links are metadata only.
- **Params:** `season_year` (integer, **required**) — Four-digit native season year; seasons discovery supplies observed years

### `motogp_categories`

- **HTTP:** `GET /motogp/categories`
- **What:** Discover historical result categories. Reads anonymous MotoGP results metadata using the result UUID namespace. Historical categories and test events retain their native source fields.
- **Params:** `event_uuid` (string, optional) — Result UUID from the corresponding discovery resource; `season_uuid` (string, optional) — Result UUID from the corresponding discovery resource

### `motogp_circuit_poles`

- **HTTP:** `GET /motogp/circuit-poles`
- **What:** Get native MotoGP circuit pole records. Preserves every native rider/count row, source ordering and pagination metadata. Uses result-circuit UUIDs and lowercase circuit-statistics categories; no new rank, total or historical category alias is calculated.
- **Params:** `category_name` (string, **required**) — Native circuit-statistics category name; `circuit_uuid` (string, **required**) — Native result-circuit UUID from result event metadata

### `motogp_circuit_records`

- **HTTP:** `GET /motogp/circuit-records`
- **What:** Get native circuit record metadata. Reads anonymous native result metadata. Result UUID namespaces and source report/record variants are preserved.
- **Params:** `circuit_uuid` (string, **required**) — Result UUID from the corresponding discovery resource

### `motogp_circuit_wins`

- **HTTP:** `GET /motogp/circuit-wins`
- **What:** Get native MotoGP circuit win records. Mirrors the circuit first-place-frequency resource. Preserves source rider identities, times, finishing position1, order and pagination metadata. Lowercase category names are a separate namespace from result-category UUIDs. Empty MotoE data can be valid even when native pagination totals are nonzero.
- **Params:** `category_name` (string, **required**) — Native circuit-statistics category name; `circuit_uuid` (string, **required**) — Native result-circuit UUID from result event metadata

### `motogp_classifications`

- **HTTP:** `GET /motogp/classifications`
- **What:** Get a native MotoGP session classification. Reads anonymous MotoGP results metadata using the result UUID namespace. Historical categories and test events retain their native source fields.
- **Params:** `session_uuid` (string, **required**) — Result UUID from the corresponding discovery resource; `test` (boolean, optional) — Native test-session flag; defaults to false

### `motogp_content_categories`

- **HTTP:** `GET /motogp/content/categories`
- **What:** Read MotoGP content category catalog. Returns the complete native category entity IDs, names and signed numeric legacy IDs for a source season year. These category UUIDs differ from event-instance and result-category UUIDs. Legacy IDs select latest sports sessions; historical choices can have no available session and return404 there.
- **Params:** `season_year` (integer, **required**) — Four-digit source year; seasons discovery supplies published choices

### `motogp_content_event`

- **HTTP:** `GET /motogp/content/events/{id}`
- **What:** Read MotoGP content event metadata. Uses a content-event UUID from the content catalog or session metadata. Returns the native public event/category/venue/track/schedule metadata and explicit result-event/result-circuit UUID bridges when present. Does not synthesize mappings or hydrate classifications. Preserves nulls, dates and source spelling; returns any asset, playback, client-location and venue-narrative properties the source publishes unchanged.
- **Params:** `id` (string, **required**) — Content-event UUID; not a result-event UUID

### `motogp_content_events`

- **HTTP:** `GET /motogp/content/events`
- **What:** Read MotoGP content event catalog. Returns all source event metadata in native order, including GP, test and media-event timing metadata. Preserves native schedules, season context, venue/track fields, category relations and availability flags. Assets, playback, client location and venue narrative properties the source publishes are returned unchanged. Source season years can include preseason dates in the preceding calendar year. No locally computed filters, timezone transforms or pagination.
- **Params:** `season_year` (integer, **required**) — Four-digit source season year

### `motogp_entries`

- **HTTP:** `GET /motogp/entries`
- **What:** Read a MotoGP event category's published entry list. Returns the whole native entry array and optional report link. Preserves professional rider identities, countries, numbers, team/constructor data and published wildcard/replacement/rookie flags. Validates the event's category context before reading entries. Biography, picture and other properties the source publishes on entries and riders are returned unchanged. Does not reconcile entries with grids or infer active riders.
- **Params:** `category_uuid` (string, **required**) — Result-category UUID from that event's category discovery; `event_uuid` (string, **required**) — Result-event UUID from entry/grid options or event discovery

### `motogp_entry_grid_options`

- **HTTP:** `GET /motogp/entry-grid-options/{id}`
- **What:** Discover MotoGP entry-list and grid selectors. Resolves a native content event's explicit result-event bridge and categories. Returns complete entry-list UUID tuples and GP starting-grid season/shortname/category tuples. Uses the site's native category-name conversion. Missing bridges or mismatched category namespaces fail rather than inventing identifiers. No source rows or media are fetched for discovery.
- **Params:** `id` (string, **required**) — Content-event UUID from content event discovery; this is a different namespace from result UUIDs

### `motogp_event_files`

- **HTTP:** `GET /motogp/event-files`
- **What:** Get native event and category report links. Reads anonymous native result metadata. Result UUID namespaces and source report/record variants are preserved.
- **Params:** `category_uuid` (string, **required**) — Result UUID from the corresponding discovery resource; `event_uuid` (string, **required**) — Result UUID from the corresponding discovery resource

### `motogp_events`

- **HTTP:** `GET /motogp/events`
- **What:** List native season events. Reads anonymous MotoGP results metadata using the result UUID namespace. Historical categories and test events retain their native source fields.
- **Params:** `is_finished` (boolean, optional) — Native selector; omitted, true and false are distinct; true also includes the current weekend; `season_uuid` (string, **required**) — Result UUID from the corresponding discovery resource

### `motogp_latest_session`

- **HTTP:** `GET /motogp/content/sessions/latest`
- **What:** Read latest MotoGP sports session metadata. Reads the native sport/session resource, with optional signed legacy-category and GP/test selectors. Omission preserves the upstream default. Returned session/category/event IDs are content metadata IDs, not result-session/category UUIDs. Historical categories can return older sessions or native404. Null season fields and published timing/availability flags remain unchanged; no media or account access.
- **Params:** `category_legacy_id` (integer, optional) — Native numeric legacy_id from content category catalog; `event_kind` (string, optional) — Optional native sports-event kind

### `motogp_next_live_session`

- **HTTP:** `GET /motogp/content/sessions/next-live`
- **What:** Read next live MotoGP session metadata. Reads the native next-session request with live=true and returns reviewed public broadcast timing, category and event metadata. Preserves source ordering within nested metadata and null/false/zero values. Content-session UUIDs are not result-session UUIDs. Playback assets, client location and venue narrative properties the source publishes are returned unchanged. No query parameters.
- **Params:** _none_

### `motogp_rider`

- **HTTP:** `GET /motogp/riders/{id}`
- **What:** Read one MotoGP rider profile. Returns one native Riders API rider profile: identity, legacy_id, birth data, country, physical attributes, biography, legend flags, social media, merchandise links and the complete season-by-season career array with team, constructor, category, number and pictures. id is a Riders API rider UUID from /motogp/riders; result rider UUIDs and numeric legacy ids are other namespaces. An unknown UUID returns 404.
- **Params:** `id` (string, **required**) — Riders API rider UUID from /motogp/riders

### `motogp_rider_statistics`

- **HTTP:** `GET /motogp/riders/{id}/statistics`
- **What:** Read one MotoGP rider's season-by-season statistics. Returns the native per-season rows for one rider legacy id in source order: season, category label, rider and constructor names, starts, first/second/third positions, podiums, poles, points and championship position. id is the numeric legacy_id from /motogp/riders or /motogp/riders/{id}; Riders API UUIDs are rejected. An unknown legacy id returns 404. No totals are computed.
- **Params:** `id` (integer, **required**) — Numeric rider legacy_id from /motogp/riders

### `motogp_rider_stats`

- **HTTP:** `GET /motogp/riders/{id}/stats`
- **What:** Read one MotoGP rider's career statistics summary. Returns the native career summary for one rider legacy id: per-category totals for all races, podiums, poles, wins, second and third places, race fastest laps, world championships and sprint results, plus first/last GP, podium, pole and win events and best grid, qualifying and race positions with full event, circuit and country context. id is the numeric legacy_id from /motogp/riders or /motogp/riders/{id}; Riders API UUIDs are rejected. An unknown legacy id returns 404.
- **Params:** `id` (integer, **required**) — Numeric rider legacy_id from /motogp/riders

### `motogp_riders`

- **HTTP:** `GET /motogp/riders`
- **What:** List the MotoGP rider directory. Returns the native Riders API directory of currently published riders with Riders API UUID, numeric legacy_id, names, birth data, country, retirement fields and the complete current_career_step (season, number, team, constructor, category and pictures). The optional category_uuid is a content-category UUID from /motogp/content/categories and keeps only riders whose current career step is in that category; a valid historical category can return an empty array. The source ignores season selectors on this resource, so none is accepted. Use the returned id with /motogp/riders/{id} and legacy_id with the stats and statistics routes.
- **Params:** `category_uuid` (string, optional) — Content-category UUID from /motogp/content/categories

### `motogp_seasons`

- **HTTP:** `GET /motogp/seasons`
- **What:** Discover MotoGP result seasons. Reads anonymous MotoGP results metadata using the result UUID namespace. Historical categories and test events retain their native source fields.
- **Params:** _none_

### `motogp_sessions`

- **HTTP:** `GET /motogp/sessions`
- **What:** List event and category sessions. Reads anonymous MotoGP results metadata using the result UUID namespace. Historical categories and test events retain their native source fields.
- **Params:** `category_uuid` (string, **required**) — Result UUID from the corresponding discovery resource; `event_uuid` (string, **required**) — Result UUID from the corresponding discovery resource

### `motogp_standings`

- **HTTP:** `GET /motogp/standings`
- **What:** Get native season rider standings. Reads anonymous native result metadata. Result UUID namespaces and source report/record variants are preserved.
- **Params:** `category_uuid` (string, **required**) — Result UUID from the corresponding discovery resource; `season_uuid` (string, **required**) — Result UUID from the corresponding discovery resource

### `motogp_standings_files`

- **HTTP:** `GET /motogp/standings-files`
- **What:** Get native standings report links. Reads anonymous native result metadata. Result UUID namespaces and source report/record variants are preserved.
- **Params:** `category_uuid` (string, **required**) — Result UUID from the corresponding discovery resource; `season_uuid` (string, **required**) — Result UUID from the corresponding discovery resource

### `motogp_starting_grid`

- **HTTP:** `GET /motogp/starting-grid`
- **What:** Read a published MotoGP starting grid. Reads the native season/shortname/category grid after validating its GP event context. Preserves native grid order, positions, times, professional rider/team data and optional penalty text. Biography, flag/image and other media properties the source publishes are returned unchanged. No qualifying-order calculation, row regrouping, entry reconciliation or local filters are added.
- **Params:** `category_name` (string, **required**) — Exact native category label from the same starting_grid option tuple; `season_year` (integer, **required**) — Native season_year from entry/grid options; `shortname` (string, **required**) — Exact native GP event shortname, up to four characters, from entry/grid options

### `motogp_team`

- **HTTP:** `GET /motogp/teams/{id}`
- **What:** Read one MotoGP team profile. Returns one native Riders API team profile: team identity, legacy_id, type (Official, Independent and similar), colors, background and main pictures, social media links, constructor and category. id is a Riders API team UUID from /motogp/teams (or a rider's current_career_step.team.id); a numeric legacy id is rejected. An unknown UUID returns 404. The season rider roster of a team stays on /motogp/teams.
- **Params:** `id` (string, **required**) — Riders API team UUID from /motogp/teams

### `motogp_teams`

- **HTTP:** `GET /motogp/teams`
- **What:** List MotoGP teams for one season and category. Returns the native Riders API team list for one source season year and content category: team identity, legacy_id, type, colors, pictures, social media, constructor, category and the riders array with each rider's current career step. season_year and category_uuid are both required; the category must be in /motogp/content/categories for the same season_year and is checked before reading. Historical combinations can return a valid empty array. Riders' current_career_step reflects their latest step, which can be a later season than season_year.
- **Params:** `category_uuid` (string, **required**) — Content-category UUID from /motogp/content/categories for the same season_year; `season_year` (integer, **required**) — Four-digit source season year

### `motogp_world_standings`

- **HTTP:** `GET /motogp/world-standings`
- **What:** Read MotoGP rider, team or constructor world standings. Mirrors the native v2 world-standings resource for one result-season/category UUID pair and rider, team or constructor type. The rider type returns the rider table with points, gaps, race and sprint wins and podiums, last positions per event and position change; its rows carry no season/category/event objects, so the season is checked through the report link. Use existing seasons and categories discovery, not calendar years, content-event UUIDs or category labels. Validates current native membership and every returned row's season/category/year before returning source positions, ordering, fractional points, event/session context, report links and official flag unchanged. A native null classification remains null; no table, rank or points are computed. Report links are metadata and are not downloaded.
- **Params:** `category_uuid` (string, **required**) — Result-category UUID from categories for the same season; `season_uuid` (string, **required**) — Result-season UUID from seasons discovery; `type` (string, **required**) — Native standings entity
