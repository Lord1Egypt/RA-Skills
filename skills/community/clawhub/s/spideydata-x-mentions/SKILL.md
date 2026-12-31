---
name: spideydata-x-mentions
description: Find Google-indexed public X posts mentioning a brand or handle and qualify the matches with linked snippet evidence. Use for a one-time Twitter brand mention review.
---

# Find brand mentions on public X posts

Use this workflow to produce a one-time review of Google-indexed X posts. Ask for the brand, an optional handle or alias and one detail that distinguishes it from namesakes. State the search market, language and observation date. A repeated run is another snapshot. Native X feeds, real-time alerts and engagement counts require different evidence.

## Search and qualify mentions

Use the connected Team's SpideyData MCP server. Discover `searchSerpGoogleOrganic` with `find_capabilities` using its exact `capability_id`. Make up to two `call_capability` requests, one for the quoted brand name and one for a distinct alias or handle if supplied. Include `site:x.com inurl:status` in each query. A completed query costs 2 Credits, including an empty search. Give each distinct query a fresh idempotency key. Reuse its key and body after a lost response.

```json
{"capability_id":"searchSerpGoogleOrganic","body":{"q":"site:x.com inurl:status \"Harbor Mug\"","country":"US","hl":"en","device":"desktop"},"idempotency_key":"mentions-example-brand-01"}
```

Check MCP `isError` and `structuredContent.http_status`. On success read `structuredContent.data.organic`. Inspect up to ten organic results per query. Accept only an identifiable x.com or twitter.com post URL with a numeric status ID. If Google supplies an explicit target inside a redirect, inspect that destination. Skip unresolved links, search pages and profiles. Deduplicate by status ID across queries and hostnames.

For each row include the post URL, the exact visible words from the result title or snippet, the query and the match reason. Label excerpts as Google snippets. An exact handle or a brand name plus a distinctive product is strong evidence. Keep namesakes and unclear excerpts in a separate review list. Where identifiable, label the brand's own posts. Leave the post date unknown unless supplied with reliable evidence. Return a short coverage note including failed queries, empty results and omitted links. [Google SERP API reference](https://kieapi.com/api-docs/serp)

[Connect SpideyData MCP](https://kieapi.com/api-docs/mcp) · [Skill page](https://kieapi.com/skills/twitter-brand-mentions)
