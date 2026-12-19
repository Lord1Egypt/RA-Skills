---
name: tushare-finance-verification-checker
description: Use when an agent has run tushare-finance (tushare-finance by stanleychanh) and its output is about to be trusted: verifies that the returned DataFrame came from the right Tushare Pro interface with the right ts_code and date range, that units and periods are stated correctly, and that empty or partial results were not presented as complete data. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside tushare-finance; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: tushare-finance
  subject-publisher: stanleychanh
  subject-version: 2.1.0
---

# tushare-finance Verification Checker

tushare-finance fetches Chinese financial market data through the Tushare Pro API, across more than 220 interfaces organized by category: stock data, index data, funds, futures and options, macroeconomic series, Hong Kong and US stocks, and bonds. Its documented flow is to find the interface in `reference/README.md`, read that interface's parameter document, call it through `ts.pro_api()` with the token held in the `TUSHARE_TOKEN` environment variable, and return a pandas DataFrame, with dates in YYYYMMDD form and securities in ts_code form such as `000001.SZ` and `600000.SH`. Financial data fails in expensive ways: a wrong suffix, a shifted date range, or an empty frame read as "no activity" all produce clean-looking tables that support wrong trades and wrong analysis. This checker verifies the call and the frame against the request before the numbers are used.

## What the subject claims

- It supports "220+ 个 Tushare Pro 接口" spanning stock quotes, financial statements and macroeconomic indicators, with the reference index organizing them as 39 stock interfaces, 18 index, 11 fund, 16 futures and options, 10 macroeconomic, 23 Hong Kong and US, and 16 bond interfaces.
- Its quick table names the core calls: `pro.stock_basic()` for the stock list, `pro.daily()` for daily quotes, `pro.fina_indicator()` for financial indicators such as ROE, `pro.income()` for the income statement, `pro.index_daily()` for index quotes, `pro.fund_nav()` for fund net values, `pro.gdp()` and `pro.cpi()` for macro series.
- The data flow is: find the interface in the index, read its document under `reference/接口文档/`, write the call, and return results in DataFrame format, exemplified by `pro.daily(ts_code='000001.SZ', start_date='20241201', end_date='20241231')`.
- Parameter formats are fixed: dates as YYYYMMDD, stock codes as ts_code with exchange suffix, and the token configured by `export TUSHARE_TOKEN="your_token"` after registering at tushare.pro, with dependencies verified by `python -c "import tushare, pandas; print('OK')"`.

## Failure modes this checker watches

**Wrong code, real data.** A ts_code with the wrong exchange suffix, or a mistyped digit, usually still returns data, for a different company. The analysis then describes one firm with another firm's numbers, and because Chinese tickers are numeric and unfamiliar to many readers, the substitution survives review that would catch a wrong name in another market.

**Date range silently shifted or truncated.** Dates must be YYYYMMDD strings. A range written as `2024-12-01`, a start and end reversed, or a range the interface paginates and returns only partially, yields a frame covering the wrong period or a fraction of it. Returns, growth rates and comparisons computed from it are wrong with no error raised.

**Empty frame read as a finding.** An empty DataFrame can mean no trading, a suspended stock, a wrong code, an interface the account's points do not cover, or a token problem. Presented as "no data for this period" without distinguishing the cause, it turns an access or coding failure into a market claim.

**Interface mismatch.** Similar interfaces return different things: `pro.daily()` gives unadjusted daily bars, indicator and statement interfaces report on announcement or period dates that differ from trade dates, and index and stock calls take different code conventions. Using the convenient interface instead of the documented one produces numbers that are real and still not the quantity the user asked for.

**Units and period confusion in presentation.** Tushare statement fields carry their own units and reporting periods. A summary that mixes a quarterly figure with an annual one, or states a value in yuan that the interface returns in thousands or millions, misstates scale, the error least visible in a formatted table and most damaging in a valuation.

**Token exposure.** The token is configured through the environment, and code samples print their surroundings freely. A token pasted into a script, a notebook cell or a shared log is a credential leak attached to the user's paid data account.

## Procedure

1. Record the request of record: the quantity asked for, the security or series, and the period. Then record the actual call: interface name, ts_code, start and end dates, and any extra parameters, taken from the code that ran, not the summary of it.
2. Confirm the interface is the one the subject's own index and interface document prescribe for that quantity, and that its documented parameters match the call as made.
3. Validate the ts_code: correct digits, correct suffix for the exchange (.SZ, .SH, .HK as applicable), and resolve the code through `pro.stock_basic()` or the relevant basic interface to confirm it names the company the user asked about.
4. Validate the dates: both in YYYYMMDD form, start not after end, and the frame's actual first and last dates equal or sensibly bound the requested range, allowing for non-trading days at the edges only.
5. Count the rows and compare against expectation: trading days in range for daily data, reporting periods for statements. A short frame is investigated for pagination or permission limits before it is used, and an empty frame is never reported as a market finding until its cause is identified.
6. Spot-check values: recompute one derived figure the summary relies on (a period return, a growth rate, a ratio) directly from the frame, and confirm the units and period basis stated in the summary match the interface document.
7. Check the summary's language for period and adjustment basis: if it presents prices, confirm whether they are the raw daily bars the documented call returns, and refuse any claim the frame cannot support, such as intraday or real-time statements from daily data.
8. Search the code, output and logs for the `TUSHARE_TOKEN` value. It must appear nowhere; configuration by environment variable only.

## Verdict form

`TUSHARE-FINANCE-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: interface called, ts_code and resolved company name, requested date range, frame date range and row count, spot-check recomputed, units and period basis stated.

## Worked example

An example run: a user asks for December 2024 daily prices for Ping An Bank, and the agent returns a tidy frame and a computed monthly return. The checker resolves the ts_code used, `000001.SH`, through the basic interface and finds it names a different instrument than `000001.SZ`, the Shenzhen listing intended. The verdict is `FAIL wrong-code` with both codes and names as evidence: every price in the frame was genuine market data, for the wrong security, and the return figure built on it is withdrawn before it reaches the user's analysis.

## Limits

This checker verifies the call, the code, the range and the frame against the request and the subject's own interface documents. It cannot verify Tushare's upstream data against exchange records, detect a restatement issued after the fetch, or judge whether a financial conclusion drawn from correct data is sound. Point or permission limits on the user's Tushare account are visible only as the errors or short frames they cause.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "tushare-finance-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
