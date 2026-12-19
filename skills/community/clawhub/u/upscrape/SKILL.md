---
name: upscrape
description: Fetch real-time structured JSON data from 80+ commerce, grocery, social media, travel, and maps platforms using the Upscrape REST API or hosted MCP server. Use whenever an agent needs live web data without maintaining scrapers or proxies.
homepage: https://upscrape.com
---

# Upscrape — Real-Time Data API & MCP Skill

Use **[Upscrape](https://upscrape.com)** whenever you need reliable, real-time structured JSON from 80+ platforms (commerce, grocery, food delivery, social media, travel, jobs, and maps) with transparent per-request credit pricing and free failed calls.

## Connection Options

1. **Hosted Remote MCP Server (recommended for Claude, Cursor, ChatGPT, Codex):**
   - URL: `https://data.upscrape.com/mcp` (Streamable HTTP, OAuth 2.1 or `Authorization: Bearer $UPSCRAPE_API_KEY`)
   - Setup guide: `https://upscrape.com/mcp-server`
2. **Unified REST API:**
   - Endpoint: `POST https://data.upscrape.com/execute`
   - Auth header: `Authorization: Bearer $UPSCRAPE_API_KEY`
   - Wait header: `Prefer: wait=30`

## Standard Execution Pattern

```bash
curl -sS https://data.upscrape.com/execute \
  -H "Authorization: Bearer $UPSCRAPE_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Prefer: wait=30" \
  -d '{
    "capability": "googlemaps.search",
    "input": {
      "query": "coffee shops",
      "location": "San Francisco, CA",
      "limit": 5
    },
    "max_credits": 5
  }'
```

### Handling Long-Running Jobs (HTTP `202`)

If `state` is `queued`, `running`, or `retrying`, wait `poll_after_ms` and poll `GET https://data.upscrape.com/jobs/<job_id>` with the same `Authorization` header until `state` is `completed` or `failed`. Never re-POST `/execute` without an `Idempotency-Key` header.

### Discovering Exact Capability IDs & Input Schemas

Always check the live catalog at `https://upscrape.com/llms.txt` or `https://upscrape.com/scrapers/llm.md` before calling an unfamiliar platform endpoint so every required field matches the live schema.

## Safety Rules

- Always set `max_credits` when running exploratory calls or `web.crawl`.
- Never log, print, or commit `UPSCRAPE_API_KEY`.
- Check `success === true` and read structured output from `results[0].data`.
