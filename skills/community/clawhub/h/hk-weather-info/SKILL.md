---
name: hk-weather-info
description: "Hong Kong weather information from HKO, including current conditions, warnings, and forecasts. Use for questions about Hong Kong weather, temperature, rainfall, or weather forecasts."
version: 1.2.0
author: Steven Ho
license: MIT
github: https://github.com/StevenHo1394/openclaw/tree/main/skills/hk-weather-info
metadata:
  hermes:
    tags: [weather, hong-kong, hko, forecast, temperature, rainfall]
    related_skills: []
  openclaw:
    providers: [hko]
---

# HK Weather Info

## Overview

This skill retrieves Hong Kong Observatory (HKO) OpenData for current conditions, district observations, active warnings and special weather tips, narrative forecasts, and structured nine-day forecasts. It supports Traditional Chinese (`tc`), English (`en`), and Simplified Chinese (`sc`); Traditional Chinese is the default.

HKO OpenData is free and does not require an API key. The CLI uses Python 3.10+ standard-library modules only.

## User interaction

- Infer the language from the user's message. Use `tc` for Hong Kong Chinese unless the user requests English or Simplified Chinese.
- Do not ask for a region when none was specified. Answer for Hong Kong generally.
- For a recognized region with multiple stations, use the registry's preferred station, name it, and mention relevant alternatives. Ask the user to choose only when the choice matters or they request another station.
- Temperature and rainfall may use different stations; identify each station separately.
- If an explicitly requested region cannot be matched, do not silently substitute territory-wide or average data. Explain the mismatch and offer close candidates.

## Data sources

The client uses these HKO OpenData endpoints:

| Dataset | Purpose |
|---|---|
| `rhrread` | Current observations, rainfall period, warning message, and update times |
| `flw` | Territory-wide narrative forecast and outlook |
| `fnd` | Structured daily forecast for up to nine days |
| `warnsum` | Active warning summary |
| `warningInfo` | Warning details when active or requested |
| `swt` | Special weather tips |
| 1-minute CSV | Automatic-weather-station temperatures |

The HKO `flw` forecast is territory-wide and does not contain structured daily temperature/humidity ranges. Use `fnd` for daily values and date-specific questions. Do not invent missing fields.

## Workflow

1. Select the output language from the user's request; default to `tc`.
2. Use current observations for questions about current weather. For general Hong Kong requests, provide a representative HKO temperature and territory station range rather than the first stations in API order.
3. Use `fnd` for weekday, date-specific, and multi-day questions. Resolve weekdays in Hong Kong time to the next occurrence present in HKO's data, including today when applicable.
4. Put active warnings and special tips before ordinary weather details. Never report “no warnings” when warning retrieval failed.
5. Name measurement stations and observation/update times. Mark stale data and state its original timestamp.
6. If a date is outside HKO's current forecast range, say the forecast is unavailable. **Never invent, guess, extrapolate, or substitute another date's forecast.**

### Station selection

The station registry defines preferred temperature and rainfall stations by place. When multiple stations match:

- Use the preferred station by default.
- Name the station used in the response.
- Mention available alternatives when relevant.
- Do not ask the user to choose unless the distinction matters or they request it.
- Never imply that stations in separate neighbourhoods are interchangeable just because the user asked for a broad area such as Kowloon.

For general 1-minute temperature, report an unweighted mean of valid automatic-station readings—not an official territory-wide average. Include the number of stations, range, observation time, and stale status. For a named region with no matching station, report no regional reading instead of falling back to that mean.

## CLI

Run the client from this skill directory:

```bash
python3 scripts/hk_weather.py
python3 scripts/hk_weather.py --region "Tsuen Wan"
python3 scripts/hk_weather.py --lang en --action current
python3 scripts/hk_weather.py --action forecast --days 1
python3 scripts/hk_weather.py --action forecast --days 9
python3 scripts/hk_weather.py --action forecast --date 2026-12-20
python3 scripts/hk_weather.py --action forecast --weekday Saturday --format json
python3 scripts/hk_weather.py --action warnings --format json
python3 scripts/hk_weather.py --action all --format json
python3 scripts/hk_weather.py --force-refresh
```

Options:

- `--region`: place, district, or station; omitted means general Hong Kong weather.
- `--lang tc|en|sc`: output language; default `tc`.
- `--action current|forecast|forecast9|warnings|all`: data to retrieve; default `all`.
- `--days 1..9`: number of forecast days; default `1`.
- `--date YYYY-MM-DD` or `--weekday`: select one HKO forecast day. These options cannot be combined.
- `--format text|json`: output format; default `text`.
- `--details`: include full warning statements.
- `--force-refresh`: bypass fresh cache entries.

For plugin integrations, call the corresponding action with `--format json`: `get_current_weather` uses `current`, `get_forecast` uses `forecast`, and `get_warnings` uses `warnings`. Forecast requests may pass `days` or a specific `date`.

The JSON response includes an overall status, selected region/stations, per-dataset `available`/`stale`/timestamps, current data, forecast, warnings and warning availability, special tips, the 1-minute temperature result, display text, and errors. `PARTIAL_FAILURE` means some data was usable but one or more requested datasets failed; `UPSTREAM_UNAVAILABLE` means no usable data was available. Warning availability is separately represented as `active`, `none`, or `unavailable`.

## Freshness and errors

- Normal cache TTLs vary by dataset: warnings/tips 2 minutes, current observations 10 minutes, narrative forecast 15 minutes, nine-day forecast 30 minutes, and CSV 60 seconds.
- On refresh failure, cached fallback data is usable only if its cache `fetchedAt` is no more than 30 minutes old. Older cache is not served.
- Source observation/update timestamps are checked independently; stale results are labelled with their timestamp.
- The cache directory defaults to `~/.hk_weather_cache`; override it with `HK_WEATHER_CACHE_DIR`.
- Total upstream failure and invalid data produce explicit non-zero CLI exit status. Partial results are clearly marked.

## Common data caveats

- HKO may omit a rainfall `value` for a station; missing values are not zero.
- HKO rainfall data may use a `max` field. Only a present, valid numeric measurement is used.
- Humidity and temperature may be territory reference readings, not regional measurements.
- The 1-minute CSV has language-specific headers and may include a UTF-8 BOM. The client validates required columns, timestamps, station names, and finite numeric temperatures; it does not apply arbitrary temperature outlier cutoffs.
- Weather icon codes are converted to localized descriptions when known; an unknown code is not presented as a meaningful description.
- All date selection uses Hong Kong time (UTC+8).

## Changelog

### v1.2.0 — Structured, safer, multilingual weather data

- Localized CLI labels in Traditional Chinese, English, and Simplified Chinese.
- Added preferred-station matching, alternatives, a meaningful territory summary, and safe regional no-match behavior.
- Added structured warning/tip retrieval, nine-day/date forecasts, and JSON output.
- Added bounded stale-cache fallback, schema validation, atomic cache writes, explicit errors, and offline tests.

### v1.1.0 — Bug fixes and 1-minute temperature CSV

- Added the HKO 1-minute temperature CSV in all three languages.
- Fixed warning-message and forecast-period handling and added English-to-Chinese region aliases.
