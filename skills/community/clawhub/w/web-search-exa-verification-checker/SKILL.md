---
name: web-search-exa-verification-checker
description: Use when an agent has run Web Search by Exa (web-search-exa by theishangoswami) and its output is about to be trusted: it verifies that results came from the Exa tool matching the claim, that domain, date, and category filters were actually applied, that cited content traces to returned highlights or text, and that deep research was polled to completion before its report was used. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside web-search-exa; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: web-search-exa
  subject-publisher: theishangoswami
  subject-version: 2.0.0
---

# Web Search by Exa Verification Checker

Web Search by Exa runs neural search through the Exa MCP server at `https://mcp.exa.ai/mcp`. Its basic tools, `web_search_exa`, `get_code_context_exa`, and `company_research_exa`, work without an API key, while `web_search_advanced_exa`, `crawling_exa`, `people_search_exa`, the `deep_researcher_start` and `deep_researcher_check` pair, and `deep_search_exa` open up filters, extraction, and synthesized research. The advanced tool carries the precision machinery: `includeDomains` and `excludeDomains`, `category` targeting (company, people, research paper, news, tweet, personal site, financial report), `startPublishedDate` and `endPublishedDate`, `maxAgeHours` freshness control, and content modes of highlights, text, and LLM summary with optional JSON schema. Because the outputs arrive as clean, confident, LLM-ready text, a filtered search that silently ran unfiltered, or a summary presented as source text, is hard to spot from the answer alone. This checker compares the claim against the actual call and the returned content.

## What the subject claims

- The MCP server is `https://mcp.exa.ai/mcp`; basic tools need no key, and appending `exaApiKey` unlocks higher limits and all tools, with a `tools` parameter enabling specific optional tools.
- `web_search_exa` takes a natural language `query`, `numResults` (default 10), a `type` of auto, fast, or
  deep, `livecrawl` of fallback or preferred, and `contextMaxCharacters`.
- `web_search_advanced_exa` adds domain filters (include list capped at 1200), date range filters, category
  targeting, `maxAgeHours` where 0 means always livecrawl and -1 means cache only, and content modes:
  highlights, full text, and summary with an optional structured schema.
- `company_research_exa` returns a business overview, recent news, funding, and competitive landscape in one
  call, and `people_search_exa` returns LinkedIn profiles and professional backgrounds.
- `deep_researcher_start` begins an async research task and `deep_researcher_check` is polled with its
  researchId until status is `completed`, when the full report arrives.
- `deep_search_exa` is a single call that returns a synthesized answer with grounded citations and requires an
  API key, with structured output available through `outputSchema`.
- Query craft matters because Exa matches on meaning: describe the page wanted, use `category` when the
  content type is known, and prefer `highlights` for token efficiency in agent workflows.

## Failure modes this checker watches

**Filters claimed, filters absent.** An agent reports a search "limited to OWASP and Auth0" or "papers only,
after 2024", but the call went to basic `web_search_exa`, which has no such parameters, or the advanced call
omitted them. The result set then includes everything the filter was meant to exclude, and conclusions about a
scoped literature rest on an unscoped one.

**Summary wearing the clothes of source text.** The summary content mode is an LLM-generated condensation, and
`deep_search_exa` returns a synthesis. Presenting either as a quotation or as the page's own words
misattributes machine paraphrase to a named source, which is exactly the kind of error that survives because
the text reads cleanly.

**Freshness that was never set.** News claims depend on `maxAgeHours` and date filters. A search run with
default caching can return pages days or years old while the answer speaks in the present tense, and
`livecrawl` left at fallback means stale cache was acceptable by design.

**Deep research reported before completion.** The researcher pair is asynchronous. An agent that reads an
early `deep_researcher_check` response, or never polls to `completed`, can present a partial scan as the
finished report, with sections the completed run would have corrected or removed.

**Result counts and categories that drift.** `numResults` caps what returns, and `category` steers what kind
of page returns. Reporting "the top 25 companies" from a call that returned 10, or treating personal site
results as company pages, inflates coverage the search never had.

**Code context from the wrong shelf.** `get_code_context_exa` draws on GitHub, Stack Overflow, and official
docs. An answer that attributes an example to official documentation when it came from an old forum answer
sends the user to implement against a deprecated pattern with borrowed authority.

## Procedure

1. Identify the exact tool called for each claim and its parameters. Match the claim's scope to the tool's
   capability: any domain, date, or category claim requires `web_search_advanced_exa` with those parameters
   present in the call.
2. Count the results actually returned and compare with any count the answer asserts. Check `numResults` and
   refuse coverage claims beyond the returned set.
3. For every quoted or closely paraphrased passage, locate it in the returned highlights or text content. If
   the passage exists only in a summary-mode output or a `deep_search_exa` synthesis, it must be labeled as
   synthesis, not source wording.
4. For freshness claims, read `maxAgeHours`, `startPublishedDate`, and `livecrawl` from the call, and check
   returned publication dates against them. A result outside the claimed window fails.
5. For deep research, confirm the `deep_researcher_check` polling reached status `completed` for the same
   researchId that `deep_researcher_start` returned, and that the report used is the completed response.
6. For company and people claims, confirm the source tool (`company_research_exa`, `people_search_exa`, or the
   matching advanced category) and that named facts, funding, roles, appear in the returned content rather
   than only in the agent's prose.
7. Spot-check one or two result URLs with `crawling_exa` or a direct read when a fact is load-bearing. A page
   whose real content contradicts its snippet fails the claim built on it.

## Verdict form

`WEB-SEARCH-EXA-VERIFY: PASS` or `WEB-SEARCH-EXA-VERIFY: FAIL <mode> <evidence>` with fields: tool called, parameters verified, results counted, and passages traced to returned content.

## Worked example

Example run: an agent answers a question about current AI regulation, citing three developments "from the last
three days". The checker inspects the call and finds basic `web_search_exa` with no `maxAgeHours` and no
category, and one cited page carries a publication date eleven months old. Verdict: `WEB-SEARCH-EXA-VERIFY:
FAIL freshness-never-set no date controls on call; 1 of 3 sources outside claimed window`. The search is rerun
through `web_search_advanced_exa` with category news and `maxAgeHours: 72` before the answer is trusted.

## Limits

This checker verifies that calls, filters, and citations match the claims made about them. It cannot judge
whether Exa's index itself is complete or current beyond the parameters set, and it cannot make a true
statement out of a false source page. Neural ranking quality, why one page outranked another, is Exa's
internals and outside this check.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "web-search-exa-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the
case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
