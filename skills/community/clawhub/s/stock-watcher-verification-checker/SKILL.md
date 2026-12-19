---
name: stock-watcher-verification-checker
description: Use when an agent has run Stock Watcher (stock-watcher by robin797860) and its output is about to be trusted: verifies watchlist file changes in ~/.clawdbot/stock_watcher/watchlist.txt, 6-digit code handling, and performance summaries against the 10jqka.com.cn stock pages they claim to come from. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside stock-watcher; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: stock-watcher
  subject-publisher: robin797860
  subject-version: 1.0.0
---

# Stock Watcher Verification Checker

Stock Watcher manages a personal A-share watchlist stored in `~/.clawdbot/stock_watcher/watchlist.txt` and
summarizes recent performance using data from 10jqka.com.cn, the Tonghuashun site. It adds and removes
stocks by 6-digit code through scripts such as `add_stock.py`, `remove_stock.py`, `list_stocks.py`,
`clear_watchlist.py`, and `summarize_performance.py`, all sharing `config.py` for the storage path. A
summary can look tidy while naming the wrong stock, carrying a stale price, or reflecting a watchlist edit
that never landed, so the file and the quoted figures need independent checking before anyone acts on them.

## What the subject claims

- Watchlist entries are stored as `code|name` lines in `~/.clawdbot/stock_watcher/watchlist.txt`, for
  example `600053` for Jiuding Investment.
- Stock codes are 6-digit numbers, validated on add, and removal matches by code exactly.
- Performance data comes from the stock page at `https://stockpage.10jqka.com.cn/{stock_code}/`, covering
  Shanghai, Shenzhen, and STAR Market shares.
- Requests are rate controlled at about one per second, network errors and data anomalies are handled, and
  quoted data may lag by 1 to 3 minutes.
- Clearing the list empties it completely, and install and uninstall run through `scripts/install.sh` and
  `scripts/uninstall.sh`.

## Failure modes this checker watches

### Wrong stock behind a correct looking code
A 6-digit code can be valid in form and still point to a different company than the user named, especially
when a name was supplied in Chinese and matched loosely. The summary then reports real data for the wrong
holding, and the error is invisible because every number is internally consistent.

### Watchlist edit that never persisted
An add, remove, or clear reported as done may not match the lines actually in watchlist.txt, because of a
path drift away from the shared `config.py` location or a failed write. The next summary silently includes a
removed stock or omits an added one.

### Stale or misattributed performance figures
The subject notes a 1 to 3 minute delay, but a cached page, a failed fetch handled too quietly, or a row
shifted between stocks can present old or borrowed change percentages as current. Acting on a percentage
attached to the wrong code or the wrong session is a financial error, not a formatting one.

### Market scope overreach
The subject supports A-shares on the Shanghai, Shenzhen, and STAR markets. A code from another market, or a
mistyped code that resolves to a different board, can produce a plausible summary for something the tool was
never meant to track.

### Clear operation leaving residue
A clear that leaves duplicate lines, a partial file, or a backup copy read as the live list makes later
lists and summaries disagree with what the user believes they hold. Duplicate entries also double count a
holding in a summary.

### Summary built from a partial fetch
If one stock page fails to load and the summary quietly presents the remaining stocks as the whole
watchlist, the user sees a complete looking overview with a holding missing. The subject claims network
errors are handled, so a summary that hides a failed fetch instead of naming it fails that claim.

## Procedure

1. Read `~/.clawdbot/stock_watcher/watchlist.txt` directly and parse each line as `code|name`. Count lines,
   flag duplicates, malformed codes, and any code that is not exactly 6 digits.
2. Compare that file, line by line, with the add, remove, list, or clear result the subject reported.
   Refuse a reported edit that the file does not show, and refuse a clear if any entry remains.
3. For each summarized stock, check that the code and the company name on the same watchlist line match
   each other and match the name shown on its 10jqka stock page.
4. Re-read the stock page at `https://stockpage.10jqka.com.cn/{stock_code}/` for a sample of at least two
   codes, or all codes if there are five or fewer, and compare the quoted change percentage and price
   figures against the page values, allowing only the stated 1 to 3 minute delay.
5. Check the timestamp or session behind each figure. A figure from a prior trading session presented as
   current fails, even if the number itself was once accurate.
6. Confirm every code belongs to the Shanghai, Shenzhen, or STAR scope the subject claims. Flag any code
   outside that scope rather than summarizing it as if covered.
7. Confirm no secret, account data, or unrelated holding appears in the output, and that detail links point
   to the matching code's 10jqka page, not a neighbouring code.

8. Compare the number of stocks in the summary with the number of lines in watchlist.txt. Any shortfall
   must be explained by a named fetch failure for a specific code, not passed over in silence.
9. Note the time the summary was produced beside the figures checked, so a later reader can tell which
   trading session the verified figures belonged to.

## Verdict form

`STOCK-WATCHER-VERIFY: PASS` or `STOCK-WATCHER-VERIFY: FAIL <mode> <evidence>` with fields: watchlist_path, lines_checked, codes_sampled, figures_matched, file_vs_report.

## Worked example

An example run: the user asks to remove 600053 and summarize the rest. The subject reports the removal done
and gives a summary still showing three stocks with change percentages. This checker reads watchlist.txt and
finds the `600053` line still present, and the summary count matches the old file, not the reported edit.
Verdict: FAIL watchlist edit that never persisted, evidence being the surviving line and the count mismatch.
The summary is not trusted until the file and the report agree.

## Limits

This checker cannot verify that 10jqka itself is accurate, only that the subject quoted it faithfully. It
cannot judge whether a stock belongs in a portfolio, give investment advice, or detect a delay inside the
stated window without a second live source. Intraday figures move, so a pass is a statement about the moment
checked.

The checker keeps the watchlist file excerpt, the sampled codes, and the page values it compared, so the
verdict can be rechecked later.
A pass without that evidence trail is treated as an unchecked pass and should be rerun.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "stock-watcher-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's
agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's
permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing;
standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where
the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent
Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog:
https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at
https://arcopengovernance.org/desk.
