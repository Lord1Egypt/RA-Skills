# community-event-discovery — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**8 endpoints across 1 platform group(s).**

## Luma (8)

### `luma_calendar`

- **HTTP:** `GET /luma/calendar`
- **What:** Get a public Luma calendar. Returns public calendar details with its full public profile, follower and upcoming-event counts, cover image, current tags, featured items and initial upcoming events from the public calendar page. Personal-calendar, membership, subscription and payment fields come back in extras. Use luma-calendar-events for past or date-specific feeds.
- **Params:** `slug` (string, **required**) — Public Luma calendar slug, such as philosophy

### `luma_calendar_events`

- **HTTP:** `GET /luma/calendar-events`
- **What:** List events for a public Luma calendar. Returns public future, past, or date-specific events for one calendar. `period` accepts `future`, `past`, or `specific`; the last value requires RFC3339 `after` and `before` timestamps.
- **Params:** `after` (string, optional) — RFC3339 start time; required for period=specific; `before` (string, optional) — RFC3339 end time; required for period=specific; `calendar_api_id` (string, **required**) — Calendar API id from luma-place-calendars; `pagination_cursor` (string, optional) — Opaque cursor returned by Luma; `pagination_limit` (integer, optional) — Page size; 0 returns all entries in the selected period; `period` (string, optional) — Calendar event period

### `luma_categories`

- **HTTP:** `GET /luma/categories`
- **What:** List Luma event categories. Returns Luma's complete current public event-category list with each category's event counts, subscriber count and creation time. Use each category slug with the category detail or event-feed endpoint.
- **Params:** _none_

### `luma_category_events`

- **HTTP:** `GET /luma/category-events`
- **What:** List and search events in a Luma category. Returns public event cards in a Luma category. The category slug must be one of `family`, `books`, `games`, `tech`, `food`, `ai`, `running`, `arts`, `climate`, `fitness`, `wellness`, or `crypto`. Query, cursor, page limit, and optional coordinates mirror Luma's category feed. Follow `next_cursor` only when `has_more` is true.
- **Params:** `latitude` (number, optional) — Optional latitude used by Luma's nearby category feed; `longitude` (number, optional) — Optional longitude used by Luma's nearby category feed; `pagination_cursor` (string, optional) — Opaque cursor returned by Luma; `pagination_limit` (integer, optional) — Page size; Luma returns at most 50 entries; `query` (string, optional) — Luma event search text; `slug` (string, **required**) — Luma category slug

### `luma_event`

- **HTTP:** `GET /luma/event`
- **What:** Get a public Luma event. Returns public event details: the event page's description, FAQs, sessions, registration questions, featured cities and pages, images and theme, categories, host profiles with their user ids, featured guests, the calendar profile, ticket availability and every ticket type with its price range, capacity and counts, plus the event point and, when Luma serves it, the street address. The guest, host and manager blocks, viewer state, payment and tracking setup come back in extras.
- **Params:** `event_api_id` (string, **required**) — Public Luma event id returned by an event feed

### `luma_place_calendars`

- **HTTP:** `GET /luma/place-calendars`
- **What:** List public calendars for a Luma place. Returns calendars that Luma publicly lists for a place, each with its full public profile (tint colour, website, social handles, launch status, home city and point, refund policy). Personal, blocked and non-public calendars are included, flagged by is_personal, is_blocked and access_level.
- **Params:** `slug` (string, **required**) — Luma place page slug

### `luma_place_events`

- **HTTP:** `GET /luma/place-events`
- **What:** List and search public events for a Luma place. Returns public event cards for a Luma place, each with the event's flags, cover palette, host profiles with their user ids, featured guests and calendar profile, and the event point and, when Luma serves it, the street address. The optional query, page limit, and cursor mirror the place's public event feed. Follow the returned `next_cursor` only when `has_more` is true.
- **Params:** `pagination_cursor` (string, optional) — Opaque cursor returned by Luma; `pagination_limit` (integer, optional) — Page size; Luma returns at most 50 entries; `place_slug` (string, **required**) — Luma place page slug; `query` (string, optional) — Luma event search text

### `luma_places`

- **HTTP:** `GET /luma/places`
- **What:** List Luma places. Returns Luma's complete current directory of city places with their event counts. Use each place `slug` with luma-place, luma-place-events and luma-place-calendars. Without coordinates the directory is ordered by slug; with `latitude` and `longitude` it is ordered nearest first and each entry carries `distance_km`.
- **Params:** `latitude` (number, optional) — Latitude to order places by distance; requires longitude; `longitude` (number, optional) — Longitude to order places by distance; requires latitude
