---
name: geonode-overview
description: Explain what Geonode is and what the user can do with it. Use when the user asks what Geonode can do, how it works, how to get started, or about access, the free plan or limits.
metadata:
  openclaw:
    homepage: https://docs.geonode.com/docs/scraper-api/guides/mcp/15_openclaw
---

# What Geonode does

Answer from the user's side: what they can get done, in plain words. Don't list tool parameters.

Geonode is a web data service. It searches the web, turns pages into clean Markdown or HTML, maps and crawls whole sites, and runs long lists of URLs as background jobs. A page can be fetched as it looks from a chosen country, and JavaScript-heavy pages can be rendered in a browser first.

What to use for what:
- Find pages: `search`.
- Read one page: `extract`.
- See what a site contains before scraping it: `map`.
- Collect a site by following links: `crawl`.
- Process a list of URLs the user already has: `batch`.
- Long work runs in the background; follow it with `job`, `batch_status`, `crawl_status`, `search_job` or `map_job`. `statistics` shows usage.

How access works:
- Connect the Geonode MCP server (https://mcp.geonode.com/mcp) with a Geonode API key, or sign in with a Geonode account where the client supports it. Either gives every tool under the account's plan.

- Sign-in connections have a monthly request cap set on the consent screen. When it is used up, calls fail with PAYMENT_REQUIRED (HTTP 402) until the user raises the cap in the Geonode dashboard (Settings > Connected apps) or the month resets on the 1st (UTC).

- Without either, only `extract` runs, with tight limits.

- Get a key: Try Geonode for free at https://geonode.com

End with one concrete first step, such as extracting a page the user cares about.

Page URLs and search terms are sent to Geonode to fetch the pages; do not pass URLs that contain tokens or private data.
