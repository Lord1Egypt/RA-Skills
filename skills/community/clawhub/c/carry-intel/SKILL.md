---
name: carry-intel
description: Query real-time Hyperliquid funding carry (with embedded Carry Console UI), Base Morpho/Aave lending markets, Solana Jupiter Lend 89-vault heat, pre-trade safety gates, portfolio stress audits, and institutional dossiers over x402 v2 or OAuth 2.1.
metadata:
  openclaw:
    requires:
      bins:
        - curl
        - node
    primaryEnv: NONE
---

# Carry Intel (`xyz.defi402/carry-intel@1.5.0`) — Cross-Chain DeFi Risk, Carry & Pre-Trade Intelligence

Machine-priced impersonal DeFi telemetry over **x402 v2** (Base mainnet `eip155:8453` + Solana mainnet USDC via Coinbase CDP), **OAuth 2.1 + PKCE**, prepaid `ck_...` keys, or Direct Base/Solana USDC flat-rate subscriptions (`sk_sub_...` / `sk_reseller_...`). Zero private-key custody. Use `GET https://api.defi402.xyz/pricing` as the canonical live price source.

## Remote MCP Server (`xyz.defi402/carry-intel@1.5.0`)

Connect with zero local installation — includes the built-in **Carry Console MCP App UI** (`ui://carry-intel/opportunities`) embedded directly on `carry_opportunities`:

```json
{"mcpServers":{"carry-intel":{"url":"https://api.defi402.xyz/mcp"}}}
```

### 12 Curated Non-Overlapping MCP Tools

| Tool | Price | HTTP Route | Purpose |
|---|---|---|---|
| `defi_market_pulse_free` | **FREE** | `GET /defi/pulse/free` | 3-venue live DeFi risk & yield thermometer (Hyperliquid, Base, Solana) |
| `billing_check_balance` | **FREE** | `GET /account/status` | Check prepaid balance, subscription tier, wholesale quota & expiry |
| `billing_claim_credits` | **FREE** | `POST /credits/claim` | Checkout guide or on-chain Base/Solana USDC credit key issuance |
| `defi_pretrade_gate` | **$0.01** | `GET /defi/pretrade-gate` | Single-asset safety gate: HL basis/L2 (`coin`), Solana SPL mint (`mint`), Base ERC-20 (`token`) |
| `carry_digest` | **$0.01** | `GET /carry/digest/latest` | Latest daily settled-prints Hyperliquid funding digest (Markdown) |
| `carry_verdicts` | **$0.02** | `GET /carry/verdicts` | Tracked Hyperliquid `EDGE`/`BASELINE`/`NEG` verdicts with live L2 & 7d/30d execution intel |
| `carry_anomalies` | **$0.02** | `GET /carry/anomalies` | 177-market Hyperliquid extreme funding & mark-vs-oracle dislocation scanner |
| `carry_opportunities` | **$0.03** | `GET /carry/opportunities` | Full-universe spot-hedgeable carry scan + embedded Carry Console UI (`ui://carry-intel/opportunities`) |
| `base_lending_markets` | **$0.02** | `GET /defi/base-lending/markets` | Unified Base Morpho Blue + Aave V3 risk overview & sortable per-pool table (`detail="summary"|"full"`) |
| `jupiter_lend_vaults` | **$0.02** | `GET /defi/jupiter-lend/vaults` | Unified Solana Jupiter Lend liquidation heat & 89-vault risk table (`detail="summary"|"full"`) |
| `defi_portfolio_stress_audit` | **$0.35** | `POST /defi/portfolio-stress-audit` | Cross-venue portfolio shock survival (`-10%/-25%/-50%`), carry & exit order |
| `defi_institutional_dossier` | **$0.85** | `POST /defi/institutional-dossier` | Cross-venue institutional dossier with correlation regime & fractional-Kelly sizing |

> Companion x402 dev toolkit MCP (`help.x402/x402-help@1.2.0`): `https://x402.help/mcp` (6 pure `x402_*` tools).

## Authentication & Self-Serve Access

1. **Free 15-Call Starter Key (`$0.15`):** `POST https://api.defi402.xyz/signup/free-key` or interactive OAuth 2.1 consent at `https://api.defi402.xyz/oauth/authorize`.
2. **Per-Call x402 v2 (`PAYMENT-SIGNATURE` or `_meta["x402/payment"]`):** Dual-chain USDC on Base (`eip155:8453`, `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` -> `0x66999517c519eDE00e6092ec066D1D8194023f22`) or Solana (`solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp`, `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` -> `GFJi5pZX5TDsSh8bZM2wo4WaCYabzZw16G17VqiSNGnh`).
3. **Prepaid Credit Key (`Bearer ck_...`):** `POST https://api.defi402.xyz/credits/x402-topup` (`$1.00`) or `POST https://api.defi402.xyz/credits/claim` (Base/Solana USDC `$1–$1,999/24h`).
4. **Direct Base/Solana USDC Subscriptions (`Bearer sk_sub_...` / `sk_reseller_...`):** Quote at `GET https://api.defi402.xyz/checkout/usdc/quote?sku=pro&promo=LAUNCH25` (`trial-7d` `$6.99`, `hub` `$19/mo`, `watch` `$29/mo`, `pro` `$149/mo`, `desk` `$399/mo`, `reseller` `$299/mo` with weighted wholesale units) and claim via `POST https://api.defi402.xyz/checkout/usdc/claim`.

## Payment Approval Gate

Before signing any paid x402 call, show the user the route, exact USDC amount, network, asset, `payTo`, resource URL, and `maxTimeoutSeconds`. Obtain explicit, transaction-specific user approval before signing. Without approval, stop at the HTTP 402 challenge and prefer free endpoints (`defi_market_pulse_free`, `GET /defi/pulse/free`, `GET /carry/digest/free`, `GET /benchmarks/false-hedges`, `GET /verify`).

## Trust Anchors

- Production Portal: https://defi402.xyz · Carry Intel Portal: https://carryintel.xyz · x402 Dev Hub: https://x402.help
- Public Settled-Prints Track Record: https://github.com/TheArkofTech/hl-carry-public
- Pricing, License & Discovery: https://api.defi402.xyz/pricing · https://api.defi402.xyz/license · https://api.defi402.xyz/.well-known/x402 · https://api.defi402.xyz/openapi.json
