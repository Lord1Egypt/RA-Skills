---
name: multi-timeframe-stock-crypto-forex-scanner
description: Professional-grade technical analysis and trade setup generator across 15m, 1H, 4H, and 1D timeframes for stocks, cryptocurrencies, and forex pairs with strict risk guardrails.
version: 1.0.1
category: Trading & Investing
tags:
  - technical-analysis
  - multi-timeframe
  - stock-scanner
  - crypto-trading
  - forex-strategy
  - risk-management
triggers:
  - "scan [ticker/asset]"
  - "analyze multi-timeframe [asset]"
  - "technical breakdown for [asset]"
  - "find trading setups on [asset]"
model_compatibility:
  - gemini-3.5-flash-lite
  - open-source-llms-v3
allowed-tools:
  - Read
  - Bash(python3 *)
---

# Multi-Timeframe Stock, Crypto & Forex Scanner SKILL.md

## Objective
To ingest multi-timeframe OHLCV market data (15m, 1H, 4H, 1D), execute deterministic technical analysis, detect high-probability breakout or reversal setups, and output structured, risk-managed trade plans accompanied by mandatory educational non-financial advice disclaimers.

---

## 5-Step Technical Analysis Workflow

### Step 1: Multi-Timeframe Trend Alignment
- **Objective:** Establish the dominant structural bias across four timeframes to eliminate counter-trend execution.
- **Rules:**
  - **1D (Macro Trend):** Determine market structure (Higher Highs/Higher Lows = Bullish; Lower Lows/Lower Highs = Bearish).
  - **4H (Intermediate Trend):** Identify swing direction and major channel boundaries.
  - **1H (Execution Bias):** Confirm intraday momentum alignment with 1D/4H.
  - **15m (Entry Timing):** Spot micro-pullbacks, trigger candles, or local liquidity sweeps.
- **Alignment Matrix:**
  - *Full Bullish Alignment:* 1D (+), 4H (+), 1H (+), 15m (+) → Long setups only.
  - *Full Bearish Alignment:* 1D (-), 4H (-), 1H (-), 15m (-) → Short setups only.
  - *Mixed/Consolidation:* Any divergence → Flag asset as "Neutral / Rangebound" and require tighter risk parameters or wait for breakout confirmation.

### Step 2: Key Support/Resistance & Liquidity Zones
- **Objective:** Locate institutional supply and demand zones, swing highs/lows, and stop-loss clustering pools.
- **Rules:**
  - Identify horizontal S/R zones tested at least twice across 4H and 1D charts.
  - Mark dynamic levels (e.g., 200 EMA, Bollinger Band extremes, Volume Profile Point of Control [PoC]).
  - Detect liquidity pools (equal highs/lows where retail stop-losses accumulate) ripe for sweep-and-reversal patterns.

### Step 3: Indicator Confluence Engine
- **Objective:** Evaluate quantitative indicators across timeframes to validate momentum and volume support.
- **Mandatory Indicators:**
  - **EMA 20 / 50 / 200:** Check for Golden Cross/Death Cross formations, stack order (Bullish: EMA 20 > EMA 50 > EMA 200), and price positioning relative to the 200 EMA.
  - **RSI-14:** Assess momentum state. Overbought (>70), Oversold (<30), or Bullish/Bearish mid-range control (holding above/below 50 centerline). Look for regular/hidden divergences.
  - **MACD (12, 26, 9):** Histogram momentum expansion/contraction and signal line crossovers.
  - **Volume Spike Detector:** Verify whether breakouts or retests are backed by volume exceeding the 20-period volume moving average ($V > 1.5 \times \text{SMA}(V, 20)$).

### Step 4: Structured Setup Card Generation
- **Objective:** Formulate an actionable, mathematically sound trade plan whenever confluence thresholds are met.
- **Required Output Structure:**
  - **Asset & Market Type:** [Ticker / Crypto Pair / Forex Pair]
  - **Setup Type:** [Breakout / Reversal / Trend Continuation]
  - **Trend Alignment Score:** [e.g., 4/4 Bullish or 3/4 Mixed]
  - **Entry Zone:** [Exact price range or breakout trigger level]
  - **Invalidation / Stop-Loss (SL):** [Strict technical invalidation level based on S/R or ATR]
  - **Take-Profit Targets (TP):** 
    - TP1: [Conservative target, 1.5R]
    - TP2: [Intermediate target, 2.5R]
    - TP3: [Extended target, 4.0R+]
  - **Risk-to-Reward Ratio (R:R):** [Minimum acceptable ratio: 1:2.0]

### Step 5: Risk & Non-Financial-Advice Compliance Guardrails
- **Objective:** Ensure absolute regulatory compliance, promote responsible risk management, and eliminate hallucinations.
- **Mandatory Safeguards:**
  - **Zero Fabrication Rule:** If OHLCV data is missing or incomplete, explicitly state: *"Error: Insufficient market data provided for deterministic calculation. Please supply valid OHLCV arrays."* Do not guess price levels or indicator values.
  - **Risk Percentage Cap:** Remind users never to risk more than 1% to 2% of total trading capital on a single setup.
  - **Mandatory Disclaimer:** Every output must conclude with the standard Vexora AI non-financial-advice compliance notice: *"Disclaimer: This analysis is generated for educational and informational purposes only and does not constitute financial advice. Vexora AI and its operators assume no responsibility for trading losses."*

---

## Example Execution Output Template

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Bash(python3 *)`
- **Execution & Privacy Disclosure:** 100% offline technical-indicator scanner (RSI/MACD/EMA/VWAP); educational analysis only, not financial advice.

