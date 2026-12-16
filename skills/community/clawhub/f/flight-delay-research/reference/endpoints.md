# flight-delay-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**3 endpoints across 2 platform group(s).**

## flightradar24 (1)

### `flightradar24_flight_history`

- **HTTP:** `GET /flightradar24/flights/history`
- **What:** Get Flightradar24 flight history by flight number. Returns the Flightradar24 aviation-data page for one flight number as the page's own JSON: the airline, the flight's recent and upcoming scheduled legs (the last 7 days without an account plus the days ahead) with times, status, origin, destination and aircraft, the live flight when one is airborne, route information and paging metadata. date pages to a day; a date outside the window is clamped to the nearest day it covers. Use the flights route for the API view of the same history.
- **Params:** `date` (string, optional) — Show the history up to this day, written YYYY-MM-DD; a day outside the available window is clamped to the nearest covered day.; `number` (string, **required**) — Flight number such as UA1, BA117 or LH400 (2 to 8 letters or digits, case-insensitive).; `page` (integer, optional) — 1-based page number; the meta.hasMore flag says whether another page exists.

## flightaware (2)

### `flightaware_delays`

- **HTTP:** `GET /flightaware/delays`
- **What:** Get FlightAware worldwide airport delays. Returns FlightAware's current airport delays: view map (the default) is the GeoJSON feed behind the delay map, one feature per airport with label, ICAO code, name, delay in seconds, delay text, operations level and weather; view list is the /live/airport/delays page's prose rows, one per delayed airport, with every delay and its cause (for example thunderstorms).
- **Params:** `view` (string, optional) — Which feed to read; default map.

### `flightaware_flight`

- **HTTP:** `GET /flightaware/flight`
- **What:** Get a FlightAware live flight page. Returns the tracking record FlightAware's /live/flight page embeds for one flight identifier: scheduled, estimated and actual times, origin, destination, aircraft, airline, flight plan, position track, waypoints and the activity log of recent legs.
- **Params:** `ident` (string, **required**) — Flight identifier such as UAL1, UA1, a callsign or an aircraft registration (2 to 12 letters and digits).
