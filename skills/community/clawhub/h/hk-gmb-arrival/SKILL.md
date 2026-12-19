---
name: hk-gmb-arrival
description: Real-time arrival information for Hong Kong Green Mini Buses. Supports route discovery, both directions, ranked English and Traditional Chinese stop matching, and structured failures.
version: 1.3.0
source: https://github.com/StevenHo1394/openclaw/tree/main/skills/hk-gmb-arrival
tools:
  - name: searchRoutes
    description: Search for a GMB route across HKI, KLN, and NT.
    command: python3 gmb_arrival.py searchRoutes {route}
    inputSchema:
      type: object
      required: [route]
      properties:
        route:
          type: string
          pattern: "^[0-9]{1,3}[A-Z]?$"
          maxLength: 4
    output:
      format: json
  - name: getRouteInfo
    description: Get route origins, destinations, both directions, and ordered stops.
    command: python3 gmb_arrival.py getRouteInfo {route} {region}
    inputSchema:
      type: object
      required: [route]
      properties:
        route:
          type: string
          pattern: "^[0-9]{1,3}[A-Z]?$"
          maxLength: 4
        region:
          type: string
          enum: ["HKI", "KLN", "NT"]
    output:
      format: json
  - name: getGMBArrival
    description: Get the next arrivals for a GMB route at a stop.
    command: python3 gmb_arrival.py getGMBArrival {route} {direction} {stopName} {region}
    inputSchema:
      type: object
      required: [route, stopName]
      properties:
        route:
          type: string
          pattern: "^[0-9]{1,3}[A-Z]?$"
          maxLength: 4
        direction:
          type: string
          enum: ["1", "2"]
        stopName:
          type: string
          pattern: "^[\\w\\s\\u3400-\\u9fff\\u3400-\\u4dbf.,()\\-/]{1,100}$"
          maxLength: 100
        region:
          type: string
          enum: ["HKI", "KLN", "NT"]
    output:
      format: json

---

# HK Green Minibus Arrival

## Tools

### searchRoutes

Searches the route list and reports whether a route exists in one or more regions.

Example:

```bash
python3 gmb_arrival.py searchRoutes 61m
```

### getRouteInfo

Returns route metadata and ordered stops for both directions. Use this before an ETA lookup when the user gives a destination rather than a direction.

```bash
python3 gmb_arrival.py getRouteInfo 481 NT
```

If the route exists in multiple regions and no region is supplied, the result is `AMBIGUOUS_ROUTE`.

### getGMBArrival

Looks up live arrivals using a route, optional direction, stop name, and optional region.

```bash
python3 gmb_arrival.py getGMBArrival 481 2 "Tsuen Wan Market Street" NT
```

The result includes route, region, direction, origin, destination, stop, arrival data, source, and check time. Existing `stopId`, `stopName`, and string-arrival fields are retained in older examples only; v1.3.0 clients should use the structured fields.

## Route and stop matching

- Routes are trimmed and normalized to uppercase.
- Routes use `^[0-9]{1,3}[A-Z]?$`; examples include `16A`, `40M`, `61M`, and `481A`.
- Stop matching checks English and Traditional Chinese names independently.
- Exact and normalized matches are preferred.
- Prefix, substring, and fuzzy matches are used for partial names.
- Multiple plausible stops return `AMBIGUOUS_STOP`.
- A stop outside the selected direction returns `STOP_NOT_SERVED`.

## Status results

Every tool response includes `status` and `message`:

- `OK`
- `INVALID_INPUT`
- `ROUTE_NOT_FOUND`
- `AMBIGUOUS_ROUTE`
- `AMBIGUOUS_STOP`
- `STOP_NOT_SERVED`
- `NO_ETA_AVAILABLE`
- `UPSTREAM_UNAVAILABLE`

Successful ETA lookup and `NO_ETA_AVAILABLE` exit with code 0. Invalid or failed lookups exit with code 1.

## Caching

- `routes_all.json`: 1 hour
- `route_details.json`: 5 minutes
- `stop_names.json`: 1 week
- ETA responses: 30 seconds
- Compact route metadata index: 24 hours

Runtime caches are not bundled. The route metadata file is downloaded only to refresh the compact GMB index. If refresh fails and a previous index exists, the result includes `usingStaleMetadata: true`.

## Data sources

- `https://data.etagmb.gov.hk`: official Transport Department routes, stops, and ETA
- `https://data.hkbus.app/routeFareList.min.json`: route metadata
- `https://hkbus.github.io/hk-bus-crawling/routeFareList.min.json`: fallback route metadata

## Security

The script uses a fixed HTTPS domain allowlist, URL validation, argument-array subprocess execution, bounded response reads, cache-size checks, and no API credentials. Runtime cache files are written only under the skill `data/` directory.
