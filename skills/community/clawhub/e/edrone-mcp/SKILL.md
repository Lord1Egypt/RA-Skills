---
name: edrone
description: Connect to the official edrone MCP server and ask about your online store's revenue, campaigns, customers, products and orders. Use when the user wants to query or work with their edrone (marketing automation and CRM for online stores) data.
homepage: https://edrone.me
---

# edrone

edrone is a marketing automation and CRM platform for online stores. This skill connects your agent to the official edrone MCP server so you can talk to your store data: revenue and edrone's impact, newsletter and automation performance, customers and RFM segments, products, orders, onsite widgets and SMS/WhatsApp credits. Everything is scoped to the store you authorize.

## MCP server

- URL: `https://mcp.edrone.me/mcp`
- Transport: Streamable HTTP (remote)
- Authentication: OAuth 2.1 with PKCE and Dynamic Client Registration (authorization server `https://oauth.edrone.me`, scope `mcp:tools`). You sign in with your own edrone account and approve access in the edrone panel. There are no API keys to create or paste.
- Docs: https://docs.edrone.me/guides/mcp/ (tools: https://docs.edrone.me/guides/mcp/available-tools/, security: https://docs.edrone.me/guides/mcp/security-and-privacy/)
- Official MCP Registry name: `me.edrone/edrone-mcp`

## Setup

Add the server to your MCP client configuration:

```json
{
  "mcpServers": {
    "edrone": {
      "url": "https://mcp.edrone.me/mcp"
    }
  }
}
```

The first time the agent uses the server, complete the sign-in in your browser and approve the connection for the store you want to use.

## How to use it

1. Confirm the connection works: call `get_dashboard_top_kpis` for the last 30 full days (dates as `YYYY-MM-DD`, both ends inclusive) and summarize the result in a few lines.
2. Answer the user's question with the edrone tools. Typical areas: campaigns (newsletters and automations), revenue by channel and edrone's impact, subscribers growth and RFM segments, bestselling products, orders, onsite widgets, SMS/WhatsApp credits and billing.
3. For "how does edrone work" questions use `search_help_center`, then `get_help_center_article`.

## Rules

- The store comes from the signed-in edrone account. Never ask the user for a store id, tracker id or API key.
- Report only numbers returned by the tools. If a value is missing, say so.
- Some tools can change data in the account (for example creating newsletters). Only use them when the user explicitly asks, and confirm the details with the user before anything is created or sent.
- If a tool reports missing or expired authorization, ask the user to reconnect edrone and sign in again. If a tool returns an error, quote it and stop after one retry.

## Support

Help Center: https://help.edrone.me/en/ · Privacy: https://edrone.me/privacy-policy/ · Terms: https://edrone.me/terms/
