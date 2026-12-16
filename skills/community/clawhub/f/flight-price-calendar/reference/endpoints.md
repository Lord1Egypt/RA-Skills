# flight-price-calendar — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**4 endpoints across 1 platform group(s).**

## Skyscanner (4)

### `skyscanner_flights_price_calendar`

- **HTTP:** `GET /skyscanner/flights/price-calendar`
- **What:** Get a Skyscanner route's daily price calendar. Returns the cheapest indicative one-way fare for each day of about the next year on one route, as Skyscanner's date picker colours it, with the low/medium/high price group of each day, the group labels and the cheapest day. Takes sky ids (city codes such as LOND or airport codes such as LHR) from the autosuggest sky_id field; optionally narrow with from and to.
- **Params:** `currency` (string, optional) — Currency code; defaults to GBP; `destination` (string, **required**) — Destination sky id from autosuggest; `from` (string, optional) — First day YYYY-MM-DD; `locale` (string, optional) — Locale; defaults to en-GB; `market` (string, optional) — Market code; defaults to UK; `origin` (string, **required**) — Origin sky id from autosuggest; `to` (string, optional) — Last day YYYY-MM-DD

### `skyscanner_flights_price_calendar_explore`

- **HTTP:** `GET /skyscanner/flights/price-calendar/explore`
- **What:** Get a Skyscanner route's return-trip or one-way fares by day. Returns the date picker's explore prices for one route: the cheapest indicative fare for each day of the calendar. A return trip (the default) is priced by departure day from the start date to the end of the following month; with fixed_departure the start date is the chosen departure and every return day for the next four weeks is priced; one_way prices every day from the start date to the end of the calendar (about a year out). Takes entity ids (city or airport) from autosuggest; direct_only prices direct flights only. Prices are cached indicative fares, not live quotes; days with no fare are absent, and an out-of-range start date or a country destination returns no days.
- **Params:** `currency` (string, optional) — Currency code; defaults to GBP; `destination` (string, **required**) — Destination entity id (city or airport) from autosuggest; `direct_only` (boolean, optional) — Price direct flights only; `fixed_departure` (boolean, optional) — Return trips only: price each return day for the departure on start_date; `market` (string, optional) — Market code; prices differ by market; defaults to UK; `origin` (string, **required**) — Origin entity id from autosuggest; `start_date` (string, optional) — First day YYYY-MM-DD; defaults to today; with fixed_departure the chosen departure date; `trip_type` (string, optional) — return (default) or one_way

### `skyscanner_flights_price_calendar_months`

- **HTTP:** `GET /skyscanner/flights/price-calendar/months`
- **What:** Get a Skyscanner route's cheapest fare per month. Returns the cheapest indicative fare for each month of about the next year on one route, with Skyscanner's month price category (lowest, low or unspecified). Takes entity ids (city or airport) from autosuggest; direct_only prices direct flights only.
- **Params:** `currency` (string, optional) — Currency code; defaults to GBP; `destination` (string, **required**) — Destination entity id from autosuggest; `direct_only` (boolean, optional) — Price direct flights only; `locale` (string, optional) — Locale; defaults to en-GB; `market` (string, optional) — Market code; defaults to UK; `origin` (string, **required**) — Origin entity id from autosuggest

### `skyscanner_places_autosuggest`

- **HTTP:** `GET /skyscanner/places/autosuggest`
- **What:** Look up Skyscanner airports, cities and countries. Returns Skyscanner's ranked place suggestions for a text query: airports, cities, countries and general places (towns or landmarks mapped to their nearest airport), each with the numeric entity_id the flight search, explore and month-calendar endpoints take, the sky_id the daily price calendar takes, IATA code, city, country, coordinates and the nearest airport for general places.
- **Params:** `cities_airports_only` (boolean, optional) — Only cities and airports (drops countries and general places); `destination` (boolean, optional) — Rank results the way the destination box does; default false ranks like the origin box; `locale` (string, optional) — Locale from the locales endpoint; defaults to en-GB; `market` (string, optional) — Market code from the markets endpoint; defaults to UK; `query` (string, **required**) — Place text: a city, airport, airport code or country
