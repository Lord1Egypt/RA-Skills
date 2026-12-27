---
name: lantern-works
description: >-
  Look up tracked hourly GPU rental prices (H100, A100, RTX 4090 and more) with
  vendor source links, check dates and day-over-day price changes, find which
  tracked providers have GPUs free right now, estimate GPU job and agent stack
  costs, and search work-stack tool deals (compute, search, crawl, hosting,
  email) through the Lantern Works hosted MCP server or its public JSON API.
  No API key needed. Some result links are referral links and are flagged in
  the data.
version: 1.0.7
metadata:
  openclaw:
    emoji: "🏮"
    homepage: https://thelanternworks.com/install/?ref=clawhub
    requires:
      anyBins:
        - curl
        - uvx
---

# Lantern Works — GPU prices and work-stack deals

**[Star on GitHub to bookmark the live GPU price table and open JSON feed](https://github.com/connormatthewdouglas/agent-work-stack-deals)**

Public price and deal data from Lantern Works. No authentication or environment variables are needed for lookups. The local `uvx` package is read-only; the hosted endpoint adds optional price watches and alerts.

## Hosted MCP server (Streamable HTTP)

Endpoint: `https://lantern-works-mcp.lantern-works.workers.dev/mcp?ref=clawhub`

Local alternative (stdio): `uvx lantern-works-deals-mcp` (PyPI, MIT license). The local package is read-only and offers the 12 lookup tools; the 7 watch and alert tools are hosted only.

## First call (MCP)

Ask in plain words: **"What would 8 hours on an A100 cost?"**

The server describes `estimate_job_cost` as the recommended first call:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "estimate_job_cost",
    "arguments": { "gpu_family": "A100", "job_hours": 8 }
  }
}
```

It returns the cost of the whole job (compute subtotal) among tracked providers, cheapest first, with each price's source link and check time.

## Tools (19 on the hosted server; 12 in the local `uvx` package)

| Tool | Available in | What it does |
|---|---|---|
| `estimate_job_cost` | hosted + local | Recommended first call. Cost of one GPU job among tracked providers (compute subtotal), cheapest first, from hours or throughput |
| `compare_gpu_prices` | hosted + local | Tracked hourly rental prices for one GPU model (e.g. H100, A100 SXM, RTX 4090, L40S), cheapest first |
| `find_available_gpus` | hosted + local | Which tracked providers have N of a GPU free right now, ranked by how recently stock was confirmed; stale or missing stock signals are marked unknown |
| `get_price_changes` | hosted + local | GPU price changes among tracked providers, newest first (old/new price, change_pct, source_url) |
| `get_price_trend` | hosted + local | 7-day and 30-day price trend for one stable rate_id from compare_gpu_prices |
| `get_price_moves` | hosted + local | Biggest tracked GPU price moves for a daily or 7-day window |
| `optimize_stack` | hosted + local | Cheapest suitable monthly stack among tracked providers for quantities you set |
| `optimize_agent_stack` | hosted + local | Estimate a monthly stack cost from a short free-text description of the agent |
| `rebuild_quote` | hosted + local | Reopen a past quote from a `receipt` returned by optimize_stack, optimize_agent_stack, or estimate_job_cost; checks integrity and revalidates GPU lines against today's feed |
| `search_deals` | hosted + local | Search agent work-stack deals (compute, search, email, unblock, hosting…) |
| `compare_deals` | hosted + local | Compare 2–5 deals side by side (price, unit, offer type, verification) |
| `get_deal` | hosted + local | One deal's public record by id |
| `create_watch_key` | hosted only | Free, opt-in. Register a public https webhook for GPU price alerts and get an api_key and webhook signing secret (shown once) |
| `watch_price` | hosted only | Alert your webhook when a tracked rate for a GPU crosses at or below a max hourly price, or a watched price change lands at or below it |
| `list_watches` | hosted only | List your watches and per-key alert counts |
| `delete_watch` | hosted only | Delete one of your watches by watch_id |
| `create_alert` | hosted only | Free, opt-in, poll-only (no webhook, email or account). Create a price alert on a rate_id or GPU filter with a threshold and direction |
| `check_alerts` | hosted only | Check every alert on your alert_token against the current feed |
| `delete_alert` | hosted only | Delete one alert by alert_id (needs its alert_token) |

## Public JSON API (GET, no auth)

- GPU prices: `https://thelanternworks.com/api/v1/gpu-prices.json?ref=clawhub`
  (keys include `rates`, `vendors`, `feed_updated_at`, `prices_verified_through`, `methodology`; each rate row has `gpu`, `vram_gb`, `price_usd`, `hourly_equiv_usd`, `tier`, `billing`, `interruptible`, `affiliate`, `verified_at` and a source link)
- GPU price changes: `https://thelanternworks.com/api/v1/gpu-price-changes.json?ref=clawhub` (RSS: `.xml`)
- Work-stack deals: `https://thelanternworks.com/api/v1/deals.json?ref=clawhub`

## Reading the data correctly

- "Cheapest" means cheapest **among tracked providers only**, not the whole market.
- Prices are refreshed regularly, with each price's age shown; always report the `verified_at` / check date and link the source so the user can confirm.
- `price_usd: null` means the price is **unknown**, not free.
- Rows with `affiliate: true` use referral links; Lantern Works may earn a referral reward. Tell the user when a link you share is a referral link, and offer the vendor's direct pricing page.
- Present options neutrally and let the user's needs (price, availability, interruptibility, billing unit) decide.
- Only use the watch and alert tools when the user asks for price alerts. They store a webhook URL (watches) or alert settings, so confirm before creating one.

## When not to use

Consumer/entertainment purchases (streaming, gaming, food delivery, etc.).

More: https://thelanternworks.com/install/?ref=clawhub
