---
name: stayapi
description: Fetch live hotel, vacation-rental, and restaurant data through StayAPI (stayapi.com) — Booking.com, Airbnb, Expedia, Vrbo, Google Hotels, Google Travel, Google Reviews, Google Maps, TripAdvisor, Agoda, Trip.com, Ctrip, HolidayCheck, Accor, Radisson, Marriott Bonvoy, Hilton, IHG, Wyndham, Hyatt (URL resolution and rooms beta), Kayak, WeHotel (Jin Jiang), MakeMyTrip India, and OpenTable. Use whenever the user wants real hotel prices, availability, room-type catalogs, rooms, photos, guest reviews, review backfills or monitoring, destination or property ID lookups, or restaurant search and reservation data, or Google Maps place search and details (hours, phone, ratings) — even if they never mention StayAPI by name. Works through the StayAPI MCP server or plain REST with an API key.
version: 0.1.90
license: MIT-0
metadata:
  version: 0.1.90
  openclaw:
    primaryEnv: STAYAPI_API_KEY
    envVars:
      - name: STAYAPI_API_KEY
        required: false
        description: "StayAPI API key from the stayapi.com dashboard; not needed when the StayAPI MCP server is already connected"
    requires:
      anyBins: [curl]
    homepage: https://stayapi.com/docs
    emoji: "🏨"
  hermes:
    tags: [hotels, travel, booking, reviews, mcp]
required_environment_variables:
  - name: STAYAPI_API_KEY
    prompt: "StayAPI API key (optional)"
    help: "Copy it from the stayapi.com dashboard. Skip it when the StayAPI MCP server is connected (OAuth or X-API-Key header)."
    required_for: "REST calls without a connected StayAPI MCP server"
---

# StayAPI — Live Hotel & Travel Data

For Booking room names, beds, photos or facilities without a stay, use
`booking_hotel_room_types` (`GET /v1/booking/hotel/room-types`), with optional `language` (default `en-us`,
`it` for Italian). Beds contain only `bed_type`, `count`, and nullable `name_with_count`;
preserve its localized text when supplied. Use
`booking_hotel_rooms` for dated Room availability & rates. Catalog entry counts
do not indicate inventory; no guest-capacity guarantee is supplied. Dated rooms omit
facilities; compare exact occupancy, tax basis and rate conditions, and treat
unknown sign-in eligibility or family/multi-room fit as unknown.
For cancellation, `cancellation_policy_title` is a localized plain-text policy
summary or null when unavailable. `cancellation_deadline_date` is the property-local
calendar date of the free-cancellation deadline (`YYYY-MM-DD`) or null when
unavailable or not applicable. It specifies no exact cutoff time or time zone and
does not guarantee free cancellation throughout that day; refer to the rate policy
for conditions. `refundable_until` remains an exact timestamp or null, and
`cancellation_policy` is unchanged.

