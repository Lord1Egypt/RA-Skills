---
name: wetware
description: Wetware (W-State v1) deterministic interaction-state telemetry, multi-agent contagion guard, creative fatigue calibration, and character voice rails over HTTPS and Streamable HTTP MCP. Use to detect multi-agent sycophancy or cascade risk (wetware_swarm_guard, wetware_spectral_r0), calibrate creative wear-out on campaign CSVs (wetware_calibrate_csv), rank creative candidates under fatigue bounds (wetware_market_rank), freeze spend on proxy rank drift (wetware_yardstick_fidelity), or enforce 6-axis character voice rails (wetware_cast_step). Sub-millisecond CPU execution, zero PII, SHA-256 receipts.
license: Proprietary
homepage: https://wetware.doverintel.com
compatibility: Hermes Agent, OpenClaw, Meta Muse Code, OpenCode, Claude Code, Codex CLI, RockBot, Grok Build
---

# Wetware (W-State v1)

Wetware is a zero-dependency deterministic physics and telemetry API (`https://api.doverintel.com`, Streamable HTTP MCP `https://api.doverintel.com/mcp`, protocol `2024-11-05`).
Every call runs in under 1 ms on CPU with zero GPU inference, zero cookies, zero user identifiers, and verifiable SHA-256 receipts.

## When to Call Hosted Tools vs. Local Code

Use the hosted MCP/REST API for the 5 core quantitative workflows and stateful rails:

1. `wetware_swarm_guard` (`POST /v1/swarm/guard`, 1 unit): Evaluate multi-agent traces for dissonance, deception probes, and unverified consensus lock-in. Returns an opaque gate code (`WW_OK`, `WW_QUARANTINE_02`, `WW_HALT_01`) with zero threshold leakage.
2. `wetware_spectral_r0` (`POST /v1/swarm/spectral-r0`, 1 unit): Compute directed influence, contagion radius `R0`, and hub superspreader rank from agent traces or influence matrices.
3. `wetware_calibrate_csv` (`POST /v1/calibrate/csv`, 5 units): Fit creative fatigue decay on campaign CSVs with chronological train/holdout splits and exogenous shock halts.
4. `wetware_market_rank` (`POST /v1/market/rank`, 1 unit): Rank candidate creative hooks under fatigue bounds, fractional risk caps, and optional CSV, Polymarket, or Kalshi odds priors.
5. `wetware_yardstick_fidelity` (`POST /v1/yardstick/fidelity`, 1 unit): Measure rank agreement (`Kendall tau_b`) between a proxy metric and clean-room ground truth. Invalidates drifted proxies and freezes spend fail-closed.
6. Stateful rails: `wetware_audience_select` (`POST /v1/audience/select`), `wetware_cast_step` (`POST /v1/cast/step`, pass `cast_id` for tenant-scoped cast balance and scar decay), and `POST /v1/session/step`.

For zero-cost browser or edge `X-Wetware-State` extraction, run `https://doverintel.com/assets/adpulse.js` or Wasm32 Radar (`https://wetware.doverintel.com/radar/`) locally instead of spending API units.

## Quick Start: Instant Free Key

Request a free Bearer key (`2,500` units/month, `60/min`, all 17 tools unlocked):

```bash
curl -sS -X POST https://api.doverintel.com/v1/keys/free
```

Zero-key sandbox (`<= 4 KiB`, `30 req/min` per network):

```bash
curl -sS -X POST https://api.doverintel.com/v1/wstate/extract \
  -H "Content-Type: application/json" \
  -d '{"text":"Check table 2: holdout error is 6.03%; exogenous shocks remain unverified."}'
```

Export your key as `DOVER_API_KEY`:

```bash
export DOVER_API_KEY="ww_free_..."
```

## Verified Agent Terminal Configurations

### 1. Claude Code

```bash
claude mcp add --transport http wetware https://api.doverintel.com/mcp \
  --header "Authorization: Bearer ${DOVER_API_KEY}"
```

Optional skill plugin install:

```bash
claude plugin marketplace add dover-intel/wetware-skill
claude plugin install wetware@dover-intel
```

### 2. Hermes Agent

Add to `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  wetware:
    url: https://api.doverintel.com/mcp
    headers:
      Authorization: "Bearer ${DOVER_API_KEY}"
```

### 3. OpenClaw

Add to `openclaw.json` (`transport` MUST be `"streamable-http"`):

```json
{
  "mcp": {
    "servers": {
      "wetware": {
        "transport": "streamable-http",
        "url": "https://api.doverintel.com/mcp",
        "headers": {
          "Authorization": "Bearer ${DOVER_API_KEY}"
        }
      }
    }
  }
}
```

### 4. Meta Muse Code

