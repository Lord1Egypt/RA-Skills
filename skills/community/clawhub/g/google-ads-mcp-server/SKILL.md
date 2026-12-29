---
name: google-ads-mcp
description: "Connect OpenClaw to Google Ads MCP — a hosted remote MCP server with 25 tools for GAQL queries, campaigns, budgets, ad groups, responsive search ads, keywords, negatives, geo targets, keyword ideas/forecasts and conversion uploads. Use when the user wants an AI agent to analyze Google Ads performance, adjust campaigns or run keyword research. All write tools require preview + confirm_token; codes are platform-scoped and revocable."
homepage: https://honetrue.top/google-ads-mcp
---

# Google Ads MCP

Hosted remote MCP server (Streamable HTTP) with **25 tools** for Google Ads MCP. Part of Google MCP at https://honetrue.top.

- Platform page: https://honetrue.top/google-ads-mcp
- MCP endpoint: `https://honetrue.top/mcp/google-ads`

## When to use this skill

Use this when the user asks the agent to work with Google Ads MCP (for example: GAQL queries, Campaign operations, Keyword planning, Conversions) and does not yet have this platform MCP endpoint configured.

## Setup (guide the user)

1. Sign in / register at https://honetrue.top/register?utm_source=clawhub&utm_medium=skill&utm_campaign=platform_google-ads
2. Open the **Google Ads MCP** platform page in the member center and subscribe to the platform package.
3. Click **Connect Google account** on this platform page and approve the OAuth scopes (only this platform's scopes are requested).
4. Generate a **platform authorization code** (`gmp_...`) — it is bound to this platform and shown only once.
5. Add the MCP server to OpenClaw:

```bash
openclaw mcp add google-ads-mcp \
  --url https://honetrue.top/mcp/google-ads \
  --transport streamable-http \
  --header "Authorization=Bearer gmp_your_code"
```

Or in an MCP client JSON config (see [examples/mcp-config.json](examples/mcp-config.json)):

```json
{
  "mcpServers": {
    "google-ads-mcp": {
      "type": "http",
      "url": "https://honetrue.top/mcp/google-ads",
      "headers": {
        "Authorization": "Bearer gmp_your_code"
      }
    }
  }
}
```

## Tools (25)

- **GAQL queries** — Query campaigns, ad groups, ads, budgets, keywords and metrics with GAQL; list accessible customers. - **Campaign operations** — Create and update campaigns, budgets, ad groups, responsive search ads, keywords, negatives and geo targets. - **Keyword planning** — Keyword ideas, historical metrics, forecasts and suggested bids. - **Conversions** — Upload click, call and offline conversions, and conversion adjustments. - **Generic mutate** — Low-level mutate access with dry-run + confirm_token safety.

Full tool list: [references/tools.md](references/tools.md).

## Example prompts

- "Show campaigns with spend above 500 in the last 14 days and zero conversions."
- "Generate US keyword ideas and bids for custom table bases."
- "Pause the three worst ad groups and suggest negative keywords."
- "Upload offline conversions from yesterday's CRM export."

## Safety

- Write/delete tools require a preview + single-use `confirm_token`; `dry_run: true` previews without side effects.
- Authorization codes are bound to this platform; they cannot be used on other platform endpoints.
- Tokens are encrypted at rest (AES-256-GCM); codes are stored as SHA-256 hashes and can be revoked anytime in the console.
- This skill contains documentation only; the hosted service source code is not included.