Trip.com city/stay search supports an optional hotel-name keyword and up to 20 first-page cards, returning source prices and selected-room descriptions through
`tripcom_search_hotels`; see [tool reference](references/tools.md#tripcom).


StayAPI is a hosted API that returns live, structured data from the major travel platforms: Booking.com, Airbnb, Expedia, Vrbo, Google Hotels / Google Travel / Google Reviews / Google Maps, TripAdvisor, Agoda, Trip.com, HolidayCheck, Accor (ALL), Radisson, Marriott Bonvoy, Hilton, Hyatt (URL resolution and rooms beta), WeHotel (Jin Jiang), MakeMyTrip India, and OpenTable. One successful data call or definitive business negative costs one quota unit, on any platform, over either transport. MCP input/provider/protocol failures do not consume quota.

For MakeMyTrip India, search by city and stay, then use `makemytrip_get_hotel_rates` with the returned hotel ID and the same stay for room rate plans and nightly INR prices. See the [tool reference](references/tools.md#makemytrip-india).

Canonical links:

- Dashboard & signup: https://stayapi.com (the dashboard shows the API key)
- Documentation hub: https://stayapi.com/docs
- MCP setup guide: https://stayapi.com/docs/mcp
- REST base URL: `https://api.stayapi.com` · MCP endpoint: `https://api.stayapi.com/mcp`
- Support: info@stayapi.com

## Authentication — handle the key carefully

Every call needs a StayAPI API key, sent as the `X-API-Key` header — except through Claude's StayAPI connector, which signs in with OAuth instead. Resolve access in this order:

1. **StayAPI MCP tools already connected** (tool names like `stayapi_*` or `mcp__stayapi__*`): just call them — the connector already carries the credentials (API key or OAuth sign-in), so you never touch a key.
2. **`STAYAPI_API_KEY` environment variable**: use it by reference (`$STAYAPI_API_KEY`), never by value.
3. **Neither present**: in claude.ai, Claude Desktop, or the Claude mobile app, have the user add the StayAPI connector (**Settings → Connectors → Add custom connector**, URL `https://api.stayapi.com/mcp`, then Connect and sign in — no key needed). Otherwise ask the user for their key, or point them to https://stayapi.com to create an account and copy it from the dashboard.
   In any other agent (OpenClaw and others), have the user set `STAYAPI_API_KEY` in the agent's environment, or add the MCP server `https://api.stayapi.com/mcp` with an `X-API-Key` header.

The key is a paid credential tied to the user's quota and billing. Never print it, echo it, log it, commit it to a repository, or paste it into code, config files, or chat output. In shell commands always interpolate the variable; if the user pastes a key literal, put it in an environment variable first and use the variable from then on.

## Two transports

**MCP (preferred when available).** The server at `https://api.stayapi.com/mcp` exposes the capabilities listed with MCP names in the catalog. If StayAPI tools are visible, call them directly — no HTTP assembly, no key handling. To connect Claude Code:

```bash
claude mcp add --scope user --transport http stayapi https://api.stayapi.com/mcp --header "X-API-Key: YOUR_API_KEY"
```

(`--header` must come after the name and URL; a new session is needed to pick the server up.) In Claude on the web, desktop, or mobile, the user adds it under **Settings → Connectors → Add custom connector** with URL `https://api.stayapi.com/mcp` and signs in (OAuth, no key). Cursor and Claude Desktop config snippets: see [references/tools.md](references/tools.md#connecting-an-mcp-client) or https://stayapi.com/docs/mcp.

Any other agent (OpenClaw and others): set `STAYAPI_API_KEY` in the agent's environment, or add the MCP server `https://api.stayapi.com/mcp` with an `X-API-Key` header.
Hermes Agent: copy this skill folder to `~/.hermes/skills/travel/stayapi/`, then set `STAYAPI_API_KEY` in `~/.hermes/.env` or add the MCP server URL under `mcp_servers` in `~/.hermes/config.yaml` with an `X-API-Key` header.

**REST.** Same data over plain HTTPS — use it when no MCP client is available or when scripting:

```bash
curl -sS -H "X-API-Key: $STAYAPI_API_KEY" \
  "https://api.stayapi.com/v1/booking/destinations/lookup?query=Phuket"
```

## Discover before guessing

For an MCP client, use its automatic tool discovery or standard `tools/list` protocol
before choosing an unfamiliar tool or supplying provider-specific fields. It returns
the current tool names, descriptions, required fields, types, bounds, and defaults
for that account; disabled tools are absent. It is free housekeeping, not a data
request. Read [the discovery workflow](references/agent-discovery.md) when you need a
schema, an error needs correction, or the visible tool set differs from this skill.

Keep this entrypoint for access, the common resolve-then-fetch pattern, and cross-provider
constraints. Load [workflows.md](references/workflows.md) for a core flow and
[tools.md](references/tools.md) only for a provider-specific capability or REST lookup.

## The core pattern: resolve an ID, then fetch

Most tools take a platform-native ID. Resolve once, reuse the returned ID or cursor,
and do not substitute an ID from another provider. Read [identifiers.md](references/identifiers.md)
when the user starts with a name or URL, or when the provider's resolver is unclear.

## Core workflows

The core flows below cover most requests; [references/workflows.md](references/workflows.md) has complete worked examples of each (MCP call sequence + copy-paste REST curl):

1. **Destination lookup → hotel search** (Booking): free-text city → `dest_id` → hotel list with prices and `hotel_id`s.
2. **Hotel details & photos** (Booking): `hotel_id` → compact details / full signed photo gallery.
3. **Guest reviews & date-range backfill** (Booking): paginated reviews; `sort=recent_desc` + paginate-until-cutoff for "all reviews since X".
4. **Google Travel hotel search**: free-text query ("hotels in Lisbon") + optional dates → priced hotel cards, each with an `entity_token` for the other `google_travel_*` tools.
5. **Google reviews for a place**: name or `data_id` → Google reviews with pagination.
6. **Airbnb destination search, details, pricing, reviews & calendar**: destination (city or postal code) → listing cards, 18 per page (pages 1–15), then `listing_id` → details or pricing / cancellation policy / payment methods (dates required), overview or photos (no dates), reviews, or 1–12 months of daily availability.
7. **HolidayCheck hotel data**: hotel name → UUID search result → details or one fixed ten-review page; `recent_desc` for newest-first review collection.
8. **Kayak city calendar or property content**: city name → `kayak_lookup_destination` → `city_id` → `kayak_buzz_calendar` for relative bands. For a hotel name, `kayak_hotel_lookup` → `hotel_id` → `kayak_hotel_reviews`. For a property URL, use `kayak_hotel_url_to_id` once, call details/photos/amenities with the canonical URL, and paginate reviews with the extracted hotel ID. Kayak does not provide live room rates through this surface.

For dated Agoda city discovery, use `agoda_search_hotels` with a numeric city ID and stay dates. For an Agoda hotel name, use `agoda_hotel_lookup` and select a candidate ID before details, prices or reviews. Use `agoda_hotel_details` for date-free source address, description, amenities, photos and useful_information (declared room count, opening year and check-in/out); missing values stay null and year_opened is not construction year. Respect its explicit obfuscated-address flag. Use `agoda_hotel_url_to_id` when you have a hotel URL.

For rooms, cancellation terms or breakfast at a hotel across booking sites, `google_travel_rooms` (same `entity_token` and stay parameters as `google_travel_prices`) returns each site's rooms and rates; only sites with a Google sponsored listing have room detail.

Everything beyond these — TripAdvisor, Google Travel deep-dives, Google Maps place search and details, Expedia, Vrbo, Accor, Radisson, Marriott Bonvoy, Hilton, IHG, Wyndham, Hyatt (URL resolution and rooms beta), Kayak, WeHotel (Jin Jiang), OpenTable, Agoda, Trip.com, Ctrip, room-level rates, price calendars, private dining — is cataloged in [references/tools.md](references/tools.md). Prefer the connected server's discovered schema for MCP calls; use the catalog for REST equivalents and provider-specific constraints.

Trip.com/Ctrip review rows may be syndicated. Preserve each review's `source`
(`tripcom`, `ctrip`, `expedia`, `hotelscom`, `tripadvisor`, or `unknown`); aggregate Expedia
rating metadata does not identify the origin of an individual review. `total_reviews`
is the hotel aggregate; `pageable_reviews` describes the current feed (nullable for
Ctrip) and does not promise every aggregate review is retrievable.

## Errors and backoff

REST errors are RFC 7807 `application/problem+json`; MCP tools return structured error dicts (`invalid_input`, `url_resolution_failed`, `upstream_error`, `no_results`, `rate_limited`). Two rules matter:

- **Check the tool outcome.** REST uses HTTP status; MCP may carry `isError`, JSON-RPC errors, or a structured helper error inside HTTP 200. Never parse an error as data. MCP invalid-input/provider/protocol failures release the reserved credit; definitive `no_results` remains billable.
- **Respect `retry_after`.** `rate_limited` means back off briefly and retry once or twice. An exhausted quota is rejected before any tool runs: HTTP 402 (free plan or overdue subscription) or 429 with `quota_exceeded` and `reset_at` (paid plan) — on MCP a JSON-RPC error `-32001`, not a tool result. Stop calling and tell the user when it resets (or suggest upgrading); retrying in a loop only burns time.

Transient upstream errors (`upstream_error`, HTTP 502/503) are usually worth one retry after a few seconds — this is live data from third-party sites, not a static database.

## Constraints that change answers

Read [constraints.md](references/constraints.md) before reporting a price, handling
children, choosing review sort/pagination, or treating a search result as availability.
Those provider-specific limits prevent common but material mistakes.

Airbnb listing IDs: preserve decimal strings end to end. Send MCP `listing_id` as a quoted decimal string, especially for 19-digit IDs; legacy numeric inputs are limited to 9007199254740991.

For Ctrip destination lookup, preserve `resolution` and `matched_place_*` provenance. A `parent_city` result returns the containing Ctrip hotel-search city; do not label its ID as the queried resort or assume it is a legal municipality. Conflicting parent cities require selection (409).

Use `hyatt_hotel_url_to_id` for a canonical Hyatt URL; `existence_verified: false` means the code is extracted without proving the property exists. Pass that five-character code to `hyatt_hotel_rooms` (REST `/v1/hyatt/rooms`) with validated stay/occupancy. Use `rate_mode="awards"` for quoted offers from the selected response; the default is `standard` and the response echoes the selected mode. `cash_available` signals any returned cash offer. Amounts are per room; preserve explicit `points_total` and quoted cash/tax fields, never infer zero or multiply nightly points. An exact verified empty awards result is a valid result; cash-only or ambiguous awards failures do not mean no awards exist. Use `hyatt_hotel_points_calendar` (REST `/v1/hyatt/points-calendar`) for its one-room, points-only calendar; optional `room_category` is `STANDARD_ROOM` (default), `CLUB`, `STANDARD_SUITE` or `PREMIUM_SUITE`, and a hotel without that category returns every date unavailable. It returns dated nightly points and their exact sum, not cash/P+C or broad inventory. Honor 503 Retry-After. Returned category flags are not proof of exhaustive award inventory.

Hyatt rooms beta returns fresh offers for each requested search; returned category flags do not guarantee exhaustive award inventory.
