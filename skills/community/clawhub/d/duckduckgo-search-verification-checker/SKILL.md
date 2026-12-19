---
name: duckduckgo-search-verification-checker
description: Use when an agent has run DuckDuckGo Search (duckduckgo-search by 10e9928a) and its output is about to be trusted: it verifies that reported results match what the DDGS calls actually returned for the stated query, region, safesearch, timelimit, and max_results, that titles, links, and snippets were not altered or invented, and that news dates and sources are reported as returned. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside duckduckgo-search; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: duckduckgo-search
  subject-publisher: 10e9928a
  subject-version: 1.0.0
---

# DuckDuckGo Search Verification Checker

The duckduckgo-search skill retrieves web information through the DuckDuckGo search library, using the `DDGS` class from the `duckduckgo_search` Python package. It offers text search through `ddgs.text`, news through `ddgs.news`, images, videos, instant answers, suggestions, and maps search, each parameterized by `region` (such as `cn-zh`, `us-en`, or `wt-wt`), `safesearch`, `timelimit` (`d`, `w`, `m`, `y`), and `max_results`, with no API key required. Search results are the raw material for answers people act on, and a result list is easy to embellish: a snippet paraphrased into a stronger claim, a link that does not resolve, or a stale story presented as today's news. This checker compares the reported results against what the calls actually returned.

This checker is an independent read, not a rerun of the work for its own sake.
It takes the subject's reported output as a claim, gathers the strongest
evidence the subject's own artifacts can offer, and compares the two.
Where they agree, the output can be trusted and quoted onward.
Where they disagree, the disagreement is named with its evidence, and the
output goes back for correction before it reaches anyone who would act on it.

## What the subject claims

- Text search returns results with `title`, `href`, and `body` fields, as in the basic `ddgs.text('Python tutorial', max_results=5)` example.
- News search returns `title`, `source`, `date`, and `url` fields, with `timelimit` values `d` for the past 24 hours, `w` for a week, and `m` for a month.
- Region codes scope results: `cn-zh` for China, `us-en` for the United States, `uk-en`, `jp-jp`, `kr-kr`, and `wt-wt` for no regional restriction.
- Safe search has three levels: `on` for strict filtering, `moderate` as the default, and `off`.
- Image search returns `image`, `thumbnail`, and `source` fields with size, type, and layout filters; video search returns `duration`, `publisher`, and `content` fields.
- The document's own usage notes require respecting rate limits, adding `time.sleep` delays between batch queries, keeping result counts reasonable, and handling `DuckDuckGoSearchException` rather than ignoring failures.
- Saved output, in the document's example, is a JSON file recording the query, an ISO timestamp, and the results list.

## Failure modes this checker watches

**Invented or embellished results.** A reported result whose title, link, or snippet does not appear in what `ddgs.text` returned is a fabrication wearing a search result's clothing. Snippets are especially easy to strengthen in paraphrase until the source appears to say what the answer needed it to say.

**Parameters misreported.** A search run with `region='cn-zh'` reported as global, or a `timelimit` left unset reported as "past 24 hours", changes what the results mean. News gathered with no time limit can include years-old stories that a claimed `timelimit='d'` would have excluded.

**Stale news presented as current.** The news method returns a `date` per result. Reporting a story without its date, or describing the set as latest when the dates span months, turns an archive into a breaking-news claim.

**Dead or mismatched links.** An `href` copied with an error, or a title paired with another result's URL, sends the reader somewhere that does not support the claim attached to it. The citation looks checkable and is not.

**Empty or failed search reported as no results exist.** Rate limiting and network failures raise exceptions the document says to handle. An agent that swallows a `DuckDuckGoSearchException` and reports "nothing found" converts a tool failure into a false statement about the world.

**Count inflation.** Reporting ten results when `max_results=5` was set, or padding a short return with results from a different query, overstates the evidence base behind whatever conclusion the search was feeding.

**Instant answers and suggestions treated as sources.** `ddgs.answers` returns a synthesized instant answer and `ddgs.suggestions` returns query phrases, neither of which is a retrieved document. Citing an instant answer as a found source, or a suggestion as a result, gives the answer a provenance it never had.

## Procedure

1. Record the exact call behind the reported results: method (`text`, `news`, `images`, `videos`, `answers`, `suggestions`, `maps`), query string, `region`, `safesearch`, `timelimit`, and `max_results`.
2. Re-run the same call and compare the returned list against the reported list result by result: title, link field (`href` or `url`), and snippet or body text. Any reported result absent from the fresh return is flagged, allowing for ranking changes between runs.
3. Where the subject saved results to a JSON file, prefer that file as the source of truth over a re-run, and check its recorded query and timestamp against the claim.
4. Open at least the top cited link and confirm it resolves and that the page's actual title and content support the claim the result was cited for.
5. For news, list the returned `date` and `source` for every cited story and confirm any "latest" or "today" framing in the report is consistent with those dates and the `timelimit` actually used.
6. Confirm the reported count does not exceed `max_results` and matches the number of results the call returned.
7. Check the run for error handling: if a call raised or returned empty, confirm the report says the search failed or was limited, rather than asserting that no results exist.
8. For batch searches, confirm a delay separated the queries and that results were not merged across queries without labels.
9. For image and video results, confirm the `image`, `thumbnail`, `publisher`, and `duration` fields were reported as returned, not reconstructed from the title.
10. Confirm no instant answer or suggestion is cited as a retrieved source anywhere in the report; each citation must trace to a text, news, image, video, or maps result.
11. Refuse to pass results whose query and parameters cannot be recovered from the run.

## Verdict form

`DUCKDUCKGO-SEARCH-VERIFY: PASS` or `DUCKDUCKGO-SEARCH-VERIFY: FAIL <mode> <evidence>` with fields: method and query checked, parameters (region, safesearch, timelimit, max_results), results compared (reported vs returned), link resolution spot-check result, news date range where applicable, and error-handling confirmation.

## Worked example

An agent searches `ddgs.news` for a product launch with `timelimit='d'` and reports three stories from the past day, quoting dates and sources. The checker re-runs the call and finds the returned set holds five stories whose dates span the past eleven days, because the agent's actual call had left `timelimit` unset and the past-day framing was added in the write-up. Two of the three quoted stories are a week old. The verdict is `DUCKDUCKGO-SEARCH-VERIFY: FAIL stale-news-framing timelimit unset in the call, returned dates span 11 days, report claimed past 24 hours`. The report is corrected to carry the real dates before anyone cites it.


Search output is a starting point with a timestamp and a parameter set; the checker's work is making sure the report keeps both attached, so a reader can tell fresh evidence from an old story in new clothes.

## Limits

Search results change between runs as indexes update, so a re-run cannot reproduce a list exactly; the checker judges consistency of the cited results, not byte equality of the whole list. It verifies that results were returned and reported honestly, not that the sources themselves are true. Region and personalization effects in the underlying service can make results differ across machines and moments, which bounds how strict a comparison can be.


It also cannot verify maps results against the physical world; an address or phone number returned by `ddgs.maps` is checked for faithful reporting, not for whether the business still stands there.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "duckduckgo-search-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
