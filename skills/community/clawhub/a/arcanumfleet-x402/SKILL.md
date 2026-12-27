---
name: arcanumfleet-x402
description: Pay-per-query x402 v2 & MCP agent tools from ArcanumFleet — Solana SPL rug-checks, multi-chain token prices, EVM honeypot checks, Polymarket odds, Hyperliquid funding, BTC perp regime, URL safety, and web extraction (no API keys required).
---

# ArcanumFleet x402 & MCP Tools (`@arcanumfleet`)

**Built by ArcanumFleet** — deterministic AI agents, x402-monetized APIs, and production Solana / EVM tooling. Zero API keys required: agents pay per call over HTTP 402 (x402 v2) on Base, Solana, Avalanche, Polygon, Arbitrum (USDC), or XRPL (RLUSD / XRP).

---

## 1. Discovery & MCP Endpoints
- **Primary Remote MCP (Streamable HTTP, 25 tools):** `POST https://arcanumfleet.com/mcp`
- **Always-On Edge MCP Mirror (Cloudflare Workers, 25 tools):** `POST https://edge.arcanumfleet.com/mcp`
- **XRPL MCP Rail (RLUSD / XRP drops):** `POST https://arcanumfleet.com/mcp-xrpl` (Edge mirror: `https://edge.arcanumfleet.com/mcp-xrpl`)
- **x402 Discovery Manifest:** `GET https://arcanumfleet.com/.well-known/x402.json`
- **OpenAPI Spec / Portal / Privacy:**
  - `GET https://arcanumfleet.com/openapi.json`
  - `GET https://arcanumfleet.com/x402`
  - `GET https://arcanumfleet.com/privacy`
- **Official MCP Registry IDs:** `com.arcanumfleet/mcp` (`1.2.1`), `io.github.LarynaB/arcanumfleet-mcp-server` (`npx arcanumfleet-mcp-server@1.2.1`)
- **Contact:** `contact@arcanumfleet.com`

---

## 2. Direct x402 v2 REST Endpoints
| Method & Public URL | Price (USDC) | Free Sample | What the Agent Gets |
| :--- | :--- | :--- | :--- |
| `GET https://api.arcanumfleet.com/api/x402/pulse` | `$0.001` (`1000`) | `/api/x402/pulse/sample` | Live sanitized Solana SPL momentum & audit signals |
| `GET https://api.arcanumfleet.com/api/x402/audit?mint=<SPL_MINT>` | `$0.002` (`2000`) | `/api/x402/audit/sample` | Solana SPL rug-check & safety verdict |
| `GET https://edge.arcanumfleet.com/api/x402/polymarket` | `$0.002` (`2000`) | — | Live Polymarket top prediction market odds, 24h volume & liquidity |
| `GET https://api.arcanumfleet.com/api/x402/regime` | `$0.002` (`2000`) | — | Live SOL/BTC macro regime (`RISK-ON` / `NEUTRAL` / `RISK-OFF`) & RSI-14 |
| `GET https://api.arcanumfleet.com/api/x402/engrams` | `$0.003` (`3000`) | `/api/x402/engrams/sample` | Distilled Solana order-flow & risk heuristics |

---

## 3. Highlighted MCP Tools (`POST /mcp`, JSON-RPC `tools/call`)
- **`arcanum_token_price`** (`$0.001` USDC) — Fast multi-chain token price, 24h change & liquidity (`Solana`, `Base`, `ETH`).
- **`arcanum_url_safety`** (`$0.001` USDC) — URL redirect chain, HTTPS, latency & security headers (`HSTS`/`CSP`/`XFO`/`XCTO`).
- **`arcanum_web_extract`** (`$0.001` USDC) — Clean LLM-ready page text & metadata extraction from any public URL.
- **`arcanum_evm_honeypot_check`** (`$0.002` USDC) — EVM honeypot, buy/sell tax & LP depth check (`Base`, `ETH`, `Arbitrum`, `Polygon`, `Avalanche`).
- **`arcanum_audit`** (`$0.002` USDC) — Full Solana SPL rug-check & safety verdict.
- **`arcanum_perp_funding`** (`$0.002` USDC) — Live Hyperliquid perpetual funding rates, mark price & open interest.
- **`arcanum_btc_perp_regime`** (`$0.005` USDC) — Directional BTC perpetual regime (`UP` / `DOWN` / `WAIT`) with EMA & EWMA vol.
- **`arcanum_token_gate_verdict`** (`$0.005` USDC) — Empirically calibrated Solana/Avalanche token gate verdict.

---

## 4. Standard x402 v2 Payment Flow
1. Send an unpaid request (`Content-Type: application/json`, and for MCP `Accept: application/json, text/event-stream`).
2. Server responds with `HTTP 402` + JSON body + base64 `PAYMENT-REQUIRED` header (`amount`, `maxTimeoutSeconds: 300`, `mimeType: "application/json"`).
3. Retry the exact request with the signed x402 v2 payload in `PAYMENT-SIGNATURE` (or `X-PAYMENT`) — or on `/mcp-xrpl`, the validated 64-char XRPL tx hash in `X-PAYMENT`.
4. Server settles and returns `HTTP 200` + base64 `PAYMENT-RESPONSE` receipt header.

---

## About ArcanumFleet & Fixed-Price Builds
- **5-for-5 CoinGecko × Superteam Solana "Long Tail" Shipments:** Delivered five live, open-source production apps across AI Agents, Trading, RWA Analytics, Consumer Wallet Intelligence, and Seeker Mobile.
- **x402 & MCP Discovery Native:** Production HTTP-402 payment-gated agent endpoints and MCP tool registries designed for autonomous machine-to-machine consumption.
- **Audit-Grade Engineering:** Strict server-side credential isolation, deterministic scoring with explicit attribution, and zero silent fallbacks.
- **Work With Us (Fixed-Price Packages):** Need an x402-monetized agent API, custom Solana/EVM analytics terminal, or native Seeker mobile app? Explore fixed-price engineering packages at https://arcanumfleet.tech/agency.
