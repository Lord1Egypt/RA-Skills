# Hong Kong Weather Info

An OpenClaw skill for retrieving Hong Kong Observatory (HKO) weather information in Traditional Chinese, English, or Simplified Chinese.

## Features

- Current conditions and regional observations
- Active weather warnings and special weather tips
- Narrative and nine-day forecasts, including date-specific lookups
- Automatic weather station readings from HKO's 1-minute temperature CSV
- Text or structured JSON output, with bounded cache fallback and explicit data status

## Requirements

- Python 3.10 or later
- No third-party Python packages or HKO API key

## Quick start

Run from this directory:

```bash
python scripts/hk_weather.py
python scripts/hk_weather.py --region "Tsuen Wan"
python scripts/hk_weather.py --lang en --action forecast --days 9
python scripts/hk_weather.py --action warnings --format json
```

See [SKILL.md](./SKILL.md) for the complete usage guide, supported options, data freshness behavior, and response rules.
