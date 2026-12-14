---
name: sprites-ads
description: "Run paid ads from your agent with Sprites: analyze performance, research competitors and keywords, and propose approved changes across Google, Meta, LinkedIn, TikTok, Reddit, Microsoft and Apple Ads, GA4, Search Console and Shopify, through the hosted Sprites MCP server."
homepage: https://www.sprites.ai/mcp
metadata:
  {
    "openclaw":
      {
        "emoji": "📣",
        "requires": { "bins": ["mcporter"] },
        "install":
          [
            {
              "id": "node",
              "kind": "node",
              "package": "mcporter",
              "bins": ["mcporter"],
              "label": "Install mcporter (node)",
            },
          ],
      },
  }
---

# Sprites ads

Sprites is an AI ads agent with a hosted MCP server at `https://mcp.sprites.ai/mcp` (streamable HTTP,
OAuth sign-in, no API key). Every change to an ad account is proposed as an approval and only runs after
the user approves it.

## Connect once

- `mcporter config add sprites https://mcp.sprites.ai/mcp`
- `mcporter auth sprites` opens the Sprites sign-in in the browser. The user connects their ad accounts
  inside Sprites (https://www.sprites.ai); the skill never handles platform tokens.
- `mcporter list sprites --schema` shows the live tool list.

## Pick the tool

| Ask | Tool |
|---|---|
| Performance, spend, ROAS, a drop, period comparisons | `sprites.analyze` |
| Competitor ads, keywords, audiences, AI visibility | `sprites.research` |
| Audit, wasted spend, scale winners, move budget | `sprites.optimize` |
| One named edit: budget, pause, keywords, negatives, targeting | `sprites.change` |
| New campaign, ad set, audience, A/B test | `sprites.launch` |
| Ad copy and creative concepts | `sprites.create_creative` |
| Recurring briefs, monitors, alerts | `sprites.schedule_task` |
| Which channels are connected, credits left | `sprites.account_status` |
| Switch business | `sprites.choose_business` |
| Anything else | `sprites.run_task` |

Task tools take `goal` (the user's request in their words), `title`, `channel` and `today`. `channel` is one of
`google_ads`, `meta_ads`, `linkedin_ads`, `reddit_ads`, `microsoft_ads`, `tiktok_ads`, `seo_web`, `social`,
`shopify`, `gbp`, `all` or `unknown`.

```bash
mcporter call sprites.analyze --args '{"goal":"Why did Meta CPA rise last week?","title":"Meta CPA check","channel":"meta_ads","today":"2026-12-11"}' --output json
```

## Approvals and long tasks

- Write tools return a pending change with a gate id. Show the user what will change, and only after they
  confirm call `sprites.approve_change` with that gate id. Never approve on the user's behalf.
- Long tasks return a run id: poll `sprites.task_status` with it; `sprites.cancel_task` stops one.

Docs and setup for every client: https://www.sprites.ai/mcp · Source: https://github.com/sprites-ai/ads-mcp-servers
