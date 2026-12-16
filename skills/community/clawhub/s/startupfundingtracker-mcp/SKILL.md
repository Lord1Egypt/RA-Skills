---
name: startupfundingtracker
description: Query daily US startup funding rounds, SEC Form D filings, company details, and executive officers, directors, and promoters using the StartupFundingTracker MCP server and API.
---

# StartupFundingTracker

Use this skill to look up newly reported US startup funding rounds from SEC EDGAR Form D filings via [StartupFundingTracker](https://startupfundingtracker.com/).

- **Website**: [startupfundingtracker.com](https://startupfundingtracker.com/)
- **MCP Server Setup**: [startupfundingtracker.com/mcp](https://startupfundingtracker.com/mcp)
- **API Documentation**: [startupfundingtracker.com/docs/api](https://startupfundingtracker.com/docs/api)
- **Daily Form D Filings**: [startupfundingtracker.com/filings](https://startupfundingtracker.com/filings)

## Setup

Create a free verified account and generate an API key at [startupfundingtracker.com/account/api](https://startupfundingtracker.com/account/api).

### Option 1: Remote Streamable HTTP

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

### Option 2: Local stdio via `npx`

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

Works with Antigravity, Claude Code, Cursor, Codex, and OpenClaw.

## Available Tools

| Tool | Description |
|---|---|
| `search_funded_companies` | Filter US SEC Form D funded companies by keyword, industry, sub-industry, state, amount, and date range |
| `get_company_profile` | Company overview with Form D offerings, research summary, website, LinkedIn, and listed leadership |
| `search_startup_people` | Search executive officers, directors, and promoters by name, company, industry, state, or role |
| `get_person_profile` | Person profile with LinkedIn URL, Form D roles, and related company filings |
| `get_daily_filings` | New SEC Form D filings for a specific date (`YYYY-MM-DD`) or the latest business day |

## Example Use Cases

- Find US startups in California or New York that reported a Form D filing above $2M this month, along with their websites and LinkedIn pages.
- Review the latest business day's SEC Form D funding filings for CRM and lead enrichment.
- Look up the executive officers, directors, and promoters listed on a company's Form D filing.
