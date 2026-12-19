---
name: stock-analysis-verification-checker
description: Use when an agent has run Stock Analysis (stock-analysis by udiedrichsen) and its output is about to be trusted: verifies that quoted prices and scores trace to the Yahoo Finance data the scripts fetched, that the 8-dimension weights are applied as documented, that portfolio and watchlist state in the JSON files matches what was reported, and that rumor and hot scanner items are labeled as unverified signals rather than facts. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside stock-analysis; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: stock-analysis
  subject-publisher: udiedrichsen
  subject-version: 6.2.0
---

# Stock Analysis Verification Checker

Stock Analysis analyzes US stocks and crypto from Yahoo Finance data through scripts such as `analyze_stock.py`, `dividends.py`, `watchlist.py`, `portfolio.py`, `hot_scanner.py`, and `rumor_scanner.py`. It produces 8-dimension scores, dividend safety ratings, portfolio summaries, and trend and rumor lists. Those numbers look precise and are easy to act on, which is exactly why each figure needs to be traced back to the fetched data and the stored state files before it counts. Money decisions made on a misread score or a stale price are hard to undo.

## What the subject claims

- Stocks are scored on 8 dimensions with stated weights, including "Earnings Surprise 30%" and "Fundamentals 20%", while crypto uses 3 dimensions.
- `analyze_stock.py AAPL --fast` runs a fast mode that "skips insider trading & breaking news", and `--no-insider` skips SEC EDGAR.
- Dividend analysis reports a "Safety Score (0-100)" and an income rating of excellent, good, moderate, or poor.
- The Rumor Scanner scores each rumor's potential market impact from 1 to 10, with "M&A/Takeover: +5 points" and "Insider buying: +4 points".
- Portfolios live in `~/.clawdbot/skills/stock-analysis/portfolios.json` and the watchlist in `~/.clawdbot/skills/stock-analysis/watchlist.json`.
- The document itself warns that "Yahoo Finance may lag 15-20 minutes" and short interest lags about 2 weeks.

## Failure modes this checker watches

### Stale price presented as live
Yahoo data can lag 15 to 20 minutes by the subject's own account, and cached news lasts an hour. A report that quotes a price or a triggered alert without its as-of time can move a decision on data the market has already left behind.

### Score arithmetic drift
The documented stock weights (30, 20, 20, 10, 10, 15, 15, 10) sum to more than 100, so any composite score depends on how the script normalizes them. A reported composite that nobody recomputed may not follow from the dimension scores shown beside it.

### Fast mode read as full analysis
A `--fast` or `--no-insider` run skips insider and news inputs, yet its output can be quoted as if all 8 dimensions were measured. Missing dimensions silently become neutral or absent evidence.

### Rumor reported as news
The Rumor Scanner deliberately collects "hearing that..." and "sources say..." items. If a report drops the rumor label, an unverified whisper becomes a stated fact about an M&A bid or insider trade, the most consequential error this subject can produce.

### State file mismatch
Portfolio quantities, cost bases, watchlist targets, and stop levels live in two JSON files. A summary that disagrees with `portfolios.json` or `watchlist.json` (wrong quantity, a removed ticker still shown, an alert threshold misstated) misstates what the user actually holds and what will trigger.

### Wrong ticker or asset class
A ticker resolved to the wrong listing, or a crypto symbol scored with the stock 8-dimension table instead of the 3-dimension crypto set, produces a confident analysis of the wrong asset.

## Procedure

1. Record the exact command per figure reported: script, tickers, and flags (`--fast`, `--no-insider`, `--output json`, `--period`). Refuse to verify figures whose commands are unknown.
2. Re-read `portfolios.json` and `watchlist.json` and compare every reported quantity, cost, target, and stop against the files, entry by entry.
3. Re-run `analyze_stock.py <ticker> --output json` where available and compare price, dimension scores, and signal against the reported values; note the data timestamp and the documented 15 to 20 minute lag.
4. Recompute the composite from the reported dimension scores using the documented weights and the script's normalization; flag any composite that does not follow.
5. Check the run's flags: if `--fast` or `--no-insider` was used, confirm the report names the skipped dimensions instead of presenting a full 8-dimension result.
6. For every Hot Scanner or Rumor Scanner item in the report, confirm the rumor or trend label survived, the impact score matches the documented point rules, and no item is stated as confirmed news.
7. For dividend claims, re-run `dividends.py <ticker>` and compare yield, payout ratio band, and safety score against the report.
8. For alert claims, run `watchlist.py check` and confirm each reported trigger (target hit, stop hit, signal change) appears there with the same threshold.
9. Confirm crypto tickers use the `-USD` form and the 3-dimension crypto treatment, not the stock table.

10. Confirm the report carries the subject's own caveats where they apply: the Yahoo lag, the short interest lag of about 2 weeks, and the insider filing lag of 2 to 3 days.
11. Keep the raw script output beside the report, so any figure can be traced to the run that produced it without re-deriving it from memory.

## Verdict form

`STOCK-ANALYSIS-VERIFY: PASS` or `STOCK-ANALYSIS-VERIFY: FAIL <mode> <evidence>`, with fields: tickers, commands and flags, figures rechecked, state files compared, data as-of time.

## Worked example

An example run: an agent reports a portfolio summary valuing 100 shares of a stock bought at 150, plus a rumor item stated as "a takeover bid is underway" with impact 9. The checker opens `portfolios.json` and finds 50 shares at cost 150, and re-reads the rumor scanner output, which labels the item a Twitter whisper scored 7 (hearing-that +2, high engagement +2, no M&A points). Verdict: FAIL state-file-mismatch and rumor-reported-as-news, evidence naming the JSON entry and the scanner line.

## Limits

This checker verifies internal consistency and traceability to the fetched data; it cannot verify that Yahoo Finance, CoinGecko, or any upstream source is itself correct, and it offers no view on whether a trade is wise. The subject's own disclaimer stands: this is not financial advice. Intraday prices move between the original run and the check, so small price differences within the documented lag are noted, not failed.

A note on evidence: a pass from this checker means the output was
reconciled against the sources and artifacts named in the procedure
at the time of the check. It does not certify the subject skill in
general, and it does not transfer to later runs of the same skill,
whose outputs must be checked on their own evidence. Where any step
above could not be carried out, the verdict records that step as
unverified rather than passing it by default, and the filing names
what would be needed to complete it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "stock-analysis-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
