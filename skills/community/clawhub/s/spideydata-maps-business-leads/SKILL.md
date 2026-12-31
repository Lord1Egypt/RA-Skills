---
name: spideydata-maps-business-leads
description: Find local business prospects on Google Maps by category and area, qualify their fit, and export a CRM-ready CSV with available business contact details and listing IDs.
---

# Build a Google Maps business lead sheet

Use this workflow for a local business prospect list. Ask what the user sells, what kind of account might buy it, and which area to search. Start with one service or category and an explicit map center and viewport. Qualify accounts using listing evidence, such as business category and location. A location or category match supports a prospect hypothesis; it gives no proof that the business wants to buy.

## Find places and fill contact gaps

Use the connected Team's SpideyData MCP server. Discover `searchGoogleMaps` and `getGoogleMapsPlaceDetails` separately through `find_capabilities` using each exact `capability_id`. One completed search costs 10 Credits plus 3 per unique place. A successful detail read costs 10 Credits. One page of ten places and two details costs up to 60 Credits. Use a fresh key per distinct request. Reuse a key only with the identical payload for a replay.

```json
{"capability_id":"searchGoogleMaps","body":{"keyword":"cafe","latitude":45.5231,"longitude":-122.6765,"viewport_span":10000,"page_size":10,"max_pages":1},"idempotency_key":"leads-example-cafes-01"}
```

Check MCP `isError` and HTTP status. Read `structuredContent.data.results` and deduplicate by the opaque `data_id`. Keep distinct branches separate. For up to two plausible matches missing a relevant business contact field, pass the actual ID returned by search to `getGoogleMapsPlaceDetails`. The example ID is a placeholder.

```json
{"capability_id":"getGoogleMapsPlaceDetails","body":{"data_id":"0x1:0x2"},"idempotency_key":"leads-example-detail-01"}
```

Use the returned name, category, address, website and the listed business phone when present (`phone_e164` or `phone_display`). Merge details by data ID; do not overwrite a usable search field with an empty value. If details fail, retain the original prospect and mark its missing field for review. Leave email and buyer identity out of the sheet; these calls do not supply them.

## Deliver the handoff

Use the [CSV template](https://kieapi.com/skill-packages/spideydata-maps-business-leads/business-leads-template.csv). Keep a stable header and one row per prospect.

```csv
business_name,category,address,website,business_phone,data_id,fit_evidence,next_step
```

Give each row a concrete fit reason and a verification step, such as checking the café menu for pastry service. Leave unknown contact fields blank. Quote CSV fields correctly, neutralize spreadsheet formulas in externally sourced text, and import telephone and ID columns as text. Cite the ID and listed website where available. Report the map center, viewport, query, date, unique places, detail reads and final prospect count. If the search returns no matches, provide the empty header and the search scope. [Maps API reference](https://kieapi.com/api-docs/google-maps)

[Connect SpideyData MCP](https://kieapi.com/api-docs/mcp) · [Skill page](https://kieapi.com/skills/google-maps-lead-generation)
