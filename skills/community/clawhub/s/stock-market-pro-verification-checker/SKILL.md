---
name: stock-market-pro-verification-checker
description: Use when an agent has run Stock Market Pro (stock-market-pro by kys42) and its output is about to be trusted: it verifies that quoted prices, fundamentals, and indicator values match a fresh yfinance read for the same ticker and range, and that any chart PNG and CHART_PATH actually correspond to the run that produced the summary. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside stock-market-pro; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: stock-market-pro
  subject-publisher: kys42
  subject-version: 1.2.12
---

# Stock Market Pro Verification Checker

Stock Market Pro is a local-first market research toolkit built on Yahoo Finance through yfinance. Its `scripts/yf.py` script, run with `uv run --script`, answers price and fundamentals queries, prints ASCII trend history, and generates high-resolution PNG charts with indicator panels such as RSI(14), MACD(12,26,9), Bollinger Bands(20,2), VWAP, and ATR(14). Its one-shot `report` subcommand prints a compact summary and emits a chart path. Numbers like these get quoted onward into decisions, so a wrong ticker, a stale quote, or a mismatched chart does real damage while looking perfectly formatted. This checker re-reads the market data independently before any of it counts.

This checker is an independent read, not a rerun of the work for its own sake.
It takes the subject's reported output as a claim, gathers the strongest
evidence the subject's own artifacts can offer, and compares the two.
Where they agree, the output can be trusted and quoted onward.
Where they disagree, the disagreement is named with its evidence, and the
output goes back for correction before it reaches anyone who would act on it.

## What the subject claims

- Real-time quotes: the `price` subcommand (or the bare ticker shorthand) returns price plus change for tickers such as `AAPL`, `NVDA`, `005930.KS`, `BTC-USD`, and `USDKRW=X`.
- Fundamentals: the `fundamentals` subcommand summarizes Market Cap, Forward PE, EPS, and ROE.
- Indicator definitions are fixed: `--rsi` is RSI(14), `--macd` is MACD(12,26,9), `--bb` is Bollinger Bands(20,2), `--vwap` is cumulative VWAP over the selected range, and `--atr` is ATR(14).
- The `report` subcommand prints a compact text summary and generates a chart PNG, with the output including a `CHART_PATH:/tmp/<...>.png` line.
- The `history` subcommand prints an ASCII trend for a named range such as `6mo`.
- News add-ons run through the vendored `scripts/ddg_search.py` and `scripts/news.py`, and options and flow work is browser-first against Unusual Whales pages because that site frequently blocks scraping.

## Failure modes this checker watches

**Stale quote presented as real time.** Yahoo Finance data can be delayed, cached, or fetched after the market moved, yet the summary still reads as a live price. A decision made on a price that was true an hour ago is a decision made on a number nobody checked.

**Ticker or exchange mix-up.** Suffixes carry the listing: `000660.KS` is not a US ticker, and `BTC-USD` is not `ETH-KRW`. A dropped or added suffix silently prices a different instrument, and the output format gives no warning that the substitution happened.

**Indicator parameter drift.** If a chart was generated with different periods than RSI(14) or Bollinger Bands(20,2), the panels look identical in style while saying something different. A reader comparing two charts built with different parameters is comparing two different claims.

**Chart and summary from different runs.** The `report` flow emits a `CHART_PATH` under `/tmp`, where older PNGs from earlier tickers and ranges also live. Attaching a chart from a previous run to a fresh summary pairs a true text with a false picture, and the pair is more convincing than either alone.

**Fundamentals quoted past their period.** Market Cap, Forward PE, EPS, and ROE change with filings and price. A fundamentals block copied from an earlier session can be quoted as current long after the underlying figures moved.

**Browser options summary treated as data.** The options and flow add-on is explicitly a browser-first summary of what could be seen on Unusual Whales pages. Presenting that summary with the same confidence as the yfinance numbers upgrades an impression into a measurement.

**Range and interval silently defaulted.** A `history` or `pro` call for `6mo` that actually ran a default range produces a chart and trend for the wrong window. Because the output never restates the range it used, the reader compares a one-month move against a six-month claim and neither side looks wrong on its own.

## Procedure

1. Record the exact command the subject ran: subcommand (`price`, `fundamentals`, `history`, `pro`, `report`), ticker string character for character, range such as `6mo`, and every indicator flag.
2. Re-run the same query independently with `uv run --script scripts/yf.py` and compare price and change to the subject's output. Note the time of both reads; a difference explained by elapsed market time is recorded, not waved away.
3. Check the ticker suffix against the intended market: `.KS` for Korean listings, `-USD` or `-KRW` for crypto pairs, `=X` for FX. Refuse the output if the instrument verified is not the instrument asked about.
4. For fundamentals, re-read Market Cap, Forward PE, EPS, and ROE in the same pass and compare field by field. Any field that differs is named in the verdict with both values.
5. For charts, confirm the indicator flags on the generating command match the claimed definitions: RSI(14), MACD(12,26,9), Bollinger Bands(20,2), cumulative VWAP, ATR(14). A chart whose flags cannot be recovered is unverified, not assumed standard.
6. Open the file at the reported `CHART_PATH` and confirm it exists, was written during this run, and shows the same ticker and range as the summary. A path pointing at an older file fails the check.
7. For `history` output, spot-check the first and last ASCII trend points against a fresh history read for the same range.
8. For news results from `scripts/news.py` or `scripts/ddg_search.py`, open at least one returned link and confirm it resolves to the story the summary describes.
9. For options or flow claims, require the summary to be labeled as a browser read of Unusual Whales pages. If it is stated as structured data, fail it as overclaimed.
10. Check that the range and interval on the actual command match the range named in the summary and chart title; a defaulted range fails even when every price is accurate.
11. Refuse to pass any figure whose ticker, range, or read time cannot be established from the run itself.

## Verdict form

`STOCK-MARKET-PRO-VERIFY: PASS` or `STOCK-MARKET-PRO-VERIFY: FAIL <mode> <evidence>` with fields: ticker checked, subcommand, range, price compared (subject value vs fresh value), fundamentals fields compared, chart path and its run time, and the time of the verifying read.

## Worked example

An agent runs `uv run --script scripts/yf.py report 000660.KS 6mo` and reports a summary plus a chart path at `/tmp/chart.png`. The checker re-runs the price query and matches the summary, but the file at the chart path was written forty minutes earlier during a TSLA run, and its title block shows a different ticker. The verdict is `STOCK-MARKET-PRO-VERIFY: FAIL chart-summary-mismatch CHART_PATH file mtime precedes this run and chart title shows TSLA, not 000660.KS`. The summary numbers pass on their own; the pair does not, and the chart is regenerated before anything is quoted.


The agent regenerates the report, the new chart path is confirmed against the fresh run's timestamp and title block, and only then does the summary go out, with the verifying read time stated beside the price.

## Limits

This checker cannot make Yahoo Finance data itself authoritative; it verifies agreement between two reads of the same source, not the exchange tape. It cannot judge whether a trade or recommendation built on verified numbers is wise. Intraday prices can move between the subject's read and the checker's read, so small differences are evidence about timing, not proof of error. Options and flow content seen through a browser can only be checked for honest labeling, not for completeness.


It also cannot verify the optional Unusual Whales browser pages beyond what was visible in the session, since that service restricts automated access by design.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "stock-market-pro-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
