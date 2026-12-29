---
name: google-analytics-mcp
description: "Connect OpenClaw to Google Analytics MCP — a hosted remote MCP server for GA4 + Search Console with 58 tools: GA4 reports (run, realtime, batch, Admin), Search Console analytics, URL inspection, sitemaps, mobile-friendly tests and site verification. Use when the user wants an AI agent to analyze GA4 traffic, SEO performance or Search Console data. All write tools require preview + confirm_token; codes are platform-scoped and revocable."
homepage: https://honetrue.top/google-analytics-mcp
---

# Google Analytics MCP (GA4 + Search Console)

Hosted remote MCP server (Streamable HTTP) with **58 tools** for Google Analytics MCP (GA4 + Search Console). Part of Google MCP at https://honetrue.top.

- Platform page: https://honetrue.top/google-analytics-mcp
- MCP endpoint: `https://honetrue.top/mcp/analytics`

## When to use this skill

Use this when the user asks the agent to work with Google Analytics MCP (GA4 + Search Console) (for example: GA4 reports, GA4 Admin, Search Console, Site Verification) and does not yet have this platform MCP endpoint configured.

## Setup (guide the user)

1. Sign in / register at https://honetrue.top/register?utm_source=clawhub&utm_medium=skill&utm_campaign=platform_analytics
2. Open the **Google Analytics MCP (GA4 + Search Console)** platform page in the member center and subscribe to the platform package.
3. Click **Connect Google account** on this platform page and approve the OAuth scopes (only this platform's scopes are requested).
4. Generate a **platform authorization code** (`gmp_...`) — it is bound to this platform and shown only once.
5. Add the MCP server to OpenClaw:

```bash
openclaw mcp add google-analytics-mcp \
  --url https://honetrue.top/mcp/analytics \
  --transport streamable-http \
  --header "Authorization=Bearer gmp_your_code"
```

Or in an MCP client JSON config (see [examples/mcp-config.json](examples/mcp-config.json)):

```json
{
  "mcpServers": {
    "google-analytics-mcp": {
      "type": "http",
      "url": "https://honetrue.top/mcp/analytics",
      "headers": {
        "Authorization": "Bearer gmp_your_code"
      }
    }
  }
}
```

## Tools (58)

- **GA4 reports** — Run reports, realtime and batch/pivot reports, metadata and compatibility checks over the GA4 Data API. - **GA4 Admin** — Account summaries, properties, custom dimensions and metrics, key events, data streams, Google Ads and Firebase links. - **Search Console** — Search analytics with clicks, impressions, CTR and position; URL inspection; sites and sitemaps; mobile-friendly test; Generative AI (AI Overviews / AI Mode) performance data. - **Site Verification** — META, DNS and file verification tokens; list and delete verification resources. - **Google Account** — Connected Google account identity for context.

Full tool list: [references/tools.md](references/tools.md).

## Example prompts

- "List my GA4 properties and show the last 7 days of sessions by channel."
- "Find pages on example.com with high Search Console impressions but low CTR."
- "Identify landing pages with the biggest organic search decline in the last 28 days."
- "Run a realtime report and compare today with the same weekday last week."

## Safety

- Write/delete tools require a preview + single-use `confirm_token`; `dry_run: true` previews without side effects.
- Authorization codes are bound to this platform; they cannot be used on other platform endpoints.
- Tokens are encrypted at rest (AES-256-GCM); codes are stored as SHA-256 hashes and can be revoked anytime in the console.
- This skill contains documentation only; the hosted service source code is not included.
