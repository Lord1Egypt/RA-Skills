---
name: trading-alert
description: Create and manage crypto, stock, index and commodity market alerts with Trading Alert (tradingwithalert.com). Use when the user wants a price alert, crypto alert or market monitoring for Binance spot, USD-M futures (perpetuals) or TradFi perpetuals, such as BTC, ETH, SOL, NVDA or gold, including price levels, percentage moves, pumps and dumps, volume spikes, funding rates, long/short ratio, RSI, MACD, Bollinger Bands, chart patterns or Chan theory (缠论) signals. Also use to check a current price or funding rate, or to list, change, pause, delete or review these alerts. Triggers include "price alert", "crypto alert", "funding rate alert", "notify me when BTC", "watch this coin", "盯盘", "行情监控", "价格提醒", "币价提醒", "涨跌提醒", "放量提醒", "资金费率提醒", "币安", "警报".
metadata:
  openclaw:
    emoji: "🔔"
    homepage: https://tradingwithalert.com/en/ai/
---

# Trading Alert

Trading Alert watches markets around the clock and pushes a notification to the user's Telegram, Discord, Feishu, DingTalk, WeCom or webhook when a condition is met. It cannot place orders or access exchange accounts.

## Connection

The tools come from the remote MCP server `https://tradingwithalert.com/api/mcp`. If tools such as `create_alert` are not available, the server is not connected yet. In Claude Code the user connects it with:

```bash
claude mcp add --transport http trading-alert https://tradingwithalert.com/api/mcp
```

and then signs in through `/mcp`.

In OpenClaw:

```bash
openclaw mcp add trading-alert --url https://tradingwithalert.com/api/mcp --transport streamable-http --auth oauth
openclaw mcp login trading-alert
```

Other apps: https://tradingwithalert.com/en/ai/

Signing in opens tradingwithalert.com, where the user chooses view-only or management access. Never ask the user to paste an access key or password into the chat.

If only read tools are available, the user granted view-only access. They can reconnect with management access from the same page.

## Tools

| Tool | Purpose |
| --- | --- |
| `search_symbols` | Find a pair by prefix and see which markets list it |
| `get_price`, `get_funding_rate` | Current price; current funding rate |
| `list_alert_types` | Every alert type and indicator, with required parameters and supported markets |
| `get_account_status` | Active-alert quota and which notification channels are ready |
| `list_alerts`, `get_alert_history` | Existing alerts; past triggers in the last 90 days |
| `create_alert`, `update_alert` | Create; change a threshold or cooldown |
| `pause_alert`, `resume_alert`, `delete_alert` | Manage an existing alert by id |

## Choosing a market

- `spot`: spot pairs, e.g. BTCUSDT
- `usdm`: USD-M perpetuals. Same symbol names as spot, but a different price and the only market with long/short ratios, basis and sentiment
- `tradfi`: stock, index and commodity perpetuals, e.g. NVDAUSDT, XAUUSDT

The same symbol can exist in several markets. If the user did not say which one and it matters, ask; otherwise state the market you used.

## Choosing a type

| The user says | `type` | Also needed |
| --- | --- | --- |
| "when BTC breaks 100k" | `price_above` | `target_price` |
| "if ETH drops under 3000" | `price_below` | `target_price` |
| "if it moves 3% in 5 minutes" | `change_any` | `window`, `change_percent` |
| "if it pumps / dumps 5% in an hour" | `change_up` / `change_down` | `window`, `change_percent` |
| "when volume spikes" | `volume` | nothing, the threshold is automatic |
| "when funding goes above 0.05%" | `funding_above` / `funding_below` | `funding_rate_percent` (-0.1 to 0.1) |
| "RSI overbought", "double top", "golden cross", "7-day high", "open interest jumps", "背驰" | `indicator` | `signal_type` from `list_alert_types` |
| "warn me before a contract is delisted" | `indicator` | `signal_type: contract_delist` (usdm or tradfi) |
| "tell me when a new contract is listed" | `indicator` | `signal_type: new_listing`; no `symbol`, covers the whole market |

## Good to know

- Price alerts fire when the price **crosses** the target. A `price_above` target already below the current price only fires after the price falls under it and rises again. Compare with `get_price` before creating one and tell the user if the target is already passed.
- Percentages are plain percent numbers: `3` means 3%, `0.05` means 0.05%.
- Alerts repeat after the cooldown (default 60 minutes) until paused or deleted. Slow indicators use a fixed 240 minutes.
- Each user can have 30 active alerts. Pausing one frees a slot.
- A channel must be set up at https://tradingwithalert.com/settings before alerts can be created.
- To change an alert's pair, type or indicator, create the new one first and then delete the old one.
- Deleting cannot be undone. Before deleting several alerts, show the list and get the user's confirmation.
- After creating an alert, repeat back the pair, market, condition, cooldown and channels.
- Signals are informational. Do not present them as investment advice or as a prediction.
