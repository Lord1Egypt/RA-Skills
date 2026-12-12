---
name: a2a-latam-p2p-shield
description: LATAM P2P spread intelligence (PEN/ARS/COP/BRL/MXN via Yape/Plin/PIX/SPEI) and exact Decimal FIFO crypto tax reconciliation via remote MCP (/mcp/finance) with B402 USDC support.
---

# A2A LATAM P2P Shield & Crypto Tax FIFO Skill

## Purpose
Protects LATAM crypto traders and autonomous OTC/P2P agents from micro-limit trap ads, abnormal FX spreads, and FIFO tax reconciliation errors.

## Remote MCP Connection
- **Finance Vertical**: `https://a2a.vilmamonroy.com/mcp/finance`
- **Legal/Tax Vertical**: `https://a2a.vilmamonroy.com/mcp/legal`
- **x402 / B402 Manifest**: `https://a2a.vilmamonroy.com/.well-known/x402.json`

## Core Tools
1. `get_latam_p2p_spread_intel` — Evaluates P2P buy/sell quotes vs official FX rates, flags `TRAP_MICRO_LIMIT` ads and counterparty risk scores (0–100) across `PEN`, `ARS`, `COP`, `BRL`, `MXN`.
2. `conciliate_crypto_tax_lot` — Deterministic `Decimal` FIFO cost-basis, realized PnL (USD + local fiat), and remaining lot inventory.

## Monetization & Settlement
- `initialize` and `tools/list` are always open (HTTP 200).
- Paid calls settle via **B402 / x402 USDC** (`PAYMENT-REQUIRED` / `PAYMENT-SIGNATURE`) or **L402 Lightning**.
