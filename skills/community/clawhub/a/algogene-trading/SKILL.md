---
name: algogene-trading
description: Connect agents to ALGOGENE, the quant/algo trading cloud — 40+ MCP tools for real-time & historical market/economic data, strategy backtesting on 20+ years of tick data, portfolio optimization, and order execution across 30+ brokers (IBKR, Binance, MetaTrader 5, OANDA, OKX, Bybit). Use when the user wants market data, backtests, factor/portfolio analysis, or broker-connected trading via ALGOGENE.
license: MIT
metadata:
  {"nanobot": {"emoji": "📈"}}
---

# ALGOGENE Trading (MCP)

ALGOGENE is a cloud quant-trading platform (algogene.com). This skill tells an agent how to
connect to it and which tools exist. Credentials stay non-custodial: API keys only talk to the
user's own ALGOGENE account; real funds sit at the user's own broker.

## Setup (one time)

1. User needs an ALGOGENE account → get `ALGOGENE_USER` + `ALGOGENE_API_KEY` from algogene.com.
2. Install the MCP server:
   ```
   pip install algogene-mcp-server        # requires Python 3.11+
   ```
   (after v0.1.9: `uvx algogene-mcp-server` works with no install step)
3. Register with the client (Claude Desktop / Cursor / Cline / any MCP client):
   ```json
   {
     "mcpServers": {
       "algogene": {
         "command": "python",
         "args": ["-m", "algogene_mcp_server.main"],
         "env": {
           "ALGOGENE_USER": "<user id>",
           "ALGOGENE_API_KEY": "<api key>"
         }
       }
     }
   }
   ```

## Tool catalog (8 groups, 40+ tools)

- **Instruments/econs spec**: get_instruments, get_instrument_meta, search_instrument, list_econs_series, search_econs_series, get_econs_series_meta
- **Real-time data**: get_realtime_prices, get_realtime_price_24hrchange, get_realtime_exchange_rate, get_realtime_news, get_realtime_weather, get_realtime_econs_calendar, get_realtime_econs_stat
- **Historical data**: get_history_price, get_history_news, get_history_weather, get_history_corp_announcement, get_history_econs_calendar, get_history_econs_stat, strategy_market_perf
- **Account status**: get_session, list_accounts, get_positions, get_balance, get_opened_trades, get_pending_trades, set_account_config
- **Account history**: strategy_trade, strategy_bal, strategy_pos, strategy_pl, strategy_cashflow, strategy_stats, strategy_logs
- **Orders**: open_order, query_order, update_pending_order, update_opened_order, cancel_orders, close_orders
- **Strategy dev**: backtest_run (submit Python strategy to ALGOGENE cloud), backtest_cancel, get_task_status
- **Apps**: app_predict_sentiment, app_asset_allocation, app_portfolio_optimizer(+_custom), app_fourier_prediction, app_market_classifer, app_us_company_filing_hitory, app_algo_generator, app_performance_calculator

## Common workflows

- Market check: search_instrument → get_realtime_prices → get_history_price
- Backtest loop: backtest_run(strategy script) → poll get_task_status → strategy_stats / strategy_pl
- Portfolio: app_portfolio_optimizer (objectives/constraints) or app_asset_allocation (risk level)
- Trade: get_session → list_accounts → get_positions → open_order (see safety rules)

## Safety rules

- NEVER place/update/cancel/close orders (open_order, cancel_orders, close_orders, update_*) without
  the user explicitly confirming instrument, side, size and account.
- Never print or store the API key; it lives in env vars only.
- Backtests and livetest are simulated; real trading routes to the user's own connected broker account.
- Docs: algogene.com/TechDoc (platform) · algogene.com/RestDoc (REST) · REST base https://algogene.com/rest
