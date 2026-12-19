---
name: ddg-web-search-verification-checker
description: Use when an agent has run DuckDuckGo Web Search (ddg-web-search by jakelin) and its output is about to be trusted: it verifies that results came from a real DuckDuckGo Lite fetch with the claimed query and region, that sponsored entries were skipped rather than cited, and that any fact used was confirmed by fetching the source page, not just its snippet. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside ddg-web-search; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: ddg-web-search
  subject-publisher: jakelin
  subject-version: 1.0.0
---

# DuckDuckGo Web Search Verification Checker

DuckDuckGo Web Search searches the web without an API key by fetching DuckDuckGo Lite through the built-in `web_fetch` tool: `web_fetch(url="https://lite.duckduckgo.com/lite/?q=QUERY", extractMode="text", maxChars=8000)`. It exists mainly as the fallback when `web_search` fails with a `missing_brave_api_key` error, and it returns numbered results with title, snippet, and URL, optionally region filtered with the `kl` parameter. The document prescribes a search-then-fetch pattern: search, pick the most relevant URLs, then fetch those pages for full content. The weak point is the snippet. A snippet is a fragment chosen by the index, results are sourced from Bing, and the first entries may be sponsored, so an answer built straight from the Lite page can carry ads, stale fragments, and mismatched context while looking like research. This checker verifies the fetch, the filtering, and the follow-through before results count.

## What the subject claims

- Search is a single `web_fetch` call to `https://lite.duckduckgo.com/lite/?q=QUERY` with `extractMode="text"` (not markdown) and `maxChars=8000`, with the query URL-encoded and `+` used for spaces.
- "Zero dependencies" and no API key or package install: the skill works with just the built-in `web_fetch`
  tool, as a fallback when `web_search` fails with `missing_brave_api_key`.
- Region filtering appends `&kl=REGION`, with codes such as `au-en`, `us-en`, `uk-en`, `de-de`, and `fr-fr`,
  and the full list at duckduckgo.com/params.
- Results appear as numbered items with title, snippet, and URL, and entries marked "Sponsored link" are ads
  to skip, with the note that the first 1 to 2 results may be ads.
- The workflow is the search-then-fetch pattern: search, pick the most relevant URLs, then use `web_fetch` on
  those URLs to read full content.
- Stated limitations: no reliable time or date filtering via fetch, text results only with no images or
  videos, results sourced from Bing so they may differ from Google, and Google search does not work via
  `web_fetch` because it is captcha blocked.

## Failure modes this checker watches

**Sponsored result cited as research.** The Lite page leads with ads marked "Sponsored link". An agent
skimming the numbered list can cite the first result, which is a paid placement, as the best source on the
topic, and the user's decision inherits an advertiser's framing.

**Snippet treated as the source.** Snippets are short fragments, sometimes stitched from different parts of a
page and sometimes old. Building a factual claim on a snippet without the follow-up fetch means the claim
rests on text the source page may not even contain in that form.

**Region claimed, region absent.** A question about prices, law, or availability in one country needs the `kl`
parameter. If the fetch omitted it, the results default to the searcher's apparent region, and a confident
local answer can be about the wrong country entirely.

**Query mangled in encoding.** Spaces must be `+`, exact phrases need encoded quotes (`%22exact+phrase%22`),
and special characters must be URL-encoded. A badly encoded query searches for different words than the user
asked about, and the results faithfully answer the wrong question.

**Truncation read as completeness.** `maxChars=8000` cuts the result list at a fixed size. Treating a
truncated list as the full result set understates what exists, and the best source may sit below the cut,
invisible to the agent that stopped reading.

**Stale results presented as current.** The document is explicit that Lite offers no reliable date filtering
through fetch. An answer about "the latest" anything built on these results carries an unknown age, and
presenting it as current invents a freshness the tool never promised.

## Procedure

1. Reconstruct the actual fetch: confirm the URL was `lite.duckduckgo.com/lite/` with the claimed query,
   correctly encoded, `extractMode="text"`, and the `kl` region parameter present whenever a region was
   claimed or clearly implied by the question.
2. Re-read the returned result list and mark every entry flagged "Sponsored link". Confirm none of them
   appears among the sources the answer relies on, and that organic results were used in their place.
3. For every factual claim drawn from the search, confirm the search-then-fetch pattern was completed: the
   source URL was fetched in full and the claim's wording is supported by the fetched page, not only by its
   snippet.
4. Check result coverage against `maxChars`. If the response was cut at the limit, note the truncation; a
   claim about "the top results" or "no source exists" cannot pass on a truncated list without a second fetch
   at a higher limit.
5. Check dates on any time-sensitive claim by reading the fetched page's own date signals. Where no date can
   be established, the answer must say the age is unknown; presenting the result as recent fails.
6. Confirm the answer respects the stated limits: no image or video findings claimed from a text-only tool,
   and no claim that results match Google's when the document says results are sourced from Bing.

## Verdict form

`DDG-WEB-SEARCH-VERIFY: PASS` or `DDG-WEB-SEARCH-VERIFY: FAIL <mode> <evidence>` with fields: query and region as fetched, sponsored entries excluded, claims traced to fetched pages, and truncation noted.

## Worked example

Example run: asked for the best coffee in Melbourne, an agent answers from the first Lite result and quotes
its snippet as the cafe's own description. The checker finds the fetch carried no `kl=au-en`, the first result
is marked "Sponsored link", and no follow-up fetch of any cafe page happened. Verdict: `DDG-WEB-SEARCH-VERIFY:
FAIL sponsored-cited result 1 is a sponsored link; region-absent no kl parameter; snippet-only no source page
fetched`. The search is rerun with the region set, ads skipped, and the chosen cafe's page fetched before the
answer stands.

## Limits

This checker verifies the search mechanics and the chain from result to claim. It cannot make DuckDuckGo's
Bing-sourced index complete, cannot date a page that carries no date, and cannot judge whether the best source
was among the results the index chose to return. It also cannot verify anything the user saw in a different
search tool.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "ddg-web-search-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the
case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
