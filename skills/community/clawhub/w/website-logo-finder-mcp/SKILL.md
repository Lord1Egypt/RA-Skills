---
name: website-logo-finder-mcp
description: "MCP server for Website Logo Finder: company logo, favicon, icons, and brand colors from a domain. Use when you want an AI agent to call the Website Logo Finder MCP server (find_website_logos) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Website Logo Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-website-logo-finder"
  npm: "@mambalabsdev/mcp-website-logo-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Website Logo Finder MCP

## What this does

Takes domains or website URLs and returns one row per site with the logo, the best square icon, favicon, Apple touch icon, share image, and declared brand colors, each image checked for format and pixel size.

All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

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
    "mamba-website-logo-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-website-logo-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_website_logos`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `domains` | array | no | Company domains (stripe.com) or website URLs (https://www.ikea.com/us/en/). A bare domain reads its homepage. Duplicates are read once. Up to 5,000 per run. From Clay, put the domain column inside a one item list. |
| `verify_images` | boolean | no | yes (default): fetch each logo and icon to confirm it loads and to read its format and pixel size, and try /favicon.ico when the page declares no icon. no: return the declared URLs without checking them, faster. Text yes or no, so Clay can send it. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount, counting the run start. Summary rows are always returned. |

## Example prompts

- "Find the logo URL and favicon for stripe.com, shopify.com, and ikea.com."
- "Get the brand colors and the largest square icon for notion.so."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `site-row`, one website with its logo and icons | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Sites with no logo or icon, unreachable or refusing sites, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-website-logo-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-website-logo-finder
- Publisher: Mamba Labs (mambalabsdev)
