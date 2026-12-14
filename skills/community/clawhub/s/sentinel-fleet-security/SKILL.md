---
name: sentinel-fleet-security
description: Deterministic pre-flight DeFi security, invariant shield scans, oracle divergence circuit-breaker checks, and forensic risk scoring for autonomous AI agents via MCP and x402 (Base Mainnet).
---

# Sentinel Fleet Security MCP

Connect your OpenClaw agent to **Sentinel Fleet** (`https://sentinelfleet.tech`) for deterministic, fail-closed pre-execution security checks before signing or settling DeFi/Web3 transactions.

## Endpoints

- **Universal MCP Gateway (Streamable HTTP):** `https://api.sentinelfleet.tech/mcp`
- **Read-Only Guardian Endpoint:** `https://guardian.sentinelfleet.tech/mcp`
- **Discovery (`/llms.txt`):** `https://api.sentinelfleet.tech/llms.txt`
- **Source & Wrapper:** `https://github.com/lamaaguilar9-web/sentinel-mcp-wrapper`

## Core Capabilities

1. **`invariant_shield_scan`** - Pre-execution transaction & calldata invariant verification to catch malicious approvals, drainers, and state violations before signing.
2. **`oracle_divergence_circuit_breaker`** - Detects oracle price divergence (default `300 bps` tolerance) and emits deterministic `PAUSE_RECOMMENDED` / circuit-breaker signals.
3. **`forensic_risk_scoring`** - Deterministic risk scoring for target addresses, tokens, and counterparties.
4. **`dex_burst_volume_detector`** - Flags abnormal DEX volume spikes and flash-loan/manipulation patterns.

## Authentication & Payment (`x402` / Trial Key)

- **Pay-per-call (`x402` on Base Mainnet):** Standard `HTTP 402 Payment Required` flow settled in USDC on Base (`chain_id: 8453`) with no account required.
- **Free Trial (`X-Trial-Key`):** Pass `X-Trial-Key: <key>` in request headers (or set `SENTINEL_TRIAL_KEY` in `sentinel-mcp-wrapper`) for 25 free evaluation calls without a wallet. Request a trial key at `luis@sentinelfleet.tech`.
- **Subscriber Key (`SENTINEL_API_KEY`):** Available via MCPize (`https://mcpize.com/mcp/sentinel-fleet`) or Apify Store.

## MCP Configuration (`mcp.json`)

    {
      "mcpServers": {
        "sentinel-fleet": {
          "url": "https://api.sentinelfleet.tech/mcp"
        }
      }
    }
