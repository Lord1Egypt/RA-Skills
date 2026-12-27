# Exceptions Reference

Default to StrategyTask tools for all standard `wallet_copy`, `snipe`, `x_callout`, and `pump_callout` workflows across `solana`, `bsc`, and `robinhood`. Only use the two exceptions below when specifically needed.

Note: Raw `call <operation>` passes the full MCP tool argument object (`{ path, query, headers, body }`). Always inspect `schema <operation>` first. Never call `placeCellOrder` directly via `call` — always use `order buy|sell`.

## 1. Copy Trade by FOMO Handle

Generic StrategyTask endpoints reject creating or modifying `fomo_handle` because FOMO handle binding verification runs on the legacy copy-trade endpoint.

Inspect its live schema and invoke via `call`:
```bash
npx -y @apm-fun/cli@0.1.0 schema createCopyTradeConfig
npx -y @apm-fun/cli@0.1.0 call createCopyTradeConfig --json @copy-fomo.json
```

Apply the same confirmation rule (recap chain, wallet, target FOMO handle, amounts, and slippage before executing).

## 2. Standalone Auto-Sell Tasks

Standalone auto-sell rules are independent resources (`/v1/auto-sell-tasks`), not a view over generic strategy tasks.

Discover and inspect the `*AutoSellTask` tools on demand:
```bash
npx -y @apm-fun/cli@0.1.0 ops AutoSellTask
npx -y @apm-fun/cli@0.1.0 schema createAutoSellTask
npx -y @apm-fun/cli@0.1.0 call createAutoSellTask --json @autosell.json
```

Recap chain, wallet, token/conditions, and trigger thresholds before creating, updating, or deleting an auto-sell task.
