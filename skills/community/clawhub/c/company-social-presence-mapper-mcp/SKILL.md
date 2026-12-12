---
name: company-social-presence-mapper-mcp
description: "MCP server for the Mamba Labs Company Social Presence Mapper actor on Apify. Map a company domain to its official LinkedIn, X, Instagram, Facebook, and YouTube URLs plus follower counts, returned as flat Clay-ready JSON. Use when you want an AI agent to call the Company Social Presence Mapper (B4) MCP server (map_company_social_presence) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Company Social Presence Mapper (B4) MCP"
  source: "https://github.com/mambalabsdev/mcp-company-social-presence-mapper"
  npm: "@mambalabsdev/mcp-company-social-presence-mapper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Company Social Presence Mapper (B4) MCP

## What this does

This server gives an AI client one tool:

- `map_company_social_presence`: map a company domain to its official LinkedIn, X, Instagram, Facebook, and YouTube URLs plus follower counts. Profiles are discovered from the company's own homepage links, a web search fallback, and pattern guessing, then validated against the company. Follower counts are extracted where public.

All of the work runs on Apify. This package is a thin client that routes the tool call to the actor and hands back the result.

## Requirements

| Requirement | Needed | Used for |
| --- | --- | --- |
| Apify account and API token (`APIFY_TOKEN`) | Required | The server runs the Mamba Labs actor on Apify, billed to your own account |
| Node.js 18 or newer | Required | Starts the MCP server with `npx` |

Missing a required item? Stop and tell the user what is missing. Keys come from the environment and are never written into a file, a prompt, or the output.

## Setup

Add the server to your MCP client config:

```json
{
  "mcpServers": {
    "mamba-company-social-presence-mapper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-company-social-presence-mapper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `map_company_social_presence`.

## Inputs

`map_company_social_presence`:

- `company_domain` (string): bare company domain, e.g. stripe.com. Provide this or `company_name`.
- `company_name` (string): optional company name. Improves search accuracy and disambiguation. Provide this or `company_domain`.
- `platforms` (array): which platforms to map, any of `linkedin`, `x`, `instagram`, `facebook`, `youtube`. Defaults to all five.
- `includeFollowerCounts` (boolean): fetch profile pages to extract follower counts (default true). Set false for URLs only, which is cheaper.
- `skipCache` (boolean): force a fresh lookup and ignore the 7 day result cache.

Notes on coverage: X / Twitter returns the profile URL only; its follower count requires authentication, which this server does not use. Instagram and Facebook follower counts are best-effort and may be null when the page hides them.

## Example prompts

- "Map the social presence of stripe.com across LinkedIn, X, Instagram, Facebook, and YouTube."
- "Find the official social profiles and follower counts for gitlab.com."
- "What are Notion's LinkedIn and YouTube follower counts?"
- "Map only the LinkedIn and X profiles for twilio.com."

## Pricing

Company Social Presence Mapper is pay per event on Apify.

| Event | Price | Fires when |
| --- | ---: | --- |
| `apify-actor-start` | $0.00005 | Once per run, on start, one event per GB of memory (minimum one). Apify's start event. |
| `apify-default-dataset-item` | $0.015 (FREE tier), down to $0.0128 on GOLD and above | Once per row written to the dataset. |
| `max_charge_usd` | number | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. |

The tool starts the actor run and polls it to a finished status, so a long run is not cut off at 300 seconds. A run that does not succeed comes back as an error with its run ID and status.

## Source

- Repository: https://github.com/mambalabsdev/mcp-company-social-presence-mapper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-company-social-presence-mapper
- Publisher: Mamba Labs (mambalabsdev)
