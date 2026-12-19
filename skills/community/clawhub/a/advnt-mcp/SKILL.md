---
name: advnt-farm
description: Inspect TikTok, Instagram, X, and YouTube performance, check publishing queues, edit product profiles, and run warmup or publishing flows on physical iPhones via Advnt Farm's MCP server and REST API.
---

# Advnt Farm

Connect to the remote Streamable HTTP MCP server at `https://advnt.co/api/mcp` using header `Authorization: Bearer advnt_YOUR_API_KEY`.

Create an organization API key in your Advnt Farm dashboard (`Organization Settings -> API`). Every tool call is scoped to that organization.

## Read tools

- `list_accounts`: list managed accounts with synced/generated post counts and aggregate performance
- `get_account_strategy_context`: read an account's audience, product profile, CTA, language, creator voice, and synced-data readiness
- `extract_product_profile`: draft a product profile from a public HTTP(S) URL or pasted description without saving
- `analyze_performance`: compare phone-read platform metrics (completion rate, watch time, drop-off slide, search queries, comment words) across cohorts
- `get_publishing_queue`: inspect queued posts, phone readiness and blockers, active jobs, and recent publishes
- `list_flows`: list supported phone flows, parameters, 30-day run history, and phone readiness
- `get_phone_task_status`: check status, timing, and errors for a background phone task by job ID

## Write tools (act immediately on real phones; confirm before calling)

- `save_product_profile`: replace an account's product profile immediately
- `run_flow`: start a phone flow (`warmup`, `publish_post`, `open_profile`, `comment_latest`, `engage_post`, `engage_user`, `quote_post` on X, `custom`, `scout_feed`, or `collect_post_metrics`). Calling `publish_post` with `allowPost: true` publishes for real.
- `cancel_phone_task`: cancel an active phone task and any open command batch immediately

## REST API publishing

To publish finished media directly or add items to auto-post folders, use the REST API at `https://advnt.co/api/v1` (`POST /api/v1/posts`, `POST /api/v1/content`, `POST /api/v1/folder-posts`).

Full documentation: `https://advnt.co/docs/mcp` and `https://advnt.co/docs/api`.
