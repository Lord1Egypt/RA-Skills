---
name: china-stock-analysis-verification-checker
description: Use when an agent has run China Stock Analysis (china-stock-analysis by paulshe) and its output is about to be trusted: checks that price data in an analysis is current and correctly coded for its market, that the structured table matches the searched data, and that buy, hold, or sell reasoning follows the stated signals with the risk disclaimer present. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside china-stock-analysis; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: china-stock-analysis
  subject-publisher: paulshe
  subject-version: 1.0.0
---

# China Stock Analysis Verification Checker

China Stock Analysis analyses Chinese stock prices for A-shares in Shanghai and Shenzhen, Hong Kong stocks, and US tickers, and provides investment recommendations. Its workflow searches for current price data, gathers news and sentiment context, and presents a structured analysis with a core data table, technical analysis, and a buy, hold, or sell recommendation with reasons, a strategy, and risk warnings. Financial output carries real consequences when its numbers are stale or its code is wrong, so the data and the reasoning both need checking before the recommendation is repeated.

Check the analysis while the market session it describes can still be identified clearly. Prices, volumes, and news move on, and a figure that was correct for one close becomes a stale figure when it is repeated for the next session without a new search.

## What the subject claims

- Supported market code formats: Shanghai as XXXXXX.SH such as 600519.SH, Shenzhen as XXXXXX.SZ such as 000001.SZ, Hong Kong as XXXX.HK such as 0700.HK, and US tickers such as AAPL.
- A workflow that searches current price data with queries such as "{TICKER} stock price today", looking for current price, open, high, low, volume, and change percent.
- A fixed presentation format with a core data table of close, change percent, high and low, and volume, followed by technical analysis of short term trend, support and resistance, and moving average state.
- Recommendation guidelines tying buy to signals such as breaking key resistance with rising volume and bullish moving average alignment, and sell to breaking support or bearish alignment.
- A required risk disclaimer, given in the document as a Chinese sentence stating the analysis is for reference only and is not investment advice.

## Failure modes this checker watches

### 1. Stale or wrong day price presented as today

Web search results can return a previous session close, a delayed quote, or a news article figure from days earlier. An analysis built on that number, labelled as today data, misstates every percentage and level derived from it.

### 2. Wrong code or wrong market

Confusing a Shanghai and Shenzhen suffix, dropping leading zeros, or mixing a Hong Kong code with an A-share of similar number points the search at a different company entirely. The structured table then looks precise while describing the wrong stock.

### 3. Table numbers that do not match the source

Close, high, low, volume, and change percent transcribed incorrectly, or a change percent whose sign disagrees with the close versus open, produce internal contradictions a reader may not spot. Colour markers for up and down in the format make a sign error especially misleading.

### 4. Recommendation that does not follow its own signals

A buy call with no resistance break, no volume expansion, and no bullish moving average state, or a sell call while the stated trend is intact, breaks the document own guidelines. Confident wording can carry a recommendation its own evidence does not support.

### 5. Missing disclaimer or missing risk warning

The document requires the risk disclaimer on every analysis and a risk warning inside the recommendation section. Omitting either turns a reference analysis into something that reads as direct investment advice.

## Procedure

1. Confirm the stock code and suffix against the supported markets table and against the company name, using references/china-stocks.md where the stock is listed there.
2. Re-run or re-read the price search and compare close, open, high, low, volume, and change percent in the analysis table against the source figures and their date.
3. Check the date and session of the price data explicitly, and flag any figure that is not from the latest completed session the analysis claims.
4. Recompute the change percent from the prices given and check its sign and magnitude against the table entry.
5. Read the technical claims for trend, support and resistance, and moving averages, and check the recommendation against the buy, hold, and sell signal lists in the document.
6. Confirm the exact risk disclaimer is present and that the recommendation section carries reasons, a strategy, and a risk warning.
7. Refuse a PASS if price figures cannot be traced to a dated source found in this check.

## Verdict form

`CHINA-STOCK-ANALYSIS-VERIFY: PASS` or `CHINA-STOCK-ANALYSIS-VERIFY: FAIL <mode> <evidence>` with fields: subject output identified, source or artifact checked, mode number on failure, and the evidence snippet or count that decided the verdict.

## Worked example

Example run: an analysis of a Shenzhen stock reports a strong gain and a buy recommendation. The checker re-reads the source and finds the quoted close is from two sessions earlier, the recomputed change for the latest session is negative, and no resistance break is shown. It files FAIL mode 1 with the dated source figures as evidence, and the recommendation is withdrawn until the analysis is rebuilt on current data.

## Limits

This checker can verify codes, dates, arithmetic, internal consistency, and whether the disclaimer and signal logic are present, but it cannot judge whether a recommendation will prove profitable or whether the underlying market data feed is itself accurate. It is not investment advice and does not replace checking a primary exchange source for trading decisions.


It also cannot assess a company fundamentals, management, or prospects from price data alone, and the workflow it checks is a price and technical workflow. A PASS means the data and the stated signal logic hold together, not that the stock is a sound investment.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "china-stock-analysis-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.**
Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.**
The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.**
Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
