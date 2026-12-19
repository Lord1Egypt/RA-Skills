---
name: admapix-verification-checker
description: Use when an agent has run AdMapix (admapix by fly0pants) and its output is about to be trusted: verifies that the returned JSON is the raw API response with field names intact, that filter codes came from the documented mappings or filter-options, that page_size was clamped to 10 on creative search, and that download and revenue figures are carried as third-party estimates. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside admapix; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: admapix
  subject-publisher: fly0pants
  subject-version: 1.0.30
---

# AdMapix Verification Checker

AdMapix is a thin client over the AdMapix read API at `https://api.admapix.com/api/data/{endpoint}`, authenticated with the `ADMAPIX_API_KEY` sent as the `X-API-Key` header. It returns raw structured JSON for ad creatives, app rankings, and download and revenue data, and it deliberately does not analyze or summarize; the calling agent composes multi-call workflows and does any analysis itself. That division only holds if the JSON really is raw and the parameters really were the ones intended. This checker verifies both before the data feeds a decision.

## What the subject claims

- "Return the API response as raw structured JSON, keep the API field names; do not rename, drop, summarize, rank, or editorialize."
- For the creative `search` endpoint, "`page_size` is capped at 10 (clamp any larger request down to 10; use `page` for more)."
- "`totalSize` may be `null` on filtered queries, use the length of `list`", and "An empty `list` is a valid result (no matches), not an error."
- Download and revenue figures are third-party estimates: "Return the raw numbers as-is; the calling agent must note they are estimates when presenting."
- Codes come from `references/param-mappings.md` (creative type `010` for video, industry `602` for Game, `607` for Finance) or from `GET /api/data/filter-options` for codes the mappings do not carry.
- Extra fields such as `gptCorrect` spelling suggestions pass through unchanged: "do not silently swap a keyword."

## Failure modes this checker watches

### Raw JSON quietly edited
The whole value of the layer is that nothing was renamed, dropped, or summarized on the way through. A calling agent that tidies field names, drops nulls, or pre-sorts a ranking before presenting it has inserted an unrecorded transformation, and every later reader treats the result as the API's own words when it is not.

### Estimates presented as official figures
Downloads and revenue come from `/api/data/download-date`, `revenue-detail`, and their siblings, and the subject states plainly that these are third-party estimates, not official data. A report that carries the numbers without the estimate label overstates their authority, and app decisions or valuations built on them inherit the overstatement.

### Wrong filter code, plausible results
A guessed industry, country, or media channel code rarely errors; it returns data for the wrong slice. Asking for Finance (`607`) and querying Games (`602`) still returns a full, well-formed list, so the error is invisible unless the request parameters are checked against `param-mappings.md` or `filter-options`.

### Pagination and totals misread
Creative search clamps `page_size` to 10, so a request for 50 returns 10 and a total that must be walked with `page`. An agent that reports the first page as the full result set, or that treats a null `totalSize` as zero instead of counting `list`, understates the market it claims to describe. The reverse error also occurs: an empty `list` reported as an API failure rather than a true no-match result.

### Keyword silently corrected
The API may return a `gptCorrect` spelling suggestion alongside results for the keyword actually sent. If the agent swaps in the suggested keyword without saying so, the results describe a different product or brand than the one asked about, and the substitution never appears in the record.

### Key exposure in the evidence trail
The subject requires the key to stay out of responses, logs, and links. A transcript, error dump, or shared curl command that includes the `X-API-Key` header value leaks the credential, and a 401 surfaced with the key attached compounds the leak. Error shapes matter too: a missing key should surface as `missing_api_key` with `retry: false`, not as a fabricated empty result.

### Wrong endpoint for the question
The catalog separates questions that sound alike: `store-rank` for chart positions, `generic-rank` for other lists, `download-date` for estimates over time, `app-distribution` for channel spread. Calling a neighbouring endpoint returns well-formed JSON that answers a different question, and a report can quote a generic list as if it were the store chart without anything looking amiss.

### Stale code tables
Industry, country, and channel codes come from `param-mappings.md` and `filter-options`, and taxonomies change. A code remembered from an earlier run may have been retired or reassigned, so the checker treats codes sourced from memory rather than from a mapping read in this run as unverified, however familiar they look.

## Procedure

1. Obtain the exact request (endpoint, method, parameters) and the exact response body for each call the conclusion rests on. If either cannot be produced, the data is unverifiable; refuse it.
2. Diff the presented output against the raw response: field names unchanged, no fields dropped, no records reordered or summarized inside the data layer. Any transformation must be labeled as the calling agent's analysis, outside the JSON.
3. Check each filter code in the request against `references/param-mappings.md`, or against a `GET /api/data/filter-options` response captured in the same run. A code with no documented source fails the run.
4. For creative search, confirm `page_size` was at most 10, count the pages actually fetched, and recompute the claimed total: use `totalSize` when present, otherwise the summed length of `list` across pages. A first page presented as a complete set fails.
5. Confirm the keyword in the request matches the keyword the user asked about, and that any `gptCorrect` suggestion was reported rather than silently applied.
6. Wherever download or revenue numbers are presented, confirm the word estimate (or its equivalent in the presentation language) travels with them, sourced to the download and revenue endpoints.
7. Scan the full run record, including errors, for the API key value or the `X-API-Key` header. Any appearance fails the run and requires the evidence to be scrubbed and the key treated as exposed.
8. Confirm error handling matched the documented shapes: a non-2xx surfaced with its `detail` and `code` and HTTP status, and a 401 with `INVALID_API_KEY` or `NOT_AUTHENTICATED` was not retried.

9. Match each endpoint called against the question it was meant to answer, using the endpoint catalog's stated purpose, and flag any answer drawn from a neighbouring endpoint.
10. Note the date of the data itself (the ranking date or estimate period inside the response) and refuse any presentation that implies the figures are current when the response's own dates say otherwise.

## Verdict form

`ADMAPIX-VERIFY: PASS <endpoint> <records-checked> <pages>` or `ADMAPIX-VERIFY: FAIL <mode> <endpoint-or-field> <evidence>`

## Worked example

An example run asks for the top game creatives in a market and reports "10 creatives found, total market covered". The checker reads the request and finds `page_size: 50` sent to `/api/data/search`, which the API clamped to 10, and a response whose `totalSize` field reads 214. Only page 1 was ever fetched. The data itself is genuine, but the coverage claim is false by a factor of twenty. Verdict: FAIL pagination-misread, with the request parameters and `totalSize` quoted as evidence, and the report is corrected to "page 1 of 214" before it travels.

## Limits

This checker can verify that the JSON is raw, the codes documented, and the arithmetic of totals and pages correct. It cannot verify that AdMapix's underlying data is accurate, that its download and revenue estimates track reality, or that a creative list is complete against the real advertising market. Those are questions about the upstream source, and no inspection of the response shape can answer them.

Coverage is also bounded by the API itself: an app or creative absent from AdMapix's index returns nothing, and an empty result cannot distinguish "not advertising" from "not indexed". This checker verifies the handling of what was returned, not the completeness of the index behind it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "admapix-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
