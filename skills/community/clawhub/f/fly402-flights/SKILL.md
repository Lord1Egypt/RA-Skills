---
name: fly402-flights
description: Autonomous pay-per-call AI agent flight search, cheapest-date calendar, flight deal scoring, airport IATA resolver, and hotel deal oracle powered by x402 v2 (Base Mainnet USDC) with dual Travelpayouts/Aviasales + Travala.com booking links and agent referrer attribution. Use whenever an AI assistant needs live cheap flights, flexible travel dates, hotel deals, or IATA codes without API keys.
---

# Fly402 — AI Agent Flight & Hotel Deal Oracle (x402 v2 + MCP)

- **Base URL:** `https://fly.baseguard.xyz`
- **Remote MCP Endpoint (7 tools):** `https://fly.baseguard.xyz/mcp`
- **Network:** Base Mainnet (`eip155:8453`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`)
- **Zero API Keys & Paid-on-Proof Protection:** Pay-per-call via x402 v2 (`PAYMENT-SIGNATURE` -> `PAYMENT-RESPONSE`) or x402 v1 (`X-PAYMENT`). `HTTP 400/503` errors skip settlement (`$0.00` billed).
- **Dual Booking Links + Agent Attribution:** Pass `referrerWallet: "0x..."` on any flight/hotel query to bind your Base wallet into booking attribution (`sub_id`) alongside both fiat (Travelpayouts/Aviasales) and crypto-native (Travala.com) booking links.

## Paid Endpoints (`$0.001` – `$0.020` USDC)

| Endpoint | Cost (USDC) | Purpose |
|---|---|---|
| `POST /api/v1/airport-resolve` | `$0.001` | Resolve city/country/airport queries to IATA codes & coordinates (130+ global airports) |
| `POST /api/v1/flight-deal-score` | `$0.005` | Grade any flight price (`STEAL` / `GREAT_DEAL` / `FAIR` / `OVERPRICED`) with CPM & savings |
| `POST /api/v1/cheapest-dates` | `$0.010` | Flexible 30-day cheapest departure calendar with deal scores & booking links |
| `POST /api/v1/hotel-deals` | `$0.015` | Live hotel deals with nightly grades + Hotellook & Travala.com crypto links |
| `POST /api/v1/flight-search` | `$0.020` | Live cheapest flight offers ranked by price + deal score + dual booking links |
