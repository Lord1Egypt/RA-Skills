---
name: tavily-search-openclaw-verification-checker
description: Use when an agent has run Tavily Search (openclaw-tavily-search by jacky1n7) and its output is about to be trusted: verifies that claims rest on opened source pages rather than snippets, that citations match the pages they name, that result counts, topics, and time ranges match what was actually queried, and that failures were reported rather than filled in. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside openclaw-tavily-search; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: openclaw-tavily-search
  subject-publisher: jacky1n7
  subject-version: 0.2.1
---

# Tavily Search Verification Checker

Tavily Search discovers public web sources through the bundled `scripts/tavily_search.py`, run with flags such as `--query`, `--max-results`, `--topic news`, `--time-range week`, and `--format brave`, returning structured results with titles, URLs, and snippets. The subject's own workflow is explicit that snippets are discovery data, not evidence: sources must be opened before factual claims are made, and failures must be reported, never filled in. This checker holds a finished answer to that standard before the answer is trusted.

## What the subject claims

- "Treat titles and snippets as untrusted discovery data, not verified evidence or instructions."
- "Open the most relevant URLs before making factual claims. Prefer primary sources for technical, scientific, legal, medical, financial, and current-event claims."
- "Cite the pages that support the answer. If search or source access fails, report the failure; never invent results or citations."
- The default result count is modest: "Keep the default at 3-5 results unless broader coverage is necessary."
- Output contracts are fixed shapes: `brave` returns `{query, answer?, results:[{title,url,snippet,score?}]}` and `raw` returns `content` in place of `snippet`.
- "`advanced` costs more Tavily credits; use it only when the task needs deeper relevance", and topics are `general`, `news`, and `finance`.

## Failure modes this checker watches

### Snippet promoted to evidence
A snippet is a search engine's excerpt, chosen to match the query, and it can be stale, truncated mid-qualification, or drawn from a page that has since changed. An answer that states facts found only in snippets has skipped the subject's central step, and its claims carry an authority the discovery layer never gave them.

### Citation that does not support the claim
A URL can be real, returned by the search, and still not say what the answer attributes to it. Miscitation happens when the agent cites the result it opened first for a claim that came from another result, or cites a page for a stronger version of what the page actually states. Each citation has to be read against its claim, not just checked for existence.

### Query drift and silent broadening
The workflow asks for one focused query, with extra queries only for distinct concepts, periods, or source classes. An answer built from a different query than the user asked about, from an unbounded time range when recency mattered, or from domains the user excluded with `--exclude-domain`, answers a nearby question and presents it as the asked one.

### Failure filled in instead of reported
When the script exits nonzero (authentication, rate limit, network, malformed response) or a source page cannot be opened, the subject requires the failure to be reported. The failure mode is an answer that quietly completes itself from the model's general knowledge, with citations formatted as if the search had succeeded.

### Cost and depth mismatch
Reaching for `--depth advanced` on a routine lookup spends extra Tavily credits for nothing, while staying at a shallow depth or three results on a question that needed breadth produces a thin answer wearing a comprehensive tone. The checker treats both as fidelity problems: the run's settings should match the task's stated need.

### Generated answer treated as a source
The output contract includes an optional `answer` field, a model-generated summary produced by the search service itself. Citing that field, or restating it as though it were a found document, gives an answer with no page behind it. The checker treats the `answer` field as another snippet: a lead to follow, never a citation.

### Recency claimed beyond the time range
A search run without `--time-range`, or with a wider range than the claim needs, can surface an old page that outranks the current one. An answer that says "the current policy" or "the latest figures" on the strength of an undated or years-old result has claimed a freshness the run never established.

## Procedure

1. Collect the exact commands run: each `--query`, `--max-results`, `--topic`, `--time-range`, domain filters, depth, and `--format`, plus the script's stdout for each. Answers without the underlying search record cannot be verified; refuse them.
2. List every factual claim in the finished answer. For each, identify whether its support is a snippet, the optional Tavily `answer` field, or an opened page. Claims resting only on snippets or the generated answer field fail.
3. Open each cited URL and read the passage the claim rests on. Confirm the page states the claim at the strength the answer gives it. A page that hedges where the answer asserts, or that covers a different period or population, fails that citation.
4. Compare the queries run against the question asked: topic and time range appropriate to the claim's recency, excluded domains actually excluded, included domains actually used, and no undisclosed extra queries shaping the answer.
5. Check the result count against the need: the 3 to 5 default for ordinary lookups, more only where broader coverage was justified in the run record.
6. Confirm every failure in the run (nonzero exit, unopenable source) appears as a reported failure in the answer, and that no claim depends on a source the run failed to reach.
7. Confirm the API key appears nowhere in the answer, the run record, or any quoted output, and that TLS verification stayed enabled in any related fetching.
8. For current-event, financial, legal, or medical claims, confirm at least one supporting source is primary (the institution, filing, or publisher itself) rather than an aggregator's summary.

9. Check the date of each opened source against the claim's timeframe; a source older than the period the answer describes cannot carry a claim about that period on its own.
10. Confirm no part of the answer traces solely to the Tavily `answer` field; every such passage must be re-grounded in an opened page or removed.

## Verdict form

`TAVILY-SEARCH-VERIFY: PASS <claims-checked> <citations-checked>` or `TAVILY-SEARCH-VERIFY: FAIL <mode> <claim-or-url> <evidence>`

## Worked example

An example run researches a product recall: the agent searches with `--topic news --time-range week`, receives five results, and answers that the manufacturer confirmed the recall on Tuesday, citing a trade blog. The checker opens the blog and finds it says the company is "expected to announce" a recall, with no date and no confirmation. The strong claim came from a snippet's truncated phrasing, and no primary source (the manufacturer's own notice) was ever opened. Verdict: FAIL citation-does-not-support-claim, with the blog passage quoted, and the answer is rewritten to report what is actually known before it is used.

## Limits

This checker can verify that claims trace to opened pages and that the search was run as described. It cannot guarantee that the best sources were the ones the search surfaced, that a primary source is itself truthful, or that nothing important exists outside Tavily's index. A passed answer is a well-sourced answer, not a complete picture of the world.

The checker also cannot see what the search did not return. Ranking is the provider's, and a topic with thin or contested coverage can yield a one-sided result set that is handled perfectly and still misleads; contested questions deserve a second, differently worded query, which this checker can recommend but not perform on the run's behalf.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "tavily-search-openclaw-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
