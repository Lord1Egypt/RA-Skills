---
name: baidu-search-verification-checker
description: Use when an agent has run Baidu web search (baidu-search by ide-rea) and its output is about to be trusted: verifies that the results actually came from a search.py call with the claimed query, count, and freshness parameters, that returned results are real and on-topic rather than padded or paraphrased, and that dates and sources survive into any summary built on them. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside baidu-search; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: baidu-search
  subject-publisher: ide-rea
  subject-version: 1.1.4
---

# Baidu web search Verification Checker

Baidu web search runs web searches through the Baidu AI Search API by invoking `python3 skills/baidu-
search/scripts/search.py` with a JSON argument carrying a `query`, an optional `count` (range 1 to 50,
default 10), and an optional `freshness` window given either as a date range such as
"2025-09-01to2025-09-08" or as a relative code: `pd` for the past 24 hours, `pw` for 7 days, `pm` for 31
days, `py` for 365 days. It requires a `BAIDU_API_KEY` configured in OpenClaw. Search results are easy to
trust and hard to audit after the fact: a summary built on them inherits whatever the search actually
returned, and nobody can tell from the summary alone whether the query, the freshness window, or the result
set were what was claimed. This checker re-runs and compares before the results count.

## What the subject claims

- Invocation is `python3 skills/baidu-search/scripts/search.py '<JSON>'` with the parameters passed as one
  JSON object.
- `query` is required; `count` is optional with default 10 and "range 1-50".
- `freshness` accepts two formats: an explicit "YYYY-MM-DDtoYYYY-MM-DD" range, or the relative codes where
  "pd, pw, pm, and py" represent "the past 24 hours, past 7 days, past 31 days, and past 365 days
  respectively."
- The skill requires a `BAIDU_API_KEY`, obtained from the Baidu Qianfan console, and declares its current
  status as "Fully functional."

## Failure modes this checker watches

**Parameter drift.** The agent reports searching with a freshness window or a count of 50, but the actual
call used different parameters, or none. Research described as "past 24 hours" that really searched all time
produces confident, wrong conclusions about what is current.

**Result padding.** Fewer results came back than the summary implies, and the gap was filled with plausible
items from the model's own knowledge. The output reads like a result set but part of it was never returned
by any search.

**Stale-as-fresh.** Results outside the requested freshness window are presented as inside it, because the
API returned older high-ranking pages and nobody checked their dates. Recency claims are the main reason to
use the freshness parameter at all, so this failure defeats the point of the call.

**Snippet-to-fact inflation.** A result's snippet, which is a fragment chosen by the search engine, gets
restated in the summary as an established fact about the page or the world. The underlying page may qualify,
contradict, or never contain the claim.

**Query substitution.** The query actually sent differs from the query the user asked for, through
translation, simplification, or added terms, so the results answer a neighboring question. The summary then
answers that neighboring question while wearing the original question's clothes.

## Procedure

1. Recover the exact JSON argument the agent passed to `search.py`: the query string, the count, and the
freshness value. If no record of the call exists, the output is unverifiable and the verdict is FAIL on
parameter drift, evidence being the missing call record.
2. Re-run the identical call and compare the two result sets: titles, URLs, and ordering. Material
differences beyond normal index churn must be named, not averaged away.
3. Count the results actually returned and compare with the count the summary relies on. Fewer returned than
cited is a FAIL on result padding; identify which cited items appear in neither run.
4. For every result the summary leans on, check its date against the freshness window that was requested
(`pd`, `pw`, `pm`, `py`, or the explicit range). Any out-of-window result presented as in-window is a FAIL
on stale-as-fresh.
5. Open the top sources behind any factual claim in the summary and confirm the page contains what the
snippet suggested. A claim supported only by a snippet, contradicted by the page, is a FAIL on snippet-to-
fact inflation.
6. Compare the sent query with the user's requested question, including language. A materially different
query is a FAIL on query substitution, and the correct remedy is a fresh search, not a footnote.
7. Confirm the run used a configured `BAIDU_API_KEY` and returned live API output rather than a cached or
simulated result set; an error or empty response restated as results is a FAIL.

## Verdict form

`BAIDU-SEARCH-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: query as sent, count requested vs returned, freshness window requested, results re-verified (n), sources opened (n).

## Worked example

An example run: an agent reports "the latest news from the past 24 hours" with twelve items, citing a
freshness search. The checker recovers the call and finds no freshness parameter was sent at all, the re-run
returns nine results, and three of the twelve cited items appear in neither run while two others carry dates
from the previous month. Verdict: FAIL parameter drift and result padding, evidence being the recorded JSON
argument and the re-run result list.

## Limits

This checker can re-run a search and compare, but Baidu's index changes between calls, so small ordering and
membership differences are expected and are not failures by themselves. It cannot verify what a linked page
said at the moment the original search ran if the page has since changed, and it cannot judge whether
Baidu's ranking was the best available, only whether the output matches what the API returned for the stated
parameters.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "baidu-search-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
