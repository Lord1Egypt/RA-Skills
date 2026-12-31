---
name: spideydata-competitor-traffic
description: Compare estimated website visits for two to five competitor domains in the same worldwide 28-day reporting window using SpideyData’s Similarweb traffic comparison. Use for traffic benchmarking and domain visit gaps.
---

# Benchmark competitor website traffic

Use this workflow to compare the estimated scale of two to five named domains over the same 28 days. For the individual pages driving organic traffic, use the [competitor content skill](https://kieapi.com/skills/competitor-content-analysis). Use the connected Team's SpideyData MCP server. [Connection guide](https://kieapi.com/api-docs/mcp)

## Request one comparison

Normalize inputs to distinct bare domains. Use one primary domain and one to four peers. Set worldwide geography (`country: 999`) and total web traffic. The date range is inclusive: the end date must be exactly 27 days after the start. Report the dates used and label the scope as worldwide. A country-specific or device-specific request requires another data source.

Discover `similarweb_traffic_comparison_public_v1_similarweb_traffic_comparison_post` by its exact `capability_id` with `find_capabilities`. This is a Beta operation. Check the Team's current access and price. Use one `call_capability` comparison request. A new report gets a fresh idempotency key. Reuse the same key and inputs after a lost response.

```json
{"capability_id":"similarweb_traffic_comparison_public_v1_similarweb_traffic_comparison_post","body":{"domain":"example.com","comparison_domains":["example.org"],"country":999,"start_date":"2026-11-01","end_date":"2026-11-28","latest":"28d","web_source":"Total"},"idempotency_key":"traffic-example-pair-01"}
```

Check `isError`, HTTP status, and the status and limitations in `structuredContent.data`. Read the multi-domain table at `modules.visits_table_4` when its status is `success`. Use `data.Data[].Domain` and numeric `TotalVisits` from each row. Match by domain. The single-site table and chart can repeat the same traffic. Avoid summing across modules. A missing domain or unusable table leaves the comparison incomplete. If a period is unavailable, report the requested dates and returned error.

## Explain the gap

Cite the source operation, returned dates, domains, scope and observation date. For two comparable numbers report each estimate, the absolute difference and the ratio with the comparison domain named as the denominator. Leave the ratio unavailable if the denominator is zero or missing. Calculate a share of the selected sites only when all selected totals are available and their sum is positive. Label the denominator clearly. These are estimates of visits. They do not measure unique customers, conversions or market share. [Similarweb API reference](https://kieapi.com/api-docs/similarweb)
