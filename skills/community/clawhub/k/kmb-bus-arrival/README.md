# KMB Bus Arrival

> **WARNING: Sorry that v1.3.0 is INCORRECT! Please update to v1.3.1 IMMEDIATELY!**

Retrieve real-time KMB bus arrival information using the official KMB Open Data API (`data.etabus.gov.hk`).
Version 1.3.1 returns structured JSON and distinguishes verified results from ambiguous, incomplete, or unavailable data.

## Installation

```bash
# Place kmb_bus.py and SKILL.md in your skills directory
# Requires: Python 3.8+, internet access to data.etabus.gov.hk
python3 -m pip install -r requirements.txt
```

## Usage

```bash
# Get arrivals for route E31 at Panda Hotel
python3 kmb_bus.py getArrival E31 "Panda Hotel"

# Get arrivals for route 265M at Chung On Street
python3 kmb_bus.py getArrival 265M "Chung On Street"

# Get arrivals for route 265M at 荃灣眾安街 (Chinese)
python3 kmb_bus.py getArrival 265M "荃灣眾安街"

# Check whether a route serves a stop (does not fetch ETAs)
python3 kmb_bus.py validateStop 269M "Kwai Fong Estate"

# List a route's stops in one direction
python3 kmb_bus.py listRouteStops 269M --direction outbound
```

Install test dependencies with `python3 -m pip install -r requirements-dev.txt`, then run `python3 -m unittest -v test_kmb_bus`.

Examples:

```bash
python3 kmb_bus.py getArrival 269M "葵芳邨"
python3 kmb_bus.py getArrival 269M "Kwai Fong"
python3 kmb_bus.py getArrival 269M "Ma On Shan"
```

The first query can return exact matches for both directions. The second returns `AMBIGUOUS_STOP` with candidates, and the third returns `STOP_NOT_SERVED` only when both directions and required stop data are fresh and complete.

### Parameters

| Parameter   | Type   | Description                                                                 |
| ----------- | ------ | --------------------------------------------------------------------------- |
| `route`     | string | KMB route number (e.g., `E31`, `265M`, `269M`) — alphanumeric, max 16 chars |
| `stop_name` | string | English or Chinese stop name — max 50 chars; partial matches return candidates |
| `direction` | string | Optional `outbound` or `inbound` filter |

## JSON results

All commands emit JSON to stdout. Arrival times include an ISO 8601 timestamp and minutes from the single `fetched_at` time. `display_text` is passenger-friendly and does not expose internal service-type codes.
The [JSON Schema](./output-schema.json) defines the shared result contract.

```json
{
  "schema_version": "1.0",
  "status": "OK",
  "route": "269M",
  "query": { "stop_name": "Kwai Fong Estate" },
  "matches": [
    {
      "stop_id": "BB04686A2E0D7578",
      "name_en": "KWAI FONG ESTATE",
      "name_tc": "葵芳邨",
      "direction": "outbound",
      "sequence": 20,
      "destination_en": "CHO YIU",
      "destination_tc": "祖堯",
      "match_type": "exact",
      "etas": [
        {
          "eta": "2026-12-15T18:29:31+08:00",
          "minutes": 19,
          "remark_en": null,
          "remark_tc": null,
          "remark_sc": null
        }
      ],
      "remarks": []
    }
  ],
  "candidates": [],
  "source": "data.etabus.gov.hk",
  "fetched_at": "2026-12-15T18:10:10+08:00",
  "static_data_stale": false,
  "agent_instruction": "Answer using only the verified results. Preserve stop order, destination, and direction."
}
```

### Statuses and exit codes

| Status | Meaning | Exit code |
|---|---|---:|
| `OK` | Command completed with verified arrival or route-stop data | 0 |
| `SERVED` | `validateStop` verified the stop | 0 |
| `STOP_NOT_SERVED` | Both directions and required stop data loaded; no match | 0 |
| `AMBIGUOUS_STOP` | Partial or multiple plausible matches; choose from `candidates` | 0 |
| `NO_ETA_AVAILABLE` | Stop verified, but no current ETA is available | 0 |
| `ROUTE_NOT_FOUND` | Route is not present in the loaded route data | 3 |
| `INVALID_INPUT` | Input validation failed | 2 |
| `PARTIAL_DATA` | Required direction/data failed or stale data is being used provisionally | 4 |
| `UPSTREAM_UNAVAILABLE` | Required data could not be fetched and no stale fallback is available | 4 |

`STOP_NOT_SERVED` is never returned if either direction or any required stop-name data is missing or stale. A one-direction failure returns `PARTIAL_DATA`, even if the loaded direction has no match.

## Features

- **Direction-aware results**: Keeps inbound and outbound results separate and includes each destination.
- **Fail-closed matching**: Exact matches are returned; partial names produce candidates rather than a silent selection.
- **Ranked candidates**: Whole-token matches rank ahead of prefixes and substrings; candidate lists include a score and are capped at 10.
- **Structured output**: JSON statuses, machine-readable matches, candidates, and agent instructions.
- **Static data cache**: Route, route-stop, and stop-name data are fresh for at most 30 seconds; ETAs are always fetched live.
- **Stale fallback**: Failed refreshes may use stale static data only for provisional positive matches, marked `PARTIAL_DATA`; stale data cannot prove a stop is not served.
- **Coverage commands**: `validateStop` checks coverage without ETAs; `listRouteStops` returns ordered stops.
- **Strict input validation**: Route and stop name validated against allowlist patterns and length limits.
- **No shell interpolation**: Arguments are parsed as command-line values.
- **Rate limiting**: Max 10 requests/minute per process.
- **API call budget**: Max 100 API calls per invocation.

## Security

This skill has been hardened per ClawHub security audit (v1.2.2):

- Removed obsolete tool declarations that didn't match implementation
- Strict input validation and argument parsing (no shell interpolation)
- Local rate limiting (10 req/min) and API call budget (100 calls/invocation)
- Explicit SSL certificate verification with certifi CA bundle
- Machine-readable failures without internal stack traces

## API

- **Base**: `https://data.etabus.gov.hk/v1/transport/kmb/`
- **Endpoints used**:
  - `/route/` — route and direction metadata
  - `/route-stop/` — ordered route-stop index
  - `/stop/` — stop names and coordinates
  - `/eta/{stop_id}/{route}/{service_type}` — live ETA rows, checked against route-stop data
- **Timezone**: All times in HKT (UTC+8)
- **Cache freshness**: 30 seconds for static data; ETAs are not cached
- **Cache location**: `%LOCALAPPDATA%\kmb-bus-arrival\cache` on Windows; `~/.cache/kmb-bus-arrival` elsewhere. Set `KMB_CACHE_DIR` to override.
- **Retries**: 2 retries for transient errors, 5-second timeout per attempt, 15-second overall request deadline

## Version History

### v1.3.1 (2026-12-16)

- Fixed the versioning issue

### v1.2.3 (2026-12-15)

- Added JSON output, explicit statuses, and exit codes
- Added deterministic exact/partial stop matching and coverage commands
- Added 30-second static-data cache with fail-closed stale-data handling
- Added fixture-based tests for matching, ETA validation, failures, and cache freshness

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

## License

MIT-0
