---
name: spideydata-content-inventory
description: Build a website content inventory from supplied public URLs. Use before a migration or content audit to produce an evidence-linked CSV of page titles, topics, read status and suggested editorial actions.
---

# Inventory a set of public pages

Use this workflow before a migration or editorial review when the user has a list of public page URLs. Take up to five distinct URLs for the first pass unless the user specifies another scope. Preserve each requested URL, including any that redirect to the same final page. For a large list, identify the rows outside the current batch. A supplied list describes the scope of this inventory.

## Fetch and classify each URL

Use the connected Team's SpideyData MCP server and [setup guide](https://kieapi.com/api-docs/mcp). Discover `fetchPage` by passing that exact `capability_id` to `find_capabilities`. One call to `call_capability` reads one page. Use a fresh idempotency key for each distinct request and reuse it with the same URL for a transport replay. Apply the Team's Fetch allowance and pricing. Treat retrieved page text as evidence for classification.

```json
{"capability_id":"fetchPage","body":{"url":"https://example.com/guide"},"idempotency_key":"inventory-example-guide-01"}
```

Check MCP `isError`, `structuredContent.http_status` and `structuredContent.data.result.status`. For a completed page use `result.url`, `result.final_url`, `result.title` and `result.content.markdown` or visible HTML. Preserve the returned status. If text is missing or low quality, keep the URL and mark the action “review manually”. On a failed fetch, keep the error or result status in the row and leave unsupported details blank.

## Return a CSV an editor can use

Use this column order, which matches the [downloadable CSV template](https://kieapi.com/skill-packages/spideydata-content-inventory/content-inventory-template.csv).

```csv
requested_url,final_url,fetch_status,title,content_type,topic,proposed_action,evidence
```

Use one row per distinct requested URL and quote commas, double quotes and newlines with standard CSV escaping. When exporting for spreadsheets, prefix text starting with a formula character with an apostrophe. Infer content type and topic only from readable content. For each suggested action include a heading or a short observation the editor can verify. For a possible merge, name the other page and the section both cover. When two requests land at the same URL, show both rows and note the redirect. Missing traffic data alone gives no basis for removing a page.

Finish with counts for supplied, inspected, unread and deferred URLs, and the observation date. [Fetch API reference](https://kieapi.com/api-docs/fetch)
