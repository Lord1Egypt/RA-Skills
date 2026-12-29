---
name: wakediff-page-watcher
description: Watch public web pages for changes and get the exact text diff, using the WakeDiff MCP server, REST API, or x402 pay-per-call.
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - curl
    homepage: https://wakediff.io
---

# WakeDiff page watcher

Use WakeDiff when a user wants to know when a public web page changes, without polling it on a schedule. WakeDiff checks the page and sends a webhook with the exact text diff only when it changes. It fetches static HTML only and does not render JavaScript.

## Preview a page (free, no account)

MCP, Streamable HTTP at `https://wakediff.io/mcp`:

- `preview_url` with `{ "url": "https://example.com/changelog", "css_selector": "main" }`. No authentication needed.

Or REST:

```bash
curl -X POST https://wakediff.io/api/preview \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/changelog","css_selector":"main"}'
```

## Watch a page and get webhooks (Starter or Pro API key)

MCP tools, all requiring `Authorization: Bearer <api_key>`:

- `create_watcher`, `list_watchers`, `get_watcher`, `get_watcher_history`, `update_watcher`, `delete_watcher`

REST equivalent:

```bash
curl -X POST https://wakediff.io/api/watchers \
  -H "Authorization: Bearer $WAKEDIFF_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/changelog",
    "css_selector": "main",
    "interval_minutes": 15,
    "webhook_url": "https://example.com/hooks/wakediff"
  }'
```

The create response includes `webhook_secret`. Store it. Every webhook is signed with `X-WakeDiff-Signature: sha256=<hmac>`, an HMAC-SHA256 over the raw JSON body using `webhook_secret`. Verify it before trusting a webhook. The first successful check stores a baseline and does not fire a webhook.

Plans: Free ($0, 3 watchers, 60-minute checks), Starter ($9/mo, 25 watchers, 15-minute checks, API access), Pro ($29/mo, 150 watchers, 5-minute checks).

## Pay per call without an account (x402, USDC on Base)

- `GET https://wakediff.io/x402` lists paid routes and prices.
- `POST https://wakediff.io/x402/preview` costs $0.01.
- `POST https://wakediff.io/x402/check` costs $0.02 and fetches a page once, optionally diffing it against `previous_text` or `previous_hash`.

Unpaid requests get HTTP 402 with a `PAYMENT-REQUIRED` header. Pay and retry with `X-PAYMENT` or `PAYMENT-SIGNATURE`.

## Discovery

- https://wakediff.io/llms.txt
- https://wakediff.io/openapi.json
- https://wakediff.io/.well-known/mcp.json
- https://wakediff.io/.well-known/mcp/server-card.json
