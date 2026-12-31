---
name: spideydata-keyword-clustering
description: Group a supplied list of keywords by overlap in live Google organic results and decide which queries should share a page. Use for keyword clustering, SERP overlap and keyword-to-page mapping.
---

# Group keywords into pages

Use this workflow when the decision is whether several queries belong on the same page. Start with the supplied terms, country, language and device. Default to a first pass of up to five distinct terms and tell the editor which terms you included. For keyword discovery from a single seed, use the [Google Trends skill](https://kieapi.com/skills/google-trends-keyword-research).

## Collect comparable search results

Use the connected Team's SpideyData MCP server. If needed, follow the [setup guide](https://kieapi.com/api-docs/mcp). Use `find_capabilities` with `capability_id="searchSerpGoogleOrganic"` and check the exact match. Call `call_capability` once per distinct keyword with the same country, language and device. Each completed search costs 2 Credits, including an empty result. Use a fresh idempotency key per keyword and snapshot. Reuse it with the identical request after a lost response.

```json
{"capability_id":"searchSerpGoogleOrganic","body":{"q":"cold brew ratio","country":"US","hl":"en","device":"desktop"},"idempotency_key":"cluster-example-ratio-01"}
```

Check `isError` and `structuredContent.http_status`. On HTTP 200 read `structuredContent.data.organic` in rank order. Keep up to ten distinct organic destination URLs per term. Retain the original URLs as citations. For comparison remove fragments and known tracking parameters, lowercase hostnames and preserve meaningful paths and query parameters. Keep distinct pages on the same domain separate. When a result uses a search-engine redirect, compare its explicit destination URL if supplied. Exclude unresolved redirects from matching and record how many you omitted. Record each query's result count, settings and observation date.

## Decide where each query belongs

For every pair, list both sampled depths, the count of matching URLs and the links that matched. Compare titles and snippets to identify the dominant page type or task. As an editorial starting rule with ten results on each side, three or more shared URLs and a matching user task make a pair a candidate for one page. With zero or one shared URL and different tasks, propose separate pages. Mark borderline pairs, shallow samples and conflicting evidence for review. An empty or failed search gives insufficient evidence to split the pair.

For larger groups check every member against the other members before assigning one page. A match between A and B and another between B and C is insufficient evidence that A and C belong together. Deliver a table of proposed page, representative query, supporting queries, shared URLs and reasoning. Follow with unresolved pairs and their missing evidence. [Google SERP reference](https://kieapi.com/api-docs/serp)