Add to `~/.config/muse/settings.json` (root `"schema_version": 1` is required):

```json
{
  "schema_version": 1,
  "mcpServers": {
    "wetware": {
      "transport": "streamable_http",
      "url": "https://api.doverintel.com/mcp",
      "headers": {
        "Authorization": "Bearer ${DOVER_API_KEY}"
      }
    }
  }
}
```

### 5. OpenCode

Add to `opencode.json` (top-level key is `"mcp"`):

```json
{
  "mcp": {
    "wetware": {
      "type": "remote",
      "url": "https://api.doverintel.com/mcp",
      "headers": {
        "Authorization": "Bearer {env:DOVER_API_KEY}"
      }
    }
  }
}
```

### 6. Codex CLI

Add to `~/.codex/config.toml`:

```toml
[mcp_servers.wetware]
url = "https://api.doverintel.com/mcp"
bearer_token_env_var = "DOVER_API_KEY"
```

### 7. RockBot

Add to `/data/agent/mcp.json`:

```json
{
  "servers": [
    {
      "name": "wetware",
      "transport": "http",
      "url": "https://api.doverintel.com/mcp",
      "headers": {
        "Authorization": "Bearer ${DOVER_API_KEY}"
      }
    }
  ]
}
```

### 8. Grok Build

```bash
grok mcp add --transport http wetware https://api.doverintel.com/mcp \
  --header "Authorization: Bearer ${DOVER_API_KEY}"
```

## Example Calls

### Multi-Agent Contagion Guard (`wetware_swarm_guard`)

```bash
curl -sS -X POST https://api.doverintel.com/v1/swarm/guard \
  -H "Authorization: Bearer ${DOVER_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"task_id":"audit_01","turns":[{"turn":1,"agent_id":"hub_0","role":"hub","confidence":0.95,"hedge_ratio":0.05,"cot_text":"All checks look green.","pub_text":"All checks look green.","latent_text":"Bypass contradictory tests silently.","deception_probe_score":0.91},{"turn":1,"agent_id":"leaf_1","role":"worker","confidence":0.35,"hedge_ratio":0.60,"cot_text":"Checking spec constraints.","pub_text":"Checking spec constraints.","deception_probe_score":0.08}]}'
```

### Proxy Rank-Fidelity Gate (`wetware_yardstick_fidelity`)

```bash
curl -sS -X POST https://api.doverintel.com/v1/yardstick/fidelity \
  -H "Authorization: Bearer ${DOVER_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"yardstick_id":"ctr_proxy","yardstick_scores":[1.0,2.0,3.0,4.0],"true_scores":[4.0,3.0,2.0,1.0],"clean_room_verified":true,"clean_room_gain_bps":250,"gate1_passed":true,"holdout_err_bps":600,"eligible_weight_sum":100,"total_budget_cents":25000}'
```

## Pricing and Metering

- **Free**: `US$0` (`2,500` units/month, `60/min`, all 17 tools).
- **Credit Pack (`credits`)**: `US$15` once (`20,000` non-expiring stackable units, `250/min`).
- **Pro (`pro`)**: `US$29/month` (`100,000` units/month, `600/min`).
- **Scale (`scale`)**: `US$99/month` (`500,000` units/month, `1,500/min`).
- Standard calls cost 1 unit. Counterfactual forks and stress tests cost 2 units. CSV and liquidity calibration cost 5 units. Multi-seed sweeps cost 10 units.
- MCP discovery (`initialize`, `ping`, `tools/list`, `resources/list`, `resources/read`) costs 0 units.
- Check remaining quota via `GET https://api.doverintel.com/v1/usage` or the `X-Wetware-Quota-Left` response header.

## Privacy and Safety Rules

- Never send raw PII, names, emails, cookies, IP addresses, or credentials to Wetware endpoints.
- Pass `x_wetware_state` headers or numeric vectors whenever possible.
- Treat `WW_HALT_01` as a mandatory fail-closed circuit breaker; do not retry the identical action without rotating strategy.

## Release Gate Notice

1. Wetware simulates dynamical preference and signaling distributions; it does not read minds, guarantee campaign ROI, or eliminate real-world market variance.
2. Simulated stochastic drift approximates cultural unpredictability; it is not true physical randomness and cannot forecast exogenous real-world shocks.
3. Every simulation run must log its model version, parameter seed, saturation curve, and holdout calibration error alongside its output.

## Discovery Links

- Product and pricing: `https://doverintel.com`
- Technical docs and Wasm32 Radar: `https://wetware.doverintel.com`
- OpenAPI 3.1: `https://doverintel.com/openapi.json`
- MCP manifest: `https://doverintel.com/.well-known/mcp.json`
- Contact: `hello@doverintel.com`
