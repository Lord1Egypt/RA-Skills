# spothero-parking-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**8 endpoints across 1 platform group(s).**

## SpotHero (8)

### `spothero_airport_search`

- **HTTP:** `GET /spothero/airport-search`
- **What:** Search SpotHero airport parking with prices. Mirrors SpotHero's GET /v2/search/airport and returns its native payload as published: the airport (code, names, coordinates) and one page of its parking listings for a drop-off/pick-up window, each with availability, distance, the facility record (including shuttle and transportation details) and rates with quotes and value tags, plus the @next link and display and tracking blocks. Get valid codes from spothero-airports; page with the after value of @next.
- **Params:** `after` (string, optional) — Cursor: the after value of the previous page's @next link; `ends` (string, optional) — Pick-up, ISO-8601 local date-time; `iata` (string, **required**) — Three-letter airport code from spothero-airports, e.g. JFK; `oversize` (boolean, optional) — Price for an oversize vehicle; `page_size` (integer, optional) — Results per page, 1 to 200; `starts` (string, optional) — Drop-off, ISO-8601 local date-time

### `spothero_airports`

- **HTTP:** `GET /spothero/airports`
- **What:** List SpotHero airports. Mirrors SpotHero's GET /api/v1/airports/: every airport SpotHero serves with its city, IATA code, name and Google place ids. It is the complete value space for the iata parameter of spothero-airport and spothero-airport-search.
- **Params:** _none_

### `spothero_event_details`

- **HTTP:** `GET /spothero/events/{id}/details`
- **What:** SpotHero event types and popularity. Mirrors SpotHero's GET /v2/events/{id} and returns its native record as published: title, start/end, recommended parking window, SEO URL, popularity score, event types (such as All Sports, NHL, Night, Weekday) and the destination summary (id, title, city, time zone, coordinates). spothero-event returns the booking-site record with SEO copy; this route adds the event types and popularity.
- **Params:** `id` (integer, **required**) — SpotHero event id

### `spothero_events_nearby`

- **HTTP:** `GET /spothero/events/nearby`
- **What:** List upcoming SpotHero events near a point. Mirrors SpotHero's GET /api/v1/events/nearby/: the upcoming events nearest a coordinate, each with its parking window and destination record, plus the location SpotHero resolved the request to.
- **Params:** `country` (string, optional) — Market country, default us; `lat` (string, **required**) — Latitude in decimal degrees; `limit` (integer, optional) — Maximum events, 1 to 100, default 10; `lon` (string, **required**) — Longitude in decimal degrees

### `spothero_events_search`

- **HTTP:** `GET /spothero/events/search`
- **What:** Search SpotHero events. Mirrors SpotHero's GET /v2/events/search: free-text search over upcoming events (team, performer, venue), at most 10 results, each with its parking window, popularity score, event types and destination; with lat/lon, nearer events rank first.
- **Params:** `ends` (string, optional) — Only events up to this RFC 3339 date-time with seconds and an offset, e.g. 2026-12-31T23:59:59-05:00; `lat` (string, optional) — Latitude, with lon, to rank by proximity; `limit` (integer, optional) — Maximum events, 1 to 10; `lon` (string, optional) — Longitude, with lat; `query` (string, **required**) — Free text, e.g. knicks

### `spothero_facility_details`

- **HTTP:** `GET /spothero/facilities/{id}/details`
- **What:** SpotHero facility policies and redemption instructions. Mirrors SpotHero's GET /v2/facilities/{id} and returns its native record as published: the common block (vehicle and oversize policy, clearance and dimension limits, operator disclosures and terms links, inventory type, hours, images, navigation tip, barcode type), the transient and airport redemption instructions (illustrated steps and shuttle details) and the monthly price bounds. It carries no live prices; use the facility transient and monthly routes for those.
- **Params:** `id` (integer, **required**) — SpotHero facility id

### `spothero_facility_reviews`

- **HTTP:** `GET /spothero/facilities/{id}/reviews`
- **What:** SpotHero facility customer reviews. Mirrors SpotHero's GET /api/v1/reviews/?facility_id=: one page (10, newest first) of a facility's public customer reviews as SpotHero publishes them: id, created time, star rating, comment, the rating prompts the customer ticked (such as Clean facility or Friendly staff) and the reviewed rental (id, daily or monthly type, window, vehicle make and model, venue). The total review count is returned and a page past the last answers 404.
- **Params:** `id` (integer, **required**) — SpotHero facility id; `page` (integer, optional) — 1-based page number, default 1; 10 reviews per page

### `spothero_transient_search`

- **HTTP:** `GET /spothero/transient-search`
- **What:** Search SpotHero hourly/daily parking with prices. Mirrors SpotHero's GET /v2/search/transient and returns its native payload as published: one page of hourly/daily parking listings around a coordinate for a parking window, each with availability, distance, the facility record (address, hours, amenities, images, rating) and rates with quotes (advertised and total price, fee items, quote meta and order), plus the @next pagination link and the display and tracking blocks. Page with the after and overflow_candidates values of @next.
- **Params:** `after` (string, optional) — Cursor: the after value of the previous page's @next link; `ends` (string, optional) — Parking end, ISO-8601 local date-time such as 2026-12-01T14:00:00; `include_walking_distance` (string, optional) — Add walking distance and duration; `lat` (string, **required**) — Search latitude in decimal degrees; `lon` (string, **required**) — Search longitude in decimal degrees; `max_distance_meters` (integer, optional) — Search radius in meters, 1 to 100000; `overflow_candidates` (string, optional) — Cursor: the overflow_candidates value of the previous page's @next link; `oversize` (string, optional) — Price for an oversize vehicle; `page_size` (integer, optional) — Results per page, 1 to 200; `show_unavailable` (string, optional) — Also return sold-out facilities; `starts` (string, optional) — Parking start, ISO-8601 local date-time such as 2026-12-01T10:00:00
