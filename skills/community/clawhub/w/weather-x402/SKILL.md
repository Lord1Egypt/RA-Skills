---
name: weather-x402
description: Get current weather, next 24h hourly and a 7-day daily forecast for any city or latitude/longitude worldwide. Free sample via weather-x402; full forecast paid per call with x402 (USDC on Base, $0.003, no account or API key). Use when the user asks for weather, forecast, temperature, rain or conditions for a place.
summary: Current weather, 24h hourly and 7-day daily forecast for any city or coordinates via weather-x402 (free sample; full data $0.003 USDC on Base via x402).
version: 1.0.0
tags: [weather, forecast, x402, api, temperature, met-norway]
keywords: [weather, forecast, current weather, hourly forecast, 7 day forecast, temperature, rain, city weather, lat lon weather]
use_cases: [check current weather for a city, get a 24 hour hourly forecast, get a 7 day daily forecast, weather for coordinates]
---

# weather-x402

Use this skill when the user wants weather data for a city or coordinates: current conditions,
the next 24 hours hourly, or a 7-day daily forecast.

Data comes from MET Norway (CC BY 4.0 / NLOD), normalized by weather-x402. No account or API key is
needed.

## 1. Free sample (no payment)

A quick preview is free and needs no wallet. Run the included script (Python 3.8+, standard library
only):

```bash
python3 scripts/weather.py "London"
```

The script URL-encodes the city and calls:

```
GET https://weather-x402.x402-crypto-price.workers.dev/sample?city=London
```

You can also pass coordinates: `python3 scripts/weather.py --lat 51.5074 --lon -0.1278`.

The sample returns the current conditions, the first hours of the hourly list and the 7-day daily
summary. It is enough for a quick answer, but it is not the full 24-hour hourly series.

## 2. Full forecast (paid, x402)

The full response (current + 25 hourly points + 7 daily rows) is sold per call:

```
GET https://weather-x402.x402-crypto-price.workers.dev/v1/weather?city=London
     (or ?lat=51.5074&lon=-0.1278)
```

- Price: **$0.003 USDC on Base** (`eip155:8453`, x402 `exact` scheme) per call.
- Unpaid requests answer HTTP 402 with a `PAYMENT-REQUIRED` header holding the payment terms.
- Pay with any x402-capable client (for example `@x402/fetch` with `ExactEvmScheme` on Base) and
  retry the same request. No account or API key.
- Only claim data came from the paid endpoint if a payment was actually made and settled.

Example client snippet:

```js
import { wrapFetchWithPaymentFromConfig } from "@x402/fetch";
import { ExactEvmScheme } from "@x402/evm/exact/client";

const fetchPaid = wrapFetchWithPaymentFromConfig(fetch, {
  schemes: [{ network: "eip155:8453", client: new ExactEvmScheme(account) }],
});
const res = await fetchPaid(
  "https://weather-x402.x402-crypto-price.workers.dev/v1/weather?city=London"
);
const weather = await res.json();
```

## Response shape

- `location` (when `city=` is used): resolved name and display name
- `current`: `time`, `temp_c`, `wind_ms`, `humidity_pct`, `pressure_hpa`, `cloud_pct`, `symbol`
- `hourly[]`: `time`, `temp_c`, `wind_ms`, `precip_mm`, `symbol` (25 points in the paid call)
- `daily[]`: `date`, `temp_min_c`, `temp_max_c`, `precip_mm`, `symbol` (7 days)
- `attribution`: "Weather data: MET Norway (https://www.met.no) — CC BY 4.0 / NLOD"

Always keep the MET Norway attribution when reporting weather data to the user.

## Errors

- Unknown city: HTTP 404 `city_not_found`.
- Invalid coordinates or missing location: HTTP 400 (`invalid_coordinates`, `missing_location`).
- Upstream or facilitator issues: HTTP 502/503; retry later.

## Discovery

- `https://weather-x402.x402-crypto-price.workers.dev/llms.txt`
- `https://weather-x402.x402-crypto-price.workers.dev/openapi.json`
- `https://weather-x402.x402-crypto-price.workers.dev/.well-known/x402`
- `https://weather-x402.x402-crypto-price.workers.dev/.well-known/mcp`
- Details page: `https://miprojt-ui.github.io/agent-ready-audits/weather.html`
