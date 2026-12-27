---
name: google-mcp
description: "Connect OpenClaw to Google MCP — a hosted remote MCP server covering 207 Google tools across Google Ads, GA4, Search Console, YouTube, Google Tag Manager, Drive, Calendar, Sheets, Site Verification and PageSpeed Insights. Offers a full-access endpoint plus 6 scoped platform packages with dedicated endpoints and platform-scoped authorization codes (GA4 + Search Console, YouTube, Google Ads, Google Drive + Calendar + Sheets, Google Tag Manager, PageSpeed Insights). All write/delete tools require a preview plus single-use confirm_token, and the console supports one-click revoke-all and a global pause switch. Use when the user wants their AI agent to query or manage Google marketing, analytics, SEO, video, tag manager, Drive files, spreadsheets or website performance."
homepage: https://honetrue.top
---

# Google MCP

Google MCP is a hosted remote MCP server (Streamable HTTP). You can connect either to the full-access endpoint (**207 tools**) with one authorization code, or to a **platform package endpoint** that only exposes the tools of one Google platform (plus the Google Account tool) to keep agent context small.

## Platform packages

| Package | Endpoint | Tools | Landing page |
|---|---|---|---|
| GA4 + Search Console + Site Verification | `https://honetrue.top/mcp/analytics` | 58 | https://honetrue.top/google-analytics-mcp |
| YouTube | `https://honetrue.top/mcp/youtube` | 43 | https://honetrue.top/youtube-mcp |
| Google Ads | `https://honetrue.top/mcp/google-ads` | 25 | https://honetrue.top/google-ads-mcp |
| Google Drive + Calendar + Sheets | `https://honetrue.top/mcp/google-drive` | 37 | https://honetrue.top/google-drive-mcp |
| Google Tag Manager | `https://honetrue.top/mcp/tag-manager` | 43 | https://honetrue.top/google-tag-manager-mcp |
| PageSpeed Insights | `https://honetrue.top/mcp/pagespeed` | 6 | https://honetrue.top/pagespeed-insights-mcp |
| Full access (all platforms) | `https://honetrue.top/mcp` | 207 | https://honetrue.top |

Platform authorization codes are bound to a package: a code generated on one platform page can only call that platform endpoint (`code_package_mismatch` otherwise), and a platform endpoint rejects full-access codes. Each platform has its own Google authorization (each requests only the scopes it needs) and its own encrypted token record. PageSpeed Insights needs no user Google authorization.

## Tool groups (full-access endpoint, 207 tools)

- **Google Ads (24)** — GAQL queries, campaigns, budgets, ads, keywords, negatives, geo targeting, keyword planning, conversion uploads
- **Google Analytics 4 (40)** — runReport, realtime, batch reports, metadata, Admin API (properties, dimensions, key events, data streams, links)
- **Search Console (12)** — search analytics, URL inspection, sitemaps, sites, mobile-friendly test, Generative AI (AI Overviews / AI Mode) data
- **YouTube (42)** — video upload/manage, captions, comments, playlists, thumbnails, search, YouTube Analytics
- **Google Tag Manager (42)** — accounts, containers, workspaces, tags, triggers, variables, versions, publish/rollback/preview
- **Google Drive (18)**, **Google Calendar (9)**, **Google Sheets (9)**, **Site Verification (5)**
- **PageSpeed Insights (5)** — URL audit (mobile/desktop), Core Web Vitals, opportunities, failed audits, strategy comparison
- **Google Account (1)**

Full tool list and package mapping: see [references/tools.md](references/tools.md).

## When to use this skill

Use this skill when the user asks the agent to work with any Google platform above (Google Ads, GA4, Search Console, YouTube, Tag Manager, Drive, Calendar, Sheets, PageSpeed Insights) and does not yet have the relevant Google MCP endpoint connected. If the user only needs one platform, recommend the matching platform package endpoint to reduce context size.

## Setup (guide the user)

### Option A — full access

1. **Create an account** at https://honetrue.top/register?utm_source=clawhub&utm_medium=skill
   - 7-day full-featured free trial; paid plans are available after the trial.
2. In the member center, click **Connect Google account** and approve the OAuth scopes.
3. **Generate an authorization code** (`gmp_...`) and copy it (shown only once).
4. Add the MCP server to OpenClaw:

