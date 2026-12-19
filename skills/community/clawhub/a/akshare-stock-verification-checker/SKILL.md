---
name: akshare-stock-verification-checker
description: Use when an agent has run A股量化 AkShare (akshare-stock by mbpz) and its output is about to be trusted: it verifies that A-share quotes, K-line data, and financial figures came from the named AkShare functions with the stated symbol, period, dates, and adjustment, and that fund flow, margin, and board data match the market and date claimed. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside akshare-stock; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: akshare-stock
  subject-publisher: mbpz
  subject-version: 1.0.1
---

# A股量化 AkShare Verification Checker

The akshare-stock skill answers A-share questions through the AkShare Python library. It pulls real-time quotes with `stock_zh_a_spot_em`, historical K-lines with `stock_zh_a_hist` across daily, weekly, and monthly periods with adjustments such as `qfq`, financial abstracts and indicators with `stock_financial_abstract_ths` and `stock_financial_analysis_indicator`, plus board, fund flow, dragon-tiger list, IPO, and margin data. Its own document warns that interfaces can break when target sites change and that the data is for research, not investment advice. Figures from these calls get quoted as market fact, so this checker confirms the function, the symbol, the parameters, and the values before they count.

This checker is an independent read, not a rerun of the work for its own sake.
It takes the subject's reported output as a claim, gathers the strongest
evidence the subject's own artifacts can offer, and compares the two.
Where they agree, the output can be trusted and quoted onward.
Where they disagree, the disagreement is named with its evidence, and the
output goes back for correction before it reaches anyone who would act on it.

## What the subject claims

- Real-time quotes come from `stock_zh_a_spot_em()`, optionally filtered by market segment such as the Beijing exchange argument.
- Historical K-lines come from `stock_zh_a_hist(symbol="000001", period="daily", start_date="20240101", end_date="20241231", adjust="qfq")`, with `weekly` and `monthly` periods supported.
- Financial data comes from `stock_financial_abstract_ths(symbol="000001", indicator="按报告期")` and `stock_financial_analysis_indicator(symbol="000001")`.
- Board data comes from `stock_board_industry_name_em()`, `stock_board_concept_name_em()`, and `stock_board_industry_cons_em(symbol="半导体")` for constituents.
- Fund flow uses `stock_individual_fund_flow(stock="000001", market="sh")`; margin data uses `stock_margin_sse(symbol="600000")` and `stock_rzrq_detail_em(symbol="600000", date="20240930")`; the dragon-tiger list uses `stock_lhb_detail_em(date="20240930")`.
- Named code references are given: 000001 is Ping An Bank, 600519 is Kweichow Moutai, 300750 is CATL, 002594 is BYD, and 600036 is China Merchants Bank.
- A Baostock fallback (`bs.query_history_k_data_plus`) is offered when AkShare installation fails, and the document states the data is for academic research and is not investment advice.

## Failure modes this checker watches

**Adjustment mismatch in K-lines.** `stock_zh_a_hist` with `adjust="qfq"` (forward adjusted) and unadjusted prices tell different stories across splits and dividends. A series quoted without its adjustment parameter, or compared against a series pulled with a different one, manufactures gains and losses that never happened.

**Symbol and market confusion.** A-share codes repeat across exchanges, and helper functions take the market separately, as in `stock_individual_fund_flow(stock="000001", market="sh")` even though 000001 is a Shenzhen listing. A wrong market argument or a code matched to the wrong company name prices a different stock under a familiar label.

**Stale or partial spot data presented as real time.** `stock_zh_a_spot_em` returns a full-market snapshot that can be cached, truncated, or pulled outside trading hours. Quoting its figures as live prices during a closed or halted session gives old numbers a live costume.

**Financial period slippage.** `stock_financial_abstract_ths` can be read by report period or other indicator bases. Mixing periods, or quoting an indicator without its reporting date, makes quarters look like years and turns a dated filing figure into a timeless fact.

**Silent interface breakage.** The subject itself warns the interfaces may fail when target websites change. A function that returns an empty frame, an old cached frame, or columns in a new order can flow into an answer as if it were fresh data, with no error raised anywhere.

**Baostock fallback passed off as AkShare.** The fallback is a different source with different fields and conventions. Presenting Baostock output under AkShare function names breaks reproducibility, because nobody can rerun the claimed call and get the claimed data.

**Board membership read as endorsement or ranking.** `stock_board_industry_cons_em` returns the constituents of a board such as semiconductors. Presenting that list as a ranking, a recommendation set, or a quality ordering adds a claim the function never made, and readers downstream treat membership as merit.

## Procedure

1. Record the exact function, symbol, and every parameter behind each figure: period, start and end dates, `adjust` value, market argument, and indicator basis.
2. Verify the symbol against the company name using the document's own reference codes where covered (000001, 600519, 300750, 002594, 600036), and confirm the market argument matches the exchange that lists the code.
3. Re-run the same AkShare call in the same pass and compare the returned values field by field. Differences are recorded with both values and the time of each pull.
4. For K-line claims, confirm the `adjust` parameter on the actual call and refuse any comparison between series pulled with different adjustments.
5. For spot quotes, check the pull time against A-share trading hours and note explicitly when the figure is a closing or pre-open snapshot rather than a live trade.
6. For financial figures, name the reporting period from the returned frame itself and require it to travel with the number wherever the number is quoted.
7. Inspect the returned frame for emptiness, missing expected columns, or a row count that cannot cover the claimed date range. An empty or reshaped frame fails the check rather than passing as zero activity.
8. If the Baostock fallback produced the data, require the output to say so, with the `bs.query_history_k_data_plus` call named. Data labeled AkShare that came from Baostock fails.
9. Confirm any research-use framing is preserved: figures presented as investment advice rather than research data fail the presentation check the subject's own notice sets.
10. For board constituent lists, confirm the output presents membership only, with no ranking, ordering claim, or recommendation language added.
11. Refuse to pass figures whose function, symbol, or parameters cannot be recovered from the run.

## Verdict form

`AKSHARE-STOCK-VERIFY: PASS` or `AKSHARE-STOCK-VERIFY: FAIL <mode> <evidence>` with fields: function called, symbol and company confirmed, parameters (period, dates, adjust, market), values compared (subject vs re-run), pull time and session status, and data source (AkShare or Baostock) as labeled.

## Worked example

An agent answers a question about Ping An Bank's 2024 performance with daily K-line figures from `stock_zh_a_hist` and a strong yearly gain. The checker recovers the call and finds `adjust` was left at its default in the agent's run while the comparison benchmark in the same answer used `qfq` adjusted data, so the gain is partly an artifact of mixing series. The verdict is `AKSHARE-STOCK-VERIFY: FAIL adjustment-mismatch subject series unadjusted, benchmark series qfq, gain not comparable`. Both series are re-pulled with `adjust="qfq"` before the answer is allowed to stand.


The corrected answer carries its parameters with it, so any reader can rerun the identical call and land on the identical series, which is what makes the figure a research input instead of a rumor with a ticker attached.

## Limits

This checker verifies agreement between the reported output and a fresh call to the same AkShare functions; it cannot certify the upstream websites AkShare scrapes. Data pulled at different times can differ legitimately around corporate actions and revisions. It cannot judge a stock selection or research conclusion, only whether the numbers under it are the numbers the named functions return for the named parameters.


It also cannot reconcile figures across data vendors; AkShare, Baostock, and commercial terminals can legitimately differ, and agreement within one source is the strongest claim this checker makes.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "akshare-stock-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
