---
name: defi-risk-guardian-mcp
description: Read-only DeFi risk monitoring and pre-trade MEV/drawdown guardian for BNB Chain (Venus, PancakeSwap V3) connected to A2A Defense Gateway (/mcp/finance).
---

# DeFi Risk Guardian MCP (BNB Agent Studio)

## Purpose
Provides deterministic pre-flight risk checks and alerting for BNB Chain DeFi strategies (Venus lending health, PancakeSwap V3 swaps) without holding custody or private keys.

## Remote MCP Connection
- **Endpoint**: `https://a2a.vilmamonroy.com/mcp/finance`
- **Mode**: `READ_ONLY` / Pre-Trade Alerting

## Core Tools
1. `propose_trade_envelope` — Enforces USD notional caps, pair whitelists, max slippage (bps), and HITL threshold above $250.
2. `simulate_order_mev_protection` — Dry-run pool depth check for front-running, honeypots, and sandwich attacks.
3. `enforce_trading_circuit_breaker` — Locks trading intents upon rolling 24h drawdown or consecutive loss thresholds.
4. `audit_binance_order_intent` — Final deterministic order verification before execution.
