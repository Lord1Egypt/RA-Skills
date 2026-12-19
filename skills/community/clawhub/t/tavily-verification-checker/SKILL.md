---
name: tavily-verification-checker
description: Use when an agent has run Tavily AI Search (tavily by bert-builder) and its output is about to be trusted: verifies that the AI answer is grounded in the structured results returned, that the depth, topic, and domain filters used match the research claim, and that scores and raw content are reported honestly. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside tavily; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: tavily
  subject-publisher: bert-builder
  subject-version: 1.0.0
---

# Tavily AI Search Verification Checker

Tavily AI Search runs `scripts/tavily_search.py` against the Tavily API and returns an AI-generated answer alongside structured results, each with a title, URL, content snippet, and a relevance score from 0 to 1, with optional images and raw HTML content. It offers `basic` and `advanced` depth, `general` and `news` topics (news covering the last 7 days), and include and exclude domain filtering. The AI answer is the risky artifact: it reads as settled synthesis, so anything it asserts beyond its own result set travels far before anyone checks. This checker grounds the answer back in the results that produced it.

The rule is simple to state and strict to apply: no claim in the answer stands unless a returned result stands under it.

## What the subject claims

- Each structured result includes `title`, `url`, `content`, and a `score` described as "Relevance score (0-1)," plus `raw_content` when `--raw-content` is enabled.
- The AI answer is "a concise summary synthesized from search results."
- `basic` runs 1 to 2 seconds with good coverage; `advanced` runs 5 to 10 seconds with excellent coverage and suits research and complex topics.
- The `news` topic covers the "Last 7 days" from news sources, while `general` is all time and broad web.
- `--no-answer` skips the answer when only source URLs are wanted or credits are being conserved, and `--max-results` bounds the result count.
- The script depends on the `tavily-python` package and Python 3.6+, and its documented error for a missing key is "Error: Tavily API key required."

## Failure modes this checker watches

**Ungrounded answer.**
The AI answer states a fact, figure, or date that appears in none of the returned results. Synthesis smooths over the gap, and the reader receives a generated claim wearing the clothing of a searched one.

**Depth mismatch.**
A complex research question was run at `basic` depth, or a quick fact at `advanced` with the cost unremarked, and the report describes the coverage as comprehensive either way. The mode chosen quietly caps what the answer could have found.

**Filter leakage.**
Domains the user asked to exclude appear in the results, or an include list was claimed but never passed, so the source base is wider or narrower than the research design states.

**News window breach.**
Results presented as the last 7 days carry older dates because the topic was `general`, or a general answer is framed as current events. In fast-moving topics this turns history into news.

**Score flattening.**
Results with very different scores are cited as equals, or the top result by score contradicts the answer and is passed over without mention.

**Image evidence drift.**
With `--images` set, returned image URLs get presented as documentation of a place, product, or event when they are merely topically related search matches. A picture that illustrates a query is not a picture of the thing the query was about.

## Procedure

1. Recover the exact invocation: query, `--depth`, `--topic`, `--max-results`, domain filters, and whether `--images` or `--raw-content` were set.
2. Work from the `--json` output where available. List every result with its URL and score before reading the answer.
3. Take each factual claim in the AI answer and find the result whose `content` or `raw_content` supports it. Mark any claim with no supporting result.
4. Check the results against the filters: no excluded domain present, and, where an include list was set, no result outside it.
5. For news claims, verify result dates fall inside the 7 day window the subject defines for the `news` topic.
6. Compare the answer against the highest scoring result; if they conflict, the conflict must be surfaced, not smoothed.
7. Confirm the depth used matches the depth the report describes, and that credit-sensitive choices (`advanced`, large `--max-results`, raw content) were deliberate.
8. If images were returned and used, confirm each is captioned as a search match, not as verified documentation of the subject.
9. Refuse to pass an answer containing a factual claim that no returned result supports.

## Verdict form

`TAVILY-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: invocation as run, results listed with scores, answer claims checked, unsupported claims, filter and date checks.

## Worked example

An example run: an agent researches a policy change with `--topic news --depth advanced` and reports a new rule taking effect next month, citing the AI answer. The checker lists the returned results and finds the effective date in none of them; the closest result describes a proposal with no date, and one result is dated three weeks back despite the news topic. The verdict is FAIL ungrounded-answer, with the unsupported claim and the out-of-window result as evidence.

On a passing run, every sentence of the answer can be traced to a listed result, the dates sit inside the topic's window, and the depth used matches the depth the report describes.

## Limits

This checker grounds the answer in the run's own results; it does not independently establish whether those sources are true, only whether the answer faithfully represents them. It cannot recover a run whose JSON output was discarded. It also cannot judge whether Tavily's index missed an important source, only note the coverage the chosen depth and filters allowed.

It also cannot re-derive the relevance scores, which are the API's own judgment. The checker can insist that scores be reported accurately and weighed honestly; it cannot insist they were deserved.

Where the AI answer and the structured results disagree, trust the results and treat the answer as a draft. The answer is the one part of the output that was generated rather than retrieved.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "tavily-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