```bash
openclaw mcp add google-mcp \
  --url https://honetrue.top/mcp \
  --transport streamable-http \
  --header "Authorization=Bearer gmp_your_code"
```

### Option B — platform package (example: GA4 + Search Console)

1. Create an account and open the platform page (e.g. https://honetrue.top/google-analytics-mcp) from the member center.
2. Subscribe to that platform package.
3. Authorize Google on that platform page (only that platform's scopes are requested; PageSpeed Insights needs no Google authorization).
4. **Generate a platform authorization code** (`gmp_...`) and copy it (shown only once).
5. Add the platform endpoint to OpenClaw:

```bash
openclaw mcp add google-mcp-analytics \
  --url https://honetrue.top/mcp/analytics \
  --transport streamable-http \
  --header "Authorization=Bearer gmp_your_platform_code"
```

Or in an MCP client JSON config (see [examples/mcp-config.json](examples/mcp-config.json)):

```json
{
  "mcpServers": {
    "google-mcp-analytics": {
      "type": "http",
      "url": "https://honetrue.top/mcp/analytics",
      "headers": { "Authorization": "Bearer gmp_your_platform_code" }
    }
  }
}
```

Claude Desktop uses the `mcp-remote` stdio bridge: `npx -y mcp-remote https://honetrue.top/mcp/analytics --header "Authorization: Bearer gmp_your_platform_code"`.

Never ask the user to paste their `gmp_...` code into public chats or commit it to a repository.

## Mutation safety

Every write/delete tool requires two-step confirmation:

1. Call the tool without `confirm_token` (or with `dry_run: true`) to get a preview and a single-use `confirm_token`.
2. Re-call the same tool with the same arguments plus `confirm_token` to execute.

`confirm_token` is bound to the tool, account and argument hash, expires after 10 minutes and can only be used once. Read-only tools run directly. Members can use "one-click revoke all authorizations" in the member center; admins can use the global MCP pause switch in the admin console.

## After connecting

Tools appear with prefixes `google_ads_*`, `ga4_*`, `gsc_*`, `youtube_*`, `gtm_*`, `drive_*`, `calendar_*`, `sheets_*`, `siteverification_*`, `pagespeed_*` and `google_account_profile`.

Example requests:

- "List my GA4 properties and show the last 7 days of sessions by channel."
- "Find Search Console queries with high impressions and low CTR."
- "Create a Google Ads keyword plan for 'custom table bases' in the US."
- "Read `Sheet1!A1:D20` from spreadsheet `<id>` and append a summary row."
- "Upload this video to YouTube with title and description."
- "Analyze https://example.com mobile performance and list the top 10 opportunities."

## Real-world prompts

- "Pull the last 28 days of Search Console data for example.com, find pages with high impressions and CTR below 2%, cross-check GA4 landing pages and give me 5 prioritized fixes."
- "Compare GA4 last 7 days vs previous 7 days by channel and landing page; explain the biggest drop."
- "Find Google Ads search terms with clicks > 20 and zero conversions in the last 14 days; suggest negative keywords and pause the worst ad groups."
- "Generate Google Ads keyword ideas for 'custom table bases' in the US with search volume, competition and suggested bids."
- "Upload product-demo.mp4 to YouTube, set title/description/thumbnail, and reply to unanswered comments."
- "Read Sheet1!A1:F50 from spreadsheet <id>, write analysis into column H, append a weekly summary row."
- "Compare mobile and desktop Core Web Vitals for example.com and list the top optimization opportunities."

## Limits & notes

- Rate limit: 180 requests/minute and 3000 requests/day per authorization code.
- Changing to a different Google account revokes previous authorization codes (subscription unaffected); re-authorizing the same Google account keeps codes valid.
- Platform codes and platform Google authorizations are independent per platform; disconnect one platform without affecting the others.
- Docs: https://honetrue.top/?utm_source=clawhub&utm_medium=skill
- Support: support@honetrue.top
- Google MCP is not affiliated with Google LLC. Google, Google Ads, Google Analytics, Search Console, YouTube, Google Tag Manager, Google Drive, Google Calendar, Google Sheets and PageSpeed Insights are trademarks of Google LLC.
