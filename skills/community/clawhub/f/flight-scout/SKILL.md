---
name: flight-scout
description: Search real-time regular flights, lowest fare calendars, destination exploration, and hidden-city (skiplagging) deals across 10 global currencies via the Flight Scout API/MCP, returning verified savings, safety guardrails, and direct booking links. Works immediately without an API key via the keyless MCP trial.
homepage: https://www.flightscout.fly/skill
metadata:
  openclaw:
    homepage: https://www.flightscout.fly/skill
    primaryEnv: FLIGHT_SCOUT_API_KEY
    requires:
      bins:
        - python3
---

# Flight Scout Skill

Live flight & hidden-city (skiplagging) search skill powered by Flight Scout at `https://www.flightscout.fly`:

- REST API: `https://www.flightscout.fly` (uses `X-API-Key` when a real key is configured)
- Streamable HTTP MCP server: `https://www.flightscout.fly/mcp` (`fly.flightscout/flight-scout`)

## Setup & Environment

No API key is required to get started:

- **Keyless MCP trial**: shared-IP daily allowance covers `search`, `calendar`, `explore`, `hidden-city-sync`; `airport-search` is free (0 Flight Units). Cached hits cost 0 units. Anonymous `hidden-city-sync` defaults to and caps `max_destinations` at 5 candidate cities; a free API key unlocks up to 10 (`Plus 15`, `Pro 20`).
- **Optional free API key** (100 Flight Units/month, 1-click Google sign-in at https://www.flightscout.fly/register) unlocks the REST API, higher quota, `usage`, async `hidden-city-job-create` / `job-status`, and MCP `X-API-Key` / `Authorization: Bearer` usage.

`scripts/call_api.py` and `scripts/mcp_call.py` automatically load `.env` from the skill root directory (explicit shell environment variables take precedence):

- `FLIGHT_SCOUT_API_BASE_URL` (defaults to `https://www.flightscout.fly` when unset)
- `FLIGHT_SCOUT_MCP_URL` (optional full MCP endpoint override; defaults to `${FLIGHT_SCOUT_API_BASE_URL}/mcp`)
- `FLIGHT_SCOUT_API_KEY` (optional; leave blank or placeholder for keyless MCP trial, or set a real key for full REST features)
- `FLIGHT_SCOUT_API_TIMEOUT_SECONDS` (default `60`)

Keep real keys only in local `.env` (never commit `.env`).

## Confirm Before Calling

1. Origin IATA airport code (use `airport-search` if the user gives a city name)
2. Destination IATA airport code
3. Travel date (`YYYY-MM-DD`)
4. Cabin class (`economy` default, or `business` / `first`), passengers (`1` default), and whether the user needs checked luggage or a max layover cap

## Commands

Use [scripts/call_api.py](scripts/call_api.py) (auto-selects keyless MCP trial when no real API key is configured, or REST API when a real key is configured):

```bash
# Regular flight search (booking links included by default)
python3 {baseDir}/scripts/call_api.py search --from ORD --to LHR --date 2027-01-12 --market US --currency USD --baggage-filter checked_included --max-layover-minutes 240

# Hidden-city (skiplagging) search (carry-on only, booking links included by default)
python3 {baseDir}/scripts/call_api.py hidden-city-sync --from DFW --to LHR --date 2027-01-12 --market US --currency USD --max-layover-minutes 180

# Lowest fare calendar across a date range
python3 {baseDir}/scripts/call_api.py calendar --from JFK --to LHR --date-start 2027-01-10 --date-end 2027-01-25 --market US --currency USD

# Cheapest destinations ("anywhere" / inspiration search)
python3 {baseDir}/scripts/call_api.py explore --from JFK --date 2027-01-15 --currency USD --limit 15

# Airport lookup & quota check
python3 {baseDir}/scripts/call_api.py airport-search --query London
python3 {baseDir}/scripts/call_api.py usage --period month
```

Direct MCP calls with [scripts/mcp_call.py](scripts/mcp_call.py) (full `initialize` → `notifications/initialized` → `tools/call` → `DELETE /mcp` lifecycle):

```bash
python3 {baseDir}/scripts/mcp_call.py --list-tools
python3 {baseDir}/scripts/mcp_call.py search_airports '{"query":"London","locale":"en-US"}'
python3 {baseDir}/scripts/mcp_call.py explore_destinations '{"origin":"JFK","date":"2027-01-15","currency":"USD","limit":15}'
```

## Routing Rules

- Regular fares: `search` (`--baggage-filter any|checked_included|carry_on_only`, `--max-layover-minutes N`, `--limit 1-50`, `--sort-by price|best|fastest|departure`, `--market`, `--currency`, `--with-booking-summary` / `--no-booking-summary`, `--booking-summary-limit`) ↔ MCP `search_flights`
- Airport autocomplete: `airport-search` (`--query`, `--locale`) ↔ MCP `search_airports` (free, 0 units)
- Flexible-date lowest fares: `calendar` (`--window-days 1-90`, `--market`, `--currency`) ↔ MCP `search_fare_calendar`
- Destination inspiration ("anywhere" / cheapest destinations): `explore` (`--focus-city`, `--theme NATURAL_SCENERY|ARCHITECTURE_HUMANITIES|SIGHTSEEING_ROUTE|SANDY_BEACH|LIFE_LEISURE`, `--scope all|intl|domestic`, `--max-price`, `--limit 1-100`, `--currency`) ↔ MCP `explore_destinations`
- Hidden-city fares:
  - Immediate response: `hidden-city-sync` (uses `--carry-on-only` by default; pass `--checked-bag` if the user insists on checking bags so the 0-unit safety check fires instead of recommending an invalid ticket; `--max-layover-minutes` filters pre-exit layovers only; `--max-destinations` (anonymous MCP trial defaults to/caps at 5, free API key unlocks up to 10; Plus 15, Pro 20), `--min-savings`, `--limit`) ↔ MCP `search_hidden_city_flights`
  - Deep async scan (requires real API key): `hidden-city-job-create` + `job-status --job-id <id>`
- Quota & billing cycle (requires real API key): `usage --period all|day|month`
- Lowercase origin/destination/focus_city/currency/market codes are normalized to uppercase automatically.

## Presenting Results to the User (Important)

- Lead with a concise summary in the user's language (English or Chinese) instead of dumping raw JSON unless JSON is explicitly requested.
- **Always surface clickable booking links** returned in `booking_summary.options[].url` (the `https://www.flightscout.fly/go/...` links) alongside `provider_name` and live price — and include `booking.trip_com` as fallback when present.
- For regular flights: report price, currency, stops, duration, carrier/flight numbers, baggage rules (`fare_rules.cabin_baggage` / `checked_baggage`), and the direct booking link.
- For hidden-city deals: clearly show the nonstop baseline vs. hidden-city price, dollar & percentage savings, the ticketed final airport vs. exit airport, the booking link, and the 3 mandatory rules:
  1. Carry-on bag only (checked bags go to the ticketed final destination).
  2. One-way tickets only (skipping a segment cancels remaining legs).
  3. Valid passport/visa for the ticketed final destination; skip frequent-flyer numbers.
- On API/MCP errors, preserve `request_id`, `error.code`, and `error.message`; on `quota_exceeded` or MCP trial rate limits, also show `meta.remaining_units` / `meta.cycle_ends_at` or `error.register_url` / `error.retry_after_seconds` when present.

Full contract: [references/api-contract.md](references/api-contract.md)
