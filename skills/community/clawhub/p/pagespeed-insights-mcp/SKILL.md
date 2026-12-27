---
name: pagespeed-insights-mcp
description: "Connect OpenClaw to PageSpeed Insights MCP — a hosted remote MCP server with 6 tools for PageSpeed Insights / Lighthouse audits: performance scores, Core Web Vitals (LCP, INP, CLS, FCP, TTFB, TBT), optimization opportunities, failed SEO/accessibility audits and mobile vs desktop comparison for any public URL. No Google OAuth needed. Use when the user wants an AI agent to audit web performance or Core Web Vitals."
homepage: https://honetrue.top/pagespeed-insights-mcp
---

# PageSpeed Insights MCP

Hosted remote MCP server (Streamable HTTP) with **6 tools** for PageSpeed Insights MCP. Part of Google MCP at https://honetrue.top.

- Platform page: https://honetrue.top/pagespeed-insights-mcp
- MCP endpoint: `https://honetrue.top/mcp/pagespeed`

## When to use this skill

Use this when the user asks the agent to work with PageSpeed Insights MCP (for example: URL audit, Core Web Vitals, Optimization opportunities, Failed audits) and does not yet have this platform MCP endpoint configured.

## Setup (guide the user)

1. Sign in / register at https://honetrue.top/register?utm_source=clawhub&utm_medium=skill&utm_campaign=platform_pagespeed
2. Open the **PageSpeed Insights MCP** platform page in the member center and subscribe to the platform package.
3. No Google authorization is needed for this package — it uses the server-side PageSpeed API key.
4. Generate a **platform authorization code** (`gmp_...`) — it is bound to this platform and shown only once.
5. Add the MCP server to OpenClaw:

```bash
openclaw mcp add pagespeed-insights-mcp \
  --url https://honetrue.top/mcp/pagespeed \
  --transport streamable-http \
  --header "Authorization=Bearer gmp_your_code"
```

Or in an MCP client JSON config (see [examples/mcp-config.json](examples/mcp-config.json)):

```json
{
  "mcpServers": {
    "pagespeed-insights-mcp": {
      "type": "http",
      "url": "https://honetrue.top/mcp/pagespeed",
      "headers": {
        "Authorization": "Bearer gmp_your_code"
      }
    }
  }
}
```

## Tools (6)

- **URL audit** — Run PageSpeed Insights (mobile/desktop) and get Lighthouse category scores, lab metrics, field data and warnings. - **Core Web Vitals** — LCP, INP, CLS, FCP, TTFB and TBT from lab and real-user data. - **Optimization opportunities** — Opportunities sorted by estimated savings: unused JS/CSS, images, render blocking and more. - **Failed audits** — Failed Lighthouse audits grouped by performance, SEO, accessibility and best practices. - **Desktop vs mobile** — Compare strategies side by side.

Full tool list: [references/tools.md](references/tools.md).

## Example prompts

- "Analyze https://example.com mobile performance and list the top 10 opportunities."
- "Compare mobile and desktop Core Web Vitals for example.com."
- "Check SEO audit failures for example.com."
- "Show LCP and CLS field data for my product page."

## Safety

- Write/delete tools require a preview + single-use `confirm_token`; `dry_run: true` previews without side effects.
- Authorization codes are bound to this platform; they cannot be used on other platform endpoints.
- Tokens are encrypted at rest (AES-256-GCM); codes are stored as SHA-256 hashes and can be revoked anytime in the console.
- This skill contains documentation only; the hosted service source code is not included.
