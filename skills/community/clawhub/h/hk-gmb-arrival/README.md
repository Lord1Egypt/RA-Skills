# HK Green Mini Bus (GMB) Arrival Skill

## Overview

Real-time arrival information for Hong Kong Green Mini Buses using the official Transport Department ETA API.

Version 1.3.0 adds alphanumeric route support, route-direction and stop discovery, ranked English/Chinese stop matching, structured statuses, richer ETA context, and compact route metadata caching.

## Tools

### searchRoutes

Find which regions serve a route.

```bash
python3 gmb_arrival.py searchRoutes 61m
```

### getRouteInfo

Get origins, destinations, both directions, and ordered stops.

```bash
python3 gmb_arrival.py getRouteInfo 481 NT
```

### getGMBArrival

Get live arrivals for a route and stop.

```bash
python3 gmb_arrival.py getGMBArrival 481 2 "Tsuen Wan Market Street" NT
```

A stop name plus route may be used without a region when the route is unambiguous. Use `getRouteInfo` when a destination or region could identify the wrong direction.

## Status and exit codes

All results include `status` and `message`. `OK` and `NO_ETA_AVAILABLE` return exit code 0. Invalid, ambiguous, not-found, and upstream-failure results return exit code 1.

## Caching

- Route metadata: compact index, refreshed at most every 24 hours
- Route list: 1 hour
- Route details: 5 minutes
- Stop names: 1 week
- ETA: 30 seconds

No runtime cache is bundled in the skill package. A stale compact metadata index is used only after refresh failure and is identified with `usingStaleMetadata: true`.

## Testing

Tests use local fixtures and mocks and do not call live APIs.

```bash
python3 -m unittest discover -s tests -v
```

## Installation

Place the `hk-gmb-arrival` folder in the runtime's skill directory. The script and manifest use paths relative to the skill directory. A Hermes deployment may still place the skill under any location supported by that runtime's `SKILLS_DIR` convention.

Python 3 standard library only.

## Changelog

- **v1.3.0**: Alphanumeric routes, route discovery, ranked bilingual stop matching, structured statuses and exit codes, rich ETA context, compact cache, fixture tests.
- **v1.2.0**: Runtime cache and security hardening.
