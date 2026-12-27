---
name: unitcostlab-outdoor-event-weather-guard
description: "Venue weather alert overlap — Check current US NWS notices against admission, clearance, event and departure times. Find a delay within venue hours for review only. No safety clearance. ($0.04/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/outdoor-event-weather-guard
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: compliance-legal
  pricing_usd: "0.04"
  mcp_url: https://api.unitcostlab.com/mcp/outdoor-event-weather-guard
  openapi_url: https://api.unitcostlab.com/openapi/outdoor-event-weather-guard.json
---

# Venue weather alert overlap

Check current US NWS notices against admission, clearance, event and departure times. Find a delay within venue hours for review only. No safety clearance.

- **Audience**: US event operators and venue coordinators
- **Domain**: Outdoor event planning
- **Pricing**: 4 credits (`$0.04` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <2s snapshot
- **Live Tool Page**: https://api.unitcostlab.com/tools/outdoor-event-weather-guard
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/outdoor-event-weather-guard.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-outdoor-event-weather-guard": {
      "url": "https://api.unitcostlab.com/mcp/outdoor-event-weather-guard",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `outdoor_event_weather_guard`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/outdoor-event-weather-guard`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/outdoor-event-weather-guard" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"venue":[-97.75,30.25],"time_zone":"America/Chicago","country":"US","starts":"2026-06-01T18:00:00-05:00","ends":"2026-06-01T20:00:00-05:00","observed_at":"2026-06-01T17:40:00-05:00","nws_alerts":[{"id":"demo","event":"Severe Thunderstorm Warning","severity":"Severe","onset":"2026-06-01T23:30:00Z","expires":"2026-06-02T00:30:00Z","geometry":{"type":"Polygon","coordinates":[[[-98,30],[-97,30],[-97,31],[-98,31],[-98,30]]]}}]}'
```

### Example Input JSON

```json
{
  "venue": [
    -97.75,
    30.25
  ],
  "time_zone": "America/Chicago",
  "country": "US",
  "starts": "2026-06-01T18:00:00-05:00",
  "ends": "2026-06-01T20:00:00-05:00",
  "observed_at": "2026-06-01T17:40:00-05:00",
  "nws_alerts": [
    {
      "id": "demo",
      "event": "Severe Thunderstorm Warning",
      "severity": "Severe",
      "onset": "2026-06-01T23:30:00Z",
      "expires": "2026-06-02T00:30:00Z",
      "geometry": {
        "type": "Polygon",
        "coordinates": [
          [
            [
              -98,
              30
            ],
            [
              -97,
              30
            ],
            [
              -97,
              31
            ],
            [
              -98,
              31
            ],
            [
              -98,
              30
            ]
          ]
        ]
      }
    }
  ]
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
