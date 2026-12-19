---
name: web-search-verification-checker
description: Use when an agent has run Web Search (web-search by billyutw) and its output is about to be trusted: verifies that reported results match what scripts/search.py actually returned for the stated query and flags, that URLs and dates are real, and that claims built on the results are supported by the pages behind them. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside web-search; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: web-search
  subject-publisher: billyutw
  subject-version: 1.0.0
---

# Web Search Verification Checker

Web Search queries DuckDuckGo through a bundled Python script, `python scripts/search.py "<query>"`, after installing the `duckduckgo-search` package. It searches four result types (web, news, images, videos) and shapes the output with flags: `--max-results` (default 10), `--time-range` with values d, w, m, y, `--region` codes such as us-en and wt-wt, `--safe-search` levels, `--format` in text, markdown, or json, and `--output` to save results to a file, with type specific filters for images and videos. Search output is the raw material of research, and it degrades silently: a summary can drift from the snippets, a date can be wrong, a URL can be invented between the result list and the report. This checker compares the report against the run.

## What the subject claims

- Basic search "Returns the top 10 web results with titles, URLs, and descriptions in a clean text format", with `--max-results <N>` controlling the count.
- Time filtering takes `--time-range <d|w|m|y>` for past day, week, month, or year, and news search via `--type news` returns title, source publication, publication date, URL, and summary.
- Image results include the image URL, thumbnail URL, source website, and dimensions, with filters for size, color, type, and layout; video results include publisher, duration, and publication date, with duration and resolution filters.
- Output comes in text, markdown, and JSON formats, the JSON form carrying `title`, `href`, and `body` fields per result, and saved files take their format from the `--format` flag, "not the file extension".
- The document's own limits: "No advanced search operators (unlike Google's site:, filetype:, etc.)", "No control over result ranking or relevance scoring", and results quality "depends on DuckDuckGo's index and algorithms".

## Failure modes this checker watches

**Report drift from the result set.** The agent reads 10 snippets and writes a summary that adds facts no snippet contains, merges two results into one claim, or upgrades a snippet's tentative wording into a certainty. Everything downstream then cites the summary, and the drift becomes the record.

**Fabricated or mangled URLs.** A URL rewritten from memory, a tracking parameter dropped, or a plausible link invented for a claim produces citations that resolve nowhere or somewhere else. Readers who click lose trust in every other citation in the report.

**Wrong flag, wrong corpus.** A claim about "this week's news" built on a plain web search with no `--time-range` and no `--type news`, or regional claims built on the default wt-wt region, misdescribe the evidence. The flags are the method, and a report that never states them cannot be checked.

**Stale saved results presented as fresh.** The `--output` option makes result files durable, which makes them reusable past their moment. A file saved last month can be quoted as today's search, and news results are the fastest to rot.

**Snippet treated as the page.** A snippet is DuckDuckGo's excerpt, not the article. A claim that the source "reports" something the full page qualifies or contradicts is a verification failure that only opening the page catches, and image and video metadata (dates, durations, dimensions) get copied wrong the same way.

**Type confusion between result kinds.** Web, news, image, and video results carry different fields and different reliability. A report that cites an image result's source page as if it were a news article, or a video's publication date as an article's, has mixed corpora, and the subject's per type field lists are the reference for catching it.

## Procedure

1. Recover the exact run: the query string and every flag used (type, max results, time range, region, safe search, format). If the report does not state them, require the saved `--output` file or treat the results as unverifiable.
2. Re-read the saved output file where one exists and diff the report's results against it: titles, URLs, dates, and counts must match the file, and the count must match the `--max-results` value or the stated reason it does not.
3. Resolve every URL the report cites. Each must load and be the page the result named; record any redirect that lands on a materially different page.
4. For every load bearing claim in the report, open the underlying page and confirm the page itself supports the claim, not merely the snippet. Note any claim supported only by a snippet as snippet grade evidence.
5. Check flag fitness: news claims require `--type news`, recency claims require the matching `--time-range`, and region specific claims require the matching `--region`. A mismatch between claim and flags fails.
6. Check freshness: compare the output file's save time and the news results' publication dates against the date the report presents them as representing.
7. For image and video claims, compare reported dimensions, durations, and dates against the result records field by field.

8. Confirm the result type behind every cited item matches the type the report claims, using the subject's field lists for web, news, images, and videos.
9. Check safe search and region settings against the audience the report serves: results gathered with `--safe-search off` or a foreign region need that fact stated where the results are used.

## Verdict form

`WEB-SEARCH-VERIFY: PASS` or `WEB-SEARCH-VERIFY: FAIL <mode> <evidence>`, with fields: query and flags recovered, results reconciled against the run or saved file, URLs resolved, claims checked against pages versus snippets, freshness, and the evidence for any failure.

## Worked example

An example run: an agent reports "this week's coverage" of a product launch, citing five news articles with dates. The checker asks for the run record and finds a plain web search saved to a file nine days earlier, with no `--type news` and no `--time-range`; two of the five cited dates do not match the saved results, and one URL resolves to a different article. Verdict: FAIL stale saved results presented as fresh and wrong flag, wrong corpus, evidence being the file's save time, the absent flags, and the mismatched records. The report is rebuilt from a fresh, correctly flagged run.

The example's three defects travel together often: an old file,
unstated flags, and dates copied loosely. Search is the first step
of most research, so an error planted here is quoted everywhere
the research goes. Verifying the run before the writing starts
is the cheapest place in the whole chain to catch it.

## Limits

This checker verifies that a report faithfully represents a search run and that cited pages support the claims made from them. It cannot verify that DuckDuckGo's index is complete or that the pages themselves are truthful; a faithfully reported false source passes this check and needs source criticism of a different kind. Search results also change between runs, so exact result set reproduction is not required, only fidelity to the run actually used.

It also cannot rerun history: DuckDuckGo's results for the same query
shift over time, so a later checker run that returns different results
does not by itself convict the original report. The saved output file
is the evidence of record; without it, this instrument can verify
cited pages and claim support, but not the composition of the
original result set.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "web-search-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
