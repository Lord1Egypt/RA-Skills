---
name: spideydata-local-competitors
description: Use SpideyData Google Maps search to shortlist and compare businesses for a local service around a specified map center. Use for a local competitor analysis with categories, addresses and supporting listing evidence.
---

# Compare local competitors in a map view

Use this workflow to shortlist businesses competing for a local service or storefront visit. Start with the service keyword, map center and viewport. If the user gives an ambiguous city name, resolve the intended location before searching. State the coordinates and viewport used. A viewport is not a promise of complete coverage within a geographic radius.

## Get one bounded set of listings

Use the connected Team's SpideyData MCP server. [Setup guide](https://kieapi.com/api-docs/mcp). Discover `searchGoogleMaps` by its exact `capability_id` with `find_capabilities`. Start with one page and five places. A completed search costs 10 Credits plus 3 per unique returned place. This first pass costs at most 25 Credits. Use `call_capability` with a fresh key for each distinct search. Reuse it only for an identical replay.

```json
{"capability_id":"searchGoogleMaps","body":{"keyword":"bicycle repair","latitude":45.5231,"longitude":-122.6765,"viewport_span":10000,"page_size":5,"max_pages":1},"idempotency_key":"local-example-portland-01"}
```

Check MCP `isError` and HTTP status. Read `structuredContent.data.results`, `query`, `termination` and `total_unique_results`. Deduplicate by `data_id`. In the comparison table put the business name, category, address, rating when returned, and website or opaque data ID for reference. Keep missing fields blank. A website is a business source; preserve the data ID as the identifier for the Maps observation. An empty result means this search found no listings for the chosen view.

## Classify the shortlist

State the rule used to separate direct competitors from adjacent businesses. For example, a bicycle repair shop fits a repair query, while a bicycle retailer with no service evidence needs review. If the user has named their own location, identify it separately. For chains retain distinct physical outlets. Cite the listing evidence behind each match and propose one concrete follow-up, such as checking whether a retailer offers the specialty repair in question.

Include the search settings, observation date, number of distinct places and any termination or coverage limitation. The displayed position describes this search. Avoid inferring citywide rankings, market share or review counts from a rating. [Google Maps API reference](https://kieapi.com/api-docs/google-maps)
