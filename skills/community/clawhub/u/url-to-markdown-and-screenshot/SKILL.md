---
name: url-to-markdown-and-screenshot
description: Capture clean Markdown, desktop/mobile screenshots, and honest site verdicts from any public URL using PageFacet MCP or REST API with hard cost_budget controls.
---

# URL to Markdown & Screenshot Skill (PageFacet)

Use this skill when an agent needs reliable clean Markdown, visual desktop (`1440x900`) / mobile (`390x844`) screenshots, metadata, or reachability verdicts for any public URL.

## Endpoint & MCP Tools

- Hosted Streamable HTTP MCP: `https://mcp.pagefacet.dev/mcp`
- REST Base URL: `https://api.pagefacet.dev`
- Auth Header: `Authorization: Bearer $PAGEFACET_API_KEY` (`pgf_` prefix)

| Task | MCP Tool | REST Endpoint | Rate (v1.2 PAYG) |
| --- | --- | --- | --- |
| Reachability & parked-domain check | `pagefacet_site_check` | `POST /v1/site/check` | `$0.50/1K` (`5 cr`) |
| Clean Markdown + links + metadata | `pagefacet_markdown` | `POST /v1/markdown` | `$0.50/1K` Reader · `$1.50/1K` Browser |
| Screenshot + Markdown + ComputedDesign | `pagefacet_screenshot` | `POST /v1/screenshot` | `$3.00/1K` single · `$5.00/1K` dual |
| Multi-page site dossier | `pagefacet_site_dossier` | `POST /v1/site/dossier` | `$16.00/1K` Basic · `$5.00/1K/page` Deep |
| Balance & limits | `pagefacet_account` | `GET /v1/account` | `$0` |

## Recommended Agent Workflow

1. **Check unknown domains cheaply first**: Call `pagefacet_site_check` (`5 cr`) to verify `verdict` (`live`, `moved`, `parked`, `blocked`, `error_page`, `unreachable`) before launching a browser capture.
2. **Always set a hard spend cap**: Pass `cost_budget` (USD, e.g. `"0.0030"`) or `max_credits` (integer, e.g. `30`). If the minimum executable cost exceeds your cap, PageFacet returns `HTTP 422 budget_exceeded` at `$0`.
3. **Reuse `$0` 24-hour public cache**: Leave `fresh: false` (default) whenever a 24-hour snapshot is sufficient; eligible cache hits cost `$0`.
4. **Use `privacy: "private"` for sensitive client URLs**: Excludes the URL from shared caching with 24-hour artifact expiration.
5. **Inspect `receipt`**: Log `receipt.charged_usd`, `receipt.cache_hit`, and `receipt.stop_reason` to track spend accurately. All business failures bill `$0`.
