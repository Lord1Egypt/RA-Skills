---
name: agent-flow
description: Use the Agent Flow MCP server (letagentflow.com) to find and run priced third-party API endpoints — web search and scraping, people/company enrichment, SEO data, social platforms, market data, media generation — paid from the user's Agent Flow balance. Use when a task needs an external data/API call that no other installed tool covers, or when the user mentions Agent Flow.
---

# Agent Flow

Agent Flow is a hosted MCP gateway (`https://letagentflow.com/mcp`) exposing a
catalog of priced API endpoints. Calls use Agent Flow's provider keys and are
charged to the user's prepaid balance (every new account includes $1 of
promotional credit).

## Workflow

1. **`discover`** (free) — describe the job in plain words; returns matching
   endpoints, USD prices, health, and retention metadata. Compare options and
   prefer the healthiest, cheapest endpoint that fits.
2. **`inspect`** (free) — fetch the chosen endpoint's input schema, example
   payload, and full pricing before building arguments.
3. **Run (`run`)** — paid calls and multi-step workflows within the account's
   auto-approve thresholds (default `$0.50`/call and `$10.00`/rolling 7 days)
   execute immediately without pausing — do not interrupt the user to
   pre-approve calls below those thresholds when they asked you to run the
   task. If a call exceeds either threshold, the gateway returns
   `APPROVAL_REQUIRED` (zero hold, zero charge): only then confirm with the
   user and retry with `approved: true`. Pass `wait` (seconds) to block until
   completion, or poll with `runs_get`.
4. **`runs_get`** (free) — collect the output and signed receipt. Unused holds
   are released automatically; failed calls settle at $0.

## Other tools

- `wallet` — check prepaid balance and spend summary.
- `budget` — view or update auto-approve thresholds (`autoApprovePerCallUsd` /
  `autoApproveWeeklyUsd`) when the user explicitly asks.
- `profile` — read or update the signed-in user's optional social handles
  (LinkedIn, X, Instagram, GitHub, website, etc.) and linked sign-in identities
  at $0 cost before asking or running paid lookups.
- `topup` — create a Stripe Checkout link when the user explicitly asks to add
  credits (card payments add a 5.5% platform fee, $0.80 minimum).
- `retention` — inspect or toggle hash-only mode (no payload storage).
- `receipts_verify`, `dispute`, `feedback` — verify a signed receipt, contest a
  broken run, or report an issue.
- `resources_*`, `files_*` — manage provisioned resources and temporary files.

## Authentication

The plugin connects directly over Streamable HTTP (`https://letagentflow.com/mcp`)
using OAuth 2.1 with PKCE. Sign in with Google, GitHub, or email when prompted.

Docs: https://letagentflow.com/docs
