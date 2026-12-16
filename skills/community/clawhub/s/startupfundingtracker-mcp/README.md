# startupfundingtracker-mcp

Official Model Context Protocol (MCP) server for [Startup Funding Tracker](https://startupfundingtracker.com/mcp) — query live US SEC Form D startup funding rounds, company websites, LinkedIn pages, and executive profiles directly from Claude Code, Cursor, Antigravity, or any MCP-compatible client.

- **MCP Documentation & Setup**: [startupfundingtracker.com/mcp](https://startupfundingtracker.com/mcp)
- **REST API Documentation**: [startupfundingtracker.com/docs/api](https://startupfundingtracker.com/docs/api)

## Get a Free API Key

Create a free verified account and generate your API key at [startupfundingtracker.com/account/api](https://startupfundingtracker.com/account/api) (100 calls/month free; 3,000/month on Pro; 10,000/month on Max).

## Option 1: Remote Streamable HTTP (No Install)

### Claude Code
```bash
claude mcp add --transport http startupfundingtracker \
  https://startupfundingtracker.com/api/mcp \
  --header "Authorization: Bearer sft_live_YOUR_KEY"
```

### Cursor / Antigravity (`mcp.json`)
```json
{
  "mcpServers": {
    "startupfundingtracker": {
      "type": "streamableHttp",
      "url": "https://startupfundingtracker.com/api/mcp",
      "headers": {
        "Authorization": "Bearer sft_live_YOUR_KEY"
      }
    }
  }
}
```

## Option 2: Local stdio via `npx`

For local MCP clients that use `stdio`:
```json
{
  "mcpServers": {
    "startupfundingtracker": {
      "command": "npx",
      "args": ["-y", "startupfundingtracker-mcp"],
      "env": {
        "SFT_API_KEY": "sft_live_YOUR_KEY"
      }
    }
  }
}
```

## Available Tools

| Tool | Description |
|---|---|
| `search_funded_companies` | Filter US Form D funded companies by keyword, industry, sub-industry, state, amount, and date range |
| `get_company_profile` | Full company record: Form D offerings, research summary, website, LinkedIn, and leadership team |
| `search_startup_people` | Search founders, executives, and directors by name, company, industry, state, or role |
| `get_person_profile` | Full person profile with LinkedIn URL, Form D roles, work experience, and board seats |
| `get_daily_filings` | New SEC Form D filings for any date (`YYYY-MM-DD`) or the latest trading day |

## Example Prompts

- *"Find AI startups in California that raised at least $2M in Form D filings this month, with their websites and LinkedIn pages."*
- *"Show me today's latest SEC Form D funding filings."*
- *"Look up the founders and executive work history for `ansa-biotechnologies`."*

## License

MIT
