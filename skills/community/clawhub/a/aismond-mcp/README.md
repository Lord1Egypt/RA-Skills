# AISMOND Exposure Management MCP Skill

Reusable `agentskills.io`-compatible skill for connecting AI agents to AISMOND's stateless Streamable HTTP MCP server (`https://api.aismond.com/api/mcp`).

[![AISMOND MCP connector](https://glama.ai/mcp/connectors/com.aismond/aismond-mcp/badges/score.svg)](https://glama.ai/mcp/connectors/com.aismond/aismond-mcp)

## Quick Setup

### MCP Server Config (Claude, Cursor, VS Code, OpenClaw, Hermes)

```json
{
  "mcpServers": {
    "aismond": {
      "url": "https://api.aismond.com/api/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_AISMOND_TOKEN"
      }
    }
  }
}
```

### Mint a Free 24h Sandbox Token (No Signup)

```bash
curl -sS -X POST https://api.aismond.com/api/mcp/tokens/sandbox
```

Use the returned `asmd_sbx_*` token to test `aismond_vet_app` and `aismond_check_cve_advisory` immediately (`30 req/hr`). For all 8 multi-tenant fleet tools, generate a scoped `asmd_live_*` token at https://app.aismond.com/settings.

### Install via OpenClaw (ClawHub)

```bash
openclaw skills install @mirceamitu/aismond-mcp
```

## Links

- Documentation: https://www.aismond.com/mcp
- Glama Connector: https://glama.ai/mcp/connectors/com.aismond/aismond-mcp
- Official MCP Registry: `com.aismond/aismond-mcp`
