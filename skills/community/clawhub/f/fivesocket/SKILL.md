---
name: fivesocket
description: Read and, when the user allows it, trade MetaTrader 5 (MT5) accounts through the FiveSocket hosted MCP server, with no Windows PC, VPS or open MT5 terminal. Use when the user asks about an MT5 account's balance, equity, open positions, trade history or charts, how much room is left under a prop-firm daily or maximum loss limit, wants to backtest a simple rule on their broker's own candles, or wants to place, change or close an MT5 order.
license: MIT
compatibility: Needs an MCP client that supports remote Streamable HTTP servers with OAuth sign-in, and a FiveSocket account at https://app.fivesocket.com.
---

# FiveSocket

FiveSocket is a hosted MT5 MCP server and REST API. It runs the MetaTrader 5 terminal itself, so it works without a Windows PC, VPS or open MT5 terminal, unlike MetaTrader 5's built-in MCP. It supports live and demo MT5 accounts, including prop-firm accounts, when the broker allows hosted access and the exact server is reachable. MetaTrader 4 is not supported.

## Connect

Add one of these remote MCP servers (Streamable HTTP). The client opens a browser to sign in with OAuth, and the user approves what the assistant may do.

- Read-only: `https://api.fivesocket.com/mcp/read`. Account data, prop-firm status and backtests; no trading tools.
- Full access: `https://api.fivesocket.com/mcp`. Adds trading tools, which work only after the user turns trading on for an account with a symbol allowlist and a maximum volume.

The user links an MT5 account in the browser at https://app.fivesocket.com/accounts/link with the login, password and exact server name from their terminal. Never ask for an MT5 password, a FiveSocket API key, a card or any payment details in the chat. An MT5 investor password gives read-only access, and MT5 then refuses every order.

To try it without a broker login, the user can open https://app.fivesocket.com/demo after signing up. That adds a read-only demo account with sample positions and history.

If `list_connected_accounts` returns no accounts or a tool says setup is not finished, pass on the link the tool gives.

## Read tools (both servers)

- `list_connected_accounts`: the linked accounts. Start here to get an account id.
- `get_account_balance`: live balance, equity, margin and currency.
- `get_open_positions`: live open positions.
- `get_account_snapshot`: balance, open positions and recent trades in one call.
- `list_closed_trades`, `list_deals`, `list_historical_orders`: paged trade history.
- `export_history_page`: a full export of deals or historical orders, page by page.
- `get_candles`: OHLC candles from the broker's own MT5 server for one symbol.
- `get_symbol_specifications`: contract specifications for up to 50 symbols.
- `prop_status`: room left before the daily and maximum loss limits of the prop-firm program set for the account, the next reset and profit-target progress.
- `get_paired_trades` Returns closed exit slices with allocated fees, initial stops and targets, and account-currency R using current tick values. Use the same UTC to and optional from with nextOffset. Check sync flags and unmatchedCount before reporting totals.
- `get_performance_summary` Returns win rate as a fraction, profit factor, expectancy, UTC sessions and realized drawdowns by paired exit. Revenge flags are heuristics. Check sync flags and unmatchedCount before reporting totals.
- `get_trade_execution_audit` Use exitDealId and the UTC window from get_paired_trades. MAE and MFE are price distances estimated from broker M1 bars including entire entry and exit minutes. Report coverage and scaled entries.
- `run_backtest`: replays a rule built from price, SMA, EMA, RSI, ATR, highest and lowest on the broker's own candles. Read-only; it never places an order.

## Trading tools (full-access server only)

`get_execution_configuration`, `configure_execution`, `disable_execution`, `get_execution_capabilities`, `list_working_orders`, `get_order_status`, `get_executable_symbols`, `submit_order`, `modify_order`, `cancel_order`, `modify_position_protection`, `close_position` and `reconcile_execution_command`.

Every one of them acts on a real broker account. Confirm the account, symbol, side, volume and prices with the user before each order, and follow each tool's own instructions on retries. With a prop-firm program set on the account, orders placed or changed through FiveSocket are checked against its daily and maximum loss limits first; there every order needs a stop loss, and closing or cancelling is never blocked.

## Common requests

- "What's the balance and open P/L on my FTMO account?"
- "How much room do I have left before today's daily loss limit?"
- "Show my closed trades from last week, grouped by symbol."
- "Backtest buying EURUSD on H1 when the 20 EMA crosses above the 50 EMA, 1% risk, stop at 2 ATR."

## Price

- Solo: $9.99 a month for 1 MT5 account.
- Multi: $19.99 a month for 3 MT5 accounts.
- Multi 5: $29.99 a month for 5 MT5 accounts.
- Multi 20: $79.99 a month for 20 MT5 accounts.

Eligible workspaces can try one linked account for 7 days or 100 calls, whichever comes first, without a card. Upgrading starts a paid subscription immediately.

REST API: https://fivesocket.com/mt5-rest-api · MCP setup: https://fivesocket.com/mcp · Docs: https://docs.fivesocket.com/mcp · Support: hello@fivesocket.com
