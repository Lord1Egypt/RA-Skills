---
name: partner-member-directory-extractor-mcp
description: "MCP server for Partner and Member Directory Extractor. Turn a vendor partner directory (PartnerPage, Shopify Partner Directory) or a trade body member list into one company row per listing with website, domain, tier, tags, and location. Runs on Apify. Cla. Use when you want an AI agent to call the Partner Member Directory Extractor MCP server (extract_directory_companies) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Partner Member Directory Extractor MCP"
  source: "https://github.com/mambalabsdev/mcp-partner-member-directory-extractor"
  npm: "@mambalabsdev/mcp-partner-member-directory-extractor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Partner Member Directory Extractor MCP

## What this does

The actor reads three directory families: directories built on PartnerPage (Clay's Solutions Partner Directory and the Zapier partner directory among them), read through PartnerPage's public listing API; the Shopify Partner Directory; and member lists that link to one profile page per member, such as a trade association directory. Each row carries `listing_name`, `company_domain`, `website`, `listing_url`, `tier`, `tags`, `location`, `rating`, `review_count`, `partner_since`, and the `listed_email` and `listed_phone` the directory publishes. robots.txt is checked before every request. A directory that builds its list in the browser returns one free row with `row_status` `unsupported`.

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
    "mamba-partner-member-directory-extractor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-partner-member-directory-extractor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `extract_directory_companies`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults. Numbers and yes or no inputs are sent as text.

| Input | Type | Description |
|---|---|---|
| `directory_url` | string | One directory page |
| `directory_urls` | array | Up to 20 directory pages |
| `max_listings` | string | Listings per directory, 1 to 5000. Default 100 |
| `max_pages` | string | Shopify and member lists: listing pages to read. Default 10 |
| `include_details` | string | PartnerPage: tags, location, and email. Default true |
| `dedupe_domains` | string | Return a repeated company once. Default true |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "List every agency in the Clay experts directory with its website and tier."
- "Pull 100 Shopify partners that do store migrations, with their rating and location."
- "Turn the IAB UK member directory into a list of company domains."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-listed`, per company row | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `apify-actor-start`, per run start (one per GB of run memory) | $0.0015 | $0.0015 | $0.0015 | $0.0015 |

Skipped repeats, and no listings, robots disallowed, blocked, unsupported, and error rows are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-partner-member-directory-extractor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-partner-member-directory-extractor
- Publisher: Mamba Labs (mambalabsdev)
