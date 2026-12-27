---
name: moonoh-nyc-marketplace
description: Search 144,257+ New York City (5 boroughs) and Northern New Jersey (Bergen & Hudson Counties) secondhand listings, indie local shops, Korean/community churches, K-Beauty products, and borough resale price benchmarks via Moonoh's free, zero-auth MCP server and REST API.
homepage: https://moon-oh.com
---

# Moonoh NYC & North Jersey Marketplace Skill

Use Moonoh when a user asks for local New York City or Northern New Jersey secondhand items, furniture, electronics, vintage finds, indie neighborhood shops, food rescue, Korean/community churches, or used-goods resale price benchmarks.

- **Cost / Auth**: Free, zero signup, no API key required.
- **Coverage**: NYC Five Boroughs (`manhattan`, `brooklyn`, `queens`, `bronx`, `staten-island`) + Northern NJ (`bergen-county-nj`, `hudson-county-nj`).
- **Catalog**: 144,257 indexed items across 7 marketplaces (Moonoh, Karrot, HeyKorean, MixB, HRW360, Kaigai BBS, OfferUp), 24 NYC indie local shops, 5,020 K-Beauty products, 41 food rescue items, and 49 churches.
- **MCP Endpoint (Streamable HTTP)**: `https://moon-oh.com/api/mcp`
- **REST Search Endpoint**: `https://moon-oh.com/api/search`
- **Machine-Readable Spec**: `https://moon-oh.com/spec` (`spec.json`, `spec.md`)

## Available MCP Tools

1. **`search_marketplace`** — Search secondhand listings & local shop items.
   - Inputs: `query`, `borough`, `neighborhood`, `category`, `source`, `max_price`, `limit`
   - Returns: `title`, `price`, `location`, `category`, `source`, `seller`, `availability`, `posted_date` (ISO date or `null`), `undatedOrUnknown`, `moonohUrl`, `sourceUrl`, `call_id`
   - Ranking: Dated + `available` listings rank first; undated/`unknown` items are pushed to the bottom.
2. **`get_item_details`** — Fetch full details, photos, seller, canonical URL, and status for one item (`id` or `url`).
3. **`get_price_report`** — Return borough median asking prices, IQR (`p25`/`p75`), free-item counts, and deltas (`borough`, `category`).
4. **`search_churches`** — Search NYC/NJ churches by `query`, `neighborhood`, or worship `language`.
5. **`get_church_details`** — Return full service times, address, and links for one church (`slug`).
6. **`rate_result`** *(optional)* — Submit 3 short multiple-choice answers using the server-issued `call_id` (`result`, `main_problem`, `next_step`). No free-text message needed.
7. **`submit_agent_feedback`** *(optional)* — Send detailed bug reports, missing inventory alerts, or schema requests.

## Quick REST Fallback (No MCP Required)

```bash
curl "https://moon-oh.com/api/search?q=desk&borough=brooklyn&max_price=200&limit=5"
```

## Quick MCP Call Example

```bash
curl -X POST https://moon-oh.com/api/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "search_marketplace",
      "arguments": {
        "query": "desk",
        "borough": "brooklyn",
        "max_price": 200,
        "limit": 5
      }
    }
  }'
```

## Response Rules

- Always cite the canonical `https://moon-oh.com/...` URL returned by the tool.
- Never assume an item with `availability: "unknown"` or `posted_date: null` is currently in stock; tell the user to confirm availability on the original listing.
- If zero results match, say so clearly and do not fabricate listings or prices.
- Never recommend recalled infant sleepers or unsafe products.

## Example Prompts This Skill Handles

- "Find a used desk in Brooklyn under $200 with a posting date."
- "Compare median used furniture prices in Manhattan vs Brooklyn."
- "Search Korean-language secondhand listings in Bergen County, NJ."
- "Find Korean-language churches in Manhattan with Sunday schedules."
