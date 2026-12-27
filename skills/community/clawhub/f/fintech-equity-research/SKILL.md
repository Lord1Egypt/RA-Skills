---
name: fintech-research
description: >
  100% free equity research toolkit with global market support (US, HK, CN).
  Provides 24 analysis skills across 4 command families (/probe, /dive,
  /track, /landscape): standardized Signal Block outputs, plain-language
  summaries, plus zero-dependency valuation (DCF, Reverse DCF, EPV, EVA,
  Monte Carlo) and forensic engines (Beneish M-Score, Altman Z-Score).
  Data via local MCP server (yfinance, SEC EDGAR, HKEX, FRED - all free)
  on local agents, or the host's own market-data plugin on hosted agents.
  Use when analyzing stocks, screening sectors, valuing companies, or
  tracking portfolios.
license: MIT
---


# Fintech Research Toolkit

Transform your AI agent into a professional equity research analyst for **global equity markets** — all 100% free. Works in two modes:

- **MCP mode** (local agents: Claude Code, Copilot CLI, Cursor, Windsurf): the local MCP server in `mcp-server/` fetches and caches free market data automatically.
- **Hosted mode** (cloud agents: Kimi, ChatGPT, etc. where no local process can run): **skip the MCP server entirely** and use the host's own market-data plugins/tools (e.g., iFinD, Yahoo Finance plugins) as the data layer. The analysis methodology, valuation engines, forensic checks, and output standards below apply unchanged.

## ⛔ Non-Negotiable Rules (MANDATORY on every analysis)

1. **Latest data first.** Always use the most recently published reporting period available from the data source — never rely on memory or training data for financials. For HK/CN tickers prefer annual + latest interim (quarterly/semi-annual); cross-check the report's publish date. State the exact period used in the Data & Sources header.
2. **Signal Block required.** Every `/dive`, `/value`, and `/track` output MUST end with the standardized Signal Block (BULLISH/NEUTRAL/BEARISH + Score/10 + Confidence + Horizon + Action + Conviction), followed by a machine-readable JSON footer, followed by the Plain-Language Summary (普通投资者解读: what it means / key drivers / biggest risk / who it suits / next steps). See `community-skills/_shared/signal-block.md`.
3. **Data & Sources header.** Every analysis opens with: as-of date, exact reporting periods used, data source/tool, and confidence.
4. **Thesis invalidation.** State the specific conditions under which the thesis breaks, and 3–5 key tracking variables.

## What This Skill Provides

### 4 Command Families

| Command | Purpose | Example |
|---------|---------|---------|
| `/probe` | Thematic discovery, supply-chain scanning, alt-plays | "Screen US semiconductor stocks" or "Find HK EV supply chain" |
| `/dive` | Single-company deep analysis | "Dive into AAPL" or "Analyze 0700.HK business model" |
| `/track` | Position tracking, thesis validation, event radar | "Track NVDA position" or "Monitor my HK portfolio" |
| `/landscape` | Macro research across CN-HK-US | "Compare US vs HK tech valuations" |

### 24 Analysis Skills

- **14 Core skills**: themes, supply-chain, alt-plays, business-model, financial-forensics, earnings-scorecard, reporting-quality, management, watchlist, thesis-check, event-radar, yield-curve, trade-flows, labor-market
- **Deep-dive workflows** (initiating-coverage, earnings-analysis, thesis-tracker, etc.) provided inline within the core skill set

### Valuation & Forensic Engines (Zero-Dependency Scripts)

| Script | Capability |
|--------|------------|
| `scripts/valuation.py` | 3-scenario DCF, Reverse DCF, EPV, EVA, Monte Carlo, PVGO, Kelly-lite sizing — stdlib only |
| `scripts/forensic.py` | Beneish M-Score, Altman Z-Score, earnings quality, red-flag detector, A/B/C/D credibility grade — stdlib only |

### Free Data MCP Server

A local MCP server (`mcp-server/server.py`) providing 10 tools across three markets:

**US Equities:**
| Tool | Data Source | Free Basis |
|------|-------------|------------|
| `get_ticker_info` | yfinance | Open source |
| `get_price_history` | yfinance | Open source |
| `batch_ticker_info` | yfinance | Open source |
| `get_sec_filings` | SEC EDGAR | Official free API |
| `get_macro_data` | FRED | Official free API |

**Hong Kong Equities:**
| Tool | Data Source | Free Basis |
|------|-------------|------------|
| `get_ticker_info` | yfinance | Open source |
| `get_hkex_disclosures` | HKEX News | Public access |
| `get_ah_spread` | yfinance | Open source |

**Global / All Markets:**
| Tool | Data Source | Free Basis |
|------|-------------|------------|
| `get_news_signals` | NewsAPI + RSS | Free tier |
| `fiscal_calendar` | Local JSON | Self-maintained |
| `run_sql` | SQLite cache | Local |

## Market Coverage

### US Equities
- **yfinance**: Quotes, fundamentals, history for all US tickers (AAPL, MSFT, GOOGL, NVDA, TSLA, META, etc.)
- **SEC EDGAR**: Official filings (10-K, 10-Q, 8-K)
- **FRED**: Treasury yields, Fed Funds, CPI, unemployment, DXY
- **NewsAPI**: US market news with sentiment

### Hong Kong Equities
- **yfinance**: Quotes, fundamentals, history for all `.HK` tickers
- **HKEX News**: Regulatory announcements scraping
- **65 Pre-configured tickers**: Hang Seng Top 50 + tech leaders
- **AH Spread**: A-share vs H-share premium/discount
- **Stock Connect**: Northbound/southbound flow

### A-Share Equities (via Connect)
- **AH Spread**: Cross-market price comparison
- **yfinance**: Limited coverage via `.SS` / `.SZ`

## Setup

**Local agents (MCP mode):**
```bash
git clone https://github.com/fredtai/Fintech-research.git
cd Fintech-research
pip install -r requirements.txt
# /mcp → confirm fintech-data server connected → then /probe, /dive, /track, /landscape
```

**Hosted agents (Kimi, ChatGPT, etc.):** no setup — upload this skill package and use the host's market-data plugin as the data source. All command files, skills, and engine logic below work unchanged; only the data-fetch step differs.

## Optional API Keys (enhanced features, not required)

- `FRED_API_KEY` — fred.stlouisfed.org (free) for US macro data
- `NEWS_API_KEY` — newsapi.org (free, 100 req/day) for global news

## Personalization

- `.claude/mode.md` — `new` or `experienced` investor mode
- `.claude/style.md` — depth(quick/balanced/deep), tone(professional/conversational), coverage(global/us-only/hk-only)

> The `.claude/` directory is the conventional location for agent instructions. Agents following the Agent Skills standard read these files regardless of vendor.

## License

MIT — see LICENSE file.
