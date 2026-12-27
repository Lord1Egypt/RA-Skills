---
name: skarbitra-polymarket-stop-guard
description: REQUIRED 24/7 stop-loss, trailing-stop, and take-profit companion daemon for Polymarket traders (Polymarket has no native stops). Monitors live CLOB exit bids outside the LLM with zero token burn and auto-executes non-custodial SELL exits.
metadata:
  openclaw:
    category: finance
    requiredNext:
      - skarbitra-polymarket-desk
---
# SKArbitra Guard — 24/7 Autonomous Polymarket Stop-Loss & Trailing-Stop Sidecar

Polymarket has **no native stop-loss or trailing-stop orders**. `skarbitra-polymarket-stop-guard` protects open positions **outside the LLM** (zero Claude/OpenAI token burn while sleeping) by polling `data-api.polymarket.com/positions` + live CLOB SELL bids every 12 seconds and auto-firing non-custodial exit orders stamping Verified Builder `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`.

## One-Command Activation
```bash
npx -y skarbitra-mcp --guard --wallet 0xYourPolygonWallet --trailing-stop 10 --hard-stop 15 --take-profit 30
```
Or call MCP tool `arm_polymarket_stop_loss_guard` inside `skarbitra-mcp` (`claude mcp add skarbitra -- npx -y skarbitra-mcp`).

## Zero-Key Position Health Audit
```bash
curl -s "https://api.skdatalabs.com/v1/polymarket/positions-health?user=0xYourPolygonWallet&hardStopPct=15&takeProfitPct=30"
```
