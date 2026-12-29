---
name: zeroterm
description: Query ZeroTerm.com official SEC EDGAR filings, US Treasury yield curves, Black-Scholes options math, and stateless 4-provider BYOK live equities/options via Remote MCP (POST https://www.zeroterm.com/mcp).
---

# ZeroTerm.com Agent Skill (24 MCP Tools)

Connect any MCP-compatible agent to `POST https://www.zeroterm.com/mcp` (Protocol `2025-03-26`).

## 20 Free Public Tools (No API Key Needed)
- `screen_equities_sec`: Screen ZeroTerm's ~1,500 indexed US equities & ETFs (from the full NYSE/NASDAQ/ARCA catalog) using official SEC XBRL fundamentals, 8-K catalysts, and Form 4 insider buys.
- `get_company_profile_sec`: Retrieve official SEC EDGAR XBRL fundamentals, annual history, 8-K filings, and Form 4 insider trades for any NYSE/NASDAQ/ARCA catalog ticker cached in R2.
- `get_sec_filings_and_8k`: Retrieve recent official SEC Form 8-K material event filings filtered by ticker or item code.
- `get_insider_trades_form4`: Retrieve official SEC Form 4 open-market insider purchases (P) and sales (S).
- `get_macro_yield_curve`: Retrieve official US Treasury daily par yield curve (1M–30Y), 2s10s spread, VIX, Fed Funds, and HY OAS.
- `compute_options_greeks_and_em`: Compute Black-Scholes-Merton price, Greeks, 64-step American CRR price, implied volatility, and 1-sigma expected move.
- `get_etf_holdings_and_exposure`: Retrieve top holdings & concentration for any flagship US ETF (SPY, QQQ, VOO, SMH, SCHD) or reverse ETF exposure ('which ETFs hold NVDA?').
- `get_global_markets_snapshot`: Retrieve global equity indices, 18 commodities + history, 24 sovereign 10Y bonds, 64 crypto pairs, global G10/EM forex pairs, 5-feed market movers, IPO calendar, 93 global exchanges, US real-time/intraday marquee tape, dividends, and splits.
- `get_market_outcome_bridges`: Retrieve ZeroTerm's 6-engine empirical Outcome Bridges powered by unified buildCheckpointInsights(). Market-only kinds (omit symbol): year-end, fomc, macro-year-end. Ticker-only kinds (require symbol): fy, earnings-reactions, volatility, splits-returns. Dual kinds (market-wide without symbol, or ticker-scoped with symbol): h1, drawdowns, seasonality.
- `get_macro_correlations`: Compute cross-asset Pearson correlation matrices (7x7 daily US Treasury/FRED macro over 30D/90D/1Y and 10x10 monthly commodities over 1Y/5Y) plus the 0-100 Macro Stress Composite score.
- `get_sector_rotation`: Compute the 11-sector GICS SPDR Relative Rotation Graph (RRG vs SPY: RS-Ratio, RS-Momentum, quadrant classification), Cyclical vs Defensive risk regime, and multi-horizon alpha.
- `analyze_portfolio_xray`: Analyze 1–12 US stocks/ETFs (or institutional preset) with Equal-Weight, Inverse-IV30 Risk-Parity, and Revenue-Weight allocations, sector concentration risk, hidden Stock∩ETF & ETF∩ETF overlap, and fresh SEC 8-K/Form 4 catalysts.
- `get_stock_etf_exposure`: Retrieve every flagship US ETF holding a given stock (via official SEC N-PORT filings), portfolio weight rankings, primary asset-class channel, and Top-10 passive co-held peer stocks.
- `get_factor_leaders`: Rank US equities across ZeroTerm's 4-Factor Institutional Quant Studio (composite, SEC XBRL quality, revenue growth, real 20D RV lowVol resilience, and 8-K/Form 4 catalyst breadth) with optional GICS equity sector filter (excludes ETFs) and sector dispersion cohorts.
- `get_market_breadth`: Compute ZeroTerm's US Market Breadth & Sector Internals Studio (Advance/Decline ratio, participation regime, S&P 500 vs Nasdaq 100 breadth, 11 GICS sector internals, and SEC XBRL cash-flow/filing breadth).
- `get_volatility_regime`: Retrieve ZeroTerm's Volatility Regime & Tail-Risk Monitor (FRED CBOE VIX regime & 1Y percentile, HY credit OAS & 2s10s stress flags, and cross-sectional real 20D realized volatility dispersion across US equities and 11 GICS sectors).
- `get_cashflow_fortresses`: Rank US equities across ZeroTerm's Balance Sheet Fortress & Free Cash Flow Studio (official SEC EDGAR XBRL Net Cash fortresses, Cash/Debt coverage tiers, FCF Margin %, FCF dollars, and 11-sector cash generation cohorts; excludes ETFs).
- `get_insider_cluster_buys`: Retrieve ZeroTerm's SEC Form 4 Insider Cluster Buying & Executive Conviction Studio (multi-insider clusters >=2 buyers, CEO/CFO/President 3x conviction weighting, 11-sector insider flow & net buy/sell tape; excludes ETFs).
- `get_dividend_safety`: Score US equity dividend payers across ZeroTerm's Dividend Safety, FCF Payout Coverage & Yield-Trap Studio (SEC EDGAR XBRL FCF coverage, Fortress Payers, yield-trap flags, 11-sector cohorts & separated ETF income; sector filter excludes ETFs).
- `get_sector_rotation_studio`: Compute ZeroTerm's GICS Sector Rotation, Relative Strength & Macro Cycle Studio (11-sector 24-bar RS-Ratio vs 5-bar RS-Momentum RRG, Cyclical vs Defensive risk spread, quadrant leaders & FRED/Treasury macro cycle overlay).

## 4 Stateless BYOK Live Tools (Per-Request Headers Only)
Send `X-ZeroTerm-Provider` (`massive` | `alpaca` | `finnhub` | `tradier`) and `X-ZeroTerm-Api-Key` (plus `X-ZeroTerm-Api-Secret` and optional `X-ZeroTerm-Feed` `iex` | `sip` for Alpaca, or `X-ZeroTerm-Sandbox: true` for Tradier):
- `get_live_quote_snapshot`: Stateless BYOK live equity quotes (1–10 symbols). Requires X-ZeroTerm-Provider & X-ZeroTerm-Api-Key headers.
- `get_live_options_chain`: Stateless BYOK live options chain & Greeks. Requires X-ZeroTerm-Provider & X-ZeroTerm-Api-Key headers.
- `screen_live_movers_byok`: Stateless BYOK live market gainers or losers (Massive/Alpaca). Requires X-ZeroTerm-Provider & X-ZeroTerm-Api-Key headers.
- `get_live_bars_and_volatility`: Stateless BYOK OHLC bars with Close-to-Close RV, Yang-Zhang RV, and ATR. Requires X-ZeroTerm-Provider & X-ZeroTerm-Api-Key headers.

Zero credentials are ever stored in D1, R2, KV, or logs.

## Mandatory Disclaimer
ZeroTerm.com is an independent, zero-JavaScript financial data interface and Bring-Your-Own-Key (BYOK) market screener terminal. Public pages display official government filings and macroeconomic releases (SEC EDGAR, US Treasury, and Federal Reserve) alongside clearly labeled illustrative demo market fixtures; live equities and options data are fetched exclusively via the user's own third-party API credentials (Massive, Alpaca, Finnhub, or Tradier) without redistribution. All analytics, Greeks, volatility metrics, and screener outputs are provided for informational and research purposes only and do not constitute investment, trading, tax, or legal advice.

[Data provided by Twelve Data](https://twelvedata.com).
