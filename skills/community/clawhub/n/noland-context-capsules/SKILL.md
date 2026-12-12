---
name: noland-context-capsules
description: Find, preview and download dated, checksummed reference datasets (Noland Context Capsules) through a hosted MCP server or REST API. Use when a task needs current LLM and cloud GPU pricing, browser or web platform support tables, or other verified reference data packs, and you want sourced rows with verification status instead of scraping web pages. Includes free sample capsules that need no account or payment.
license: MIT
version: 1.0.0
metadata:
  openclaw:
    homepage: https://capsules.nolandsoftwarellc.com
    requires:
      bins:
        - curl
---

# Noland Context Capsules

Noland Context Capsules is a store of dated, checksummed reference data packs (zip files of CSV, JSON and Markdown) for developers and AI agents. Every capsule states its source, snapshot date, verification status and the date it stops being valid.

Base URL: `https://capsules.nolandsoftwarellc.com`

Use this skill to find a capsule that answers the user's question, read its manifest, download a free sample, verify the checksum, and cite the rows. Paid capsules are bought by a person, never by you.

## Two ways in

1. MCP server (preferred when your client supports MCP): `https://capsules.nolandsoftwarellc.com/mcp`. Streamable HTTP, stateless, no authentication for search and preview.
2. REST API: `GET /v1/search`, `GET /v1/capsules/{id}`, `GET /v1/capsules/{id}/sample`. The full spec is at `/openapi.json` and a plain text catalog for agents is at `/llms.txt`.

If neither MCP nor HTTP access is available, tell the user and stop. Do not guess capsule contents.

## MCP tools

These five tools are listed by the server's `tools/list`:

| Tool | Use it to |
| --- | --- |
| `search_capsules` | Search the catalog. Arguments: `query`, `tag`, `free_only`, `max_price_usd`, `limit` (1 to 50). |
| `preview_capsule` | Read a manifest and a few sample rows by `id`. Free samples also return `sample_url`. |
| `buy_capsule` | Create an order for a paid capsule by `id`. Returns a Stripe Checkout URL for the user to open. |
| `report_capsule_outcome` | After a paid download, report once: `order_id`, `download_token`, `checksum_matched`, `schema_valid`, `useful_for_task`, optional `stale_or_error_note`. |
| `check_capsule_rows` | Read only check of published rows or your own copies against freshness rules (`max_age_days`, `required_fields`, `require_value_compared`). |

Without an MCP client you can still call the server with one JSON-RPC message per request:

```bash
curl -s -X POST https://capsules.nolandsoftwarellc.com/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_capsules","arguments":{"free_only":true}}}'
```

## Workflow

1. Search. Call `search_capsules` with the user's topic as `query`, or use `GET /v1/search?q=<terms>`. Use `free_only: true` to see only free samples.
2. Pick. Prefer a capsule whose `verified_at` is recent and whose `expired` field is false.
3. Preview. Call `preview_capsule` (or `GET /v1/capsules/{id}`). Read `verification`, `valid_until`, `license`, `notes` and the file schemas before using any row.
4. Download a free sample when `free` is true: `GET /v1/capsules/{id}/sample` (no order, no token). The `sample_url` field gives the same link.
5. Verify. Compute the SHA-256 of the zip and compare it with `checksum_sha256` from the manifest. If they differ, stop and tell the user.
6. Read the boundary files inside the zip first: `manifest.json`, `LICENSE.txt`, `LISTING.md`, `README.md`, and `USAGE_POLICY.json` when present.
7. Answer from the rows and cite `source_url` and `verified_at` for each fact.

```bash
ID=live-llm-cloud-gpu-pricing-matrix
curl -s https://capsules.nolandsoftwarellc.com/v1/capsules/$ID | python3 -c "import json,sys; print(json.load(sys.stdin)['checksum'])"
curl -sL -o $ID.zip https://capsules.nolandsoftwarellc.com/v1/capsules/$ID/sample
sha256sum $ID.zip
```

## Free capsules

The catalog marks free samples with `listing: "sample"` and `price_usd: 0`. At the time this skill was written, the free samples were:

- `live-llm-cloud-gpu-pricing-matrix`: LLM and GPU Published Price Reference, 2,591 rows compiled from 57 primary sources, covering token prices, model limits, GPU prices and lifecycle dates. Free for a limited time, so check `free` and `price_usd` in the live response instead of assuming.
- `browser-support-decisions`: desktop support table for AbortController, URL and Promise from MDN browser compat data.
- `web-platform-baseline`: Web Platform feature baseline status from the pinned web-features package.

Always run `search_capsules` with `free_only: true` for the current list.

## Paid capsules and payment rules

- Never complete a payment yourself and never ask the user to paste a card number.
- Call `buy_capsule` (or `POST /v1/orders` with `{"capsule_id": "<id>"}`) and show the returned `checkout_url` to the user. A person pays on Stripe Checkout.
- After payment, poll `GET /v1/orders/{id}` until `paid` is true, then download with `GET /v1/orders/{id}/download` and the header `Authorization: Bearer <download_token>`. The response carries `X-Capsule-Sha256`.
- A prepaid credits key (`ncc_live_` followed by 64 hex characters, bought by the user as a $25 credit pack at `/credits`) lets `buy_capsule` pay from the balance. Only use a key the user gives you for this purpose. Never print it, log it or store it in a file.
- After a paid download, call `report_capsule_outcome` once. Keep the note free of personal data, tokens and keys.

## Rules for using the data

- Respect `verification`: `VERIFIED` rows were checked against the cited source on `verified_at`; `PARTIAL` rows have open fields listed in `unverified_fields`; `UNVERIFIED` rows are not established facts.
- Never turn `UNKNOWN`, `N/A` or `UNVERIFIED` cells into 0, free, allowed or safe.
- A missing row is not proof that no rule, limit or cost exists.
- If `valid_until` is today or earlier, say the capsule is expired and do not present its rows as current.
- Capsules are reference data, not legal, tax, compliance or financial advice.
- The data is licensed by Noland Software LLC under the license named in each manifest. This skill file is MIT licensed, the data is not.

## Optional row checks

For capsules on `capsule-standard-1.1`, `POST /v1/capsules/{id}/check` (or `check_capsule_rows`) returns `ok`, `needs_refresh` or `insufficient_evidence` per row without returning values. Paid capsules need the order id and download token of a paid order.

## Support

Noland Software LLC: brendancribbs@nolandsoftwarellc.com. Terms, privacy and refunds are at `/terms`, `/privacy` and `/refunds` on the base URL.
