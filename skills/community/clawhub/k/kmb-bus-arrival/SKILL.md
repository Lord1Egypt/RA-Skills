---
name: kmb-bus-arrival
description: Retrieve KMB bus arrivals and route-stop coverage as structured JSON.
version: 1.3.1
author: Steven Ho
repository: https://github.com/StevenHo1394/kmb-bus-arrival
tools:
  - name: getArrival
    description: Get verified live arrival times for a route and stop. Returns structured JSON.
    command: python3 kmb_bus.py getArrival {route} {stop_name} {direction}
    inputSchema:
      type: object
      required: [route, stop_name]
      properties:
        route:
          type: string
          pattern: '^[A-Za-z0-9]{1,16}$'
          maxLength: 16
        stop_name:
          type: string
          pattern: '^[\w\s\u4e00-\u9fff\(\)（）\-]{1,50}$'
          maxLength: 50
        direction:
          type: string
          enum: [outbound, inbound]
    output:
      format: json
  - name: validateStop
    description: Verify whether a route serves a stop without fetching ETAs. Returns structured JSON.
    command: python3 kmb_bus.py validateStop {route} {stop_name} {direction}
    inputSchema:
      type: object
      required: [route, stop_name]
      properties:
        route:
          type: string
          pattern: '^[A-Za-z0-9]{1,16}$'
          maxLength: 16
        stop_name:
          type: string
          pattern: '^[\w\s\u4e00-\u9fff\(\)（）\-]{1,50}$'
          maxLength: 50
        direction:
          type: string
          enum: [outbound, inbound]
    output:
      format: json
  - name: listRouteStops
    description: List ordered stops for a KMB route, optionally filtered by direction. Returns structured JSON.
    command: python3 kmb_bus.py listRouteStops {route} {direction}
    inputSchema:
      type: object
      required: [route]
      properties:
        route:
          type: string
          pattern: '^[A-Za-z0-9]{1,16}$'
          maxLength: 16
        direction:
          type: string
          enum: [outbound, inbound]
    output:
      format: json
---

# KMB Bus Arrival

Retrieve real-time KMB bus arrival information using the official KMB Open Data API (`data.etabus.gov.hk`).

## Installation

```bash
# Place kmb_bus.py and SKILL.md in your skills directory
# Requires: Python 3.8+, internet access to data.etabus.gov.hk
python3 -m pip install -r requirements.txt
```

## Usage

### Hermes CLI / OpenClaw

```bash
# Get arrivals for route E31 at Panda Hotel
python3 kmb_bus.py getArrival E31 "Panda Hotel"

# Get arrivals for route 265M at Chung On Street
python3 kmb_bus.py getArrival 265M "Chung On Street"

# Check whether route 269M serves Kwai Fong Estate
python3 kmb_bus.py validateStop 269M "Kwai Fong Estate"

# List outbound stops for route 269M
python3 kmb_bus.py listRouteStops 269M outbound
```

### Commands and parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `route` | string | KMB route number (e.g., `E31`, `265M`, `269M`) |
| `stop_name` | string | English or Chinese stop name. Partial matches return candidates for clarification. |
| `direction` | string | Optional `outbound` or `inbound` filter |

`validateStop` uses `route` and `stop_name` but does not request ETAs. `listRouteStops` uses `route` and an optional `direction`.

## Result handling

All commands return JSON. Treat `status` as authoritative:

- `OK`: Answer only from verified `matches[].etas`; keep direction and destination clear.
- `SERVED`: The route is verified to serve the stop.
- `STOP_NOT_SERVED`: Say the route does not serve the stop. This status requires fresh data for both directions and all required stop-name lookups.
- `AMBIGUOUS_STOP`: Ask the user to choose from `candidates`; do not select silently.
- `NO_ETA_AVAILABLE`: Say the stop is served but a current ETA is unavailable.
- `PARTIAL_DATA`: Say the result could not be fully verified. Identify failed directions or stale data; never infer that the route does not serve the stop.
- `UPSTREAM_UNAVAILABLE`: Say the information could not be verified. Do not estimate ETAs or coverage from general knowledge.
- `ROUTE_NOT_FOUND`: State that the route could not be found.
- `INVALID_INPUT`: Ask for corrected input.

The JSON contract is documented in [output-schema.json](./output-schema.json).

Never turn a partial place-name match into a claim that a station, estate, or landmark is served. Never quote an ETA not present in the returned matches. `service_type` is an internal API identifier; do not show it to passengers.

## Implementation Details

- **Script**: `kmb_bus.py` — commands `getArrival`, `validateStop`, and `listRouteStops`
- **API**: `https://data.etabus.gov.hk/v1/transport/kmb/`
  - `/route/` — route and direction metadata
  - `/route-stop/` — ordered route-stop index
  - `/stop/` — stop names and coordinates
  - `/eta/{stop_id}/{route}/{service_type}` — live ETA data
- **Timezone**: All times in HKT (UTC+8)
- **Cache**: Static route and stop data is fresh for 30 seconds. Older data is refreshed before use; if refresh fails, stale data can only support provisional positive matches under `PARTIAL_DATA`. Stale data must never prove `STOP_NOT_SERVED`.
- **Cache location**: `%LOCALAPPDATA%\kmb-bus-arrival\cache` on Windows; `~/.cache/kmb-bus-arrival` elsewhere. Set `KMB_CACHE_DIR` to override.
- **ETA freshness**: ETAs are fetched live and are not cached.
- **Retries**: Up to 2 retries for transient errors, 5-second timeout per attempt, 15-second overall request deadline.
- **Tests**: `python3 -m unittest -v test_kmb_bus`

## Version History

### v1.3.1 (2026-12-16)
- Fixed the versioning issue

### v1.2.3 (2026-12-15)
- Structured JSON output with explicit statuses and exit codes
- 30-second static-data cache with fail-closed stale-data handling
- Direction-aware matching and coverage commands
- Fixture-based tests

### v1.2.2 (2026-09-13)
- Security fixes per ClawHub audit
- API call budget raised to 100, timeouts increased to 3s
- Fixed datetime.utcnow() deprecation
- Added README.md, flattened directory structure

### v1.2.1 (2026-08-22)
- Full removal of caching — all API calls are fresh
- Plain-text errors for getArrival
- Auto-direction and alternate stop ID fallback retained
- Single command: `getArrival <route> <stop_name>`
- Removed legacy commands: `getRouteDirection`, `getRouteInfo`, `getBusStopID`, `getNextArrivals`

## Related Skills

- `hk-gmb-arrival` — Green minibus (GMB) real-time arrival (different operator)
- `hong-kong-info` — General HK info services including franchised bus real-time occupancy

## References

- `references/clawhub-security-audit-2026-09-13.md` — ClawHub A.I.G security audit findings and remediation (T09 command injection, E1 external transmission, SDI-4 capability mismatch)
