---
name: linkedin-company-presence-mapper-mcp
description: "MCP server for the Mamba Labs LinkedIn Company Page Mapper actor on Apify. Free. Resolve a company domain to its verified LinkedIn page, with name and tagline, and a follower count on some companies. No firmographics. No request to LinkedIn. Use when you want an AI agent to call the Linkedin Company Presence Mapper MCP server (map_linkedin_company_presence) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Linkedin Company Presence Mapper MCP"
  source: "https://github.com/mambalabsdev/mcp-linkedin-company-presence-mapper"
  npm: "@mambalabsdev/mcp-linkedin-company-presence-mapper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Linkedin Company Presence Mapper MCP

## What this does

Free to run apart from Apify's start fee. Resolve a company domain to its LinkedIn company page, verified against the company's own site, and return the page name and tagline, plus a follower count when public search results show one (2 of 6 test domains on 2026-10-12). No request is sent to LinkedIn: the page comes from the company homepage (structured data or a link) or from a search result whose name matches the name the company site declares or the company_name you pass. A page that cannot be verified is not returned; the row says why in linkedin_verification. The follower count is the search engine's copy and can lag the live page. Industry, size band, headquarters, founded year, specialties and website are no longer returned. Read only; requires an APIFY_TOKEN and consumes Apify credits per call.

### What changed in 1.2.1

The actor is free: its three paid events were removed on 2026-10-12. The text now states the measured rates: a verified page on most companies, a follower count on some, no firmographics.

### What changed in 1.2.0

The actor stopped fetching linkedin.com on 2026-10-12. These fields came only from the LinkedIn page and are gone: `linkedin_followers_exact`, `linkedin_industry`, `linkedin_company_size`, `linkedin_headquarters`, `linkedin_founded_year`, `linkedin_specialties`, `linkedin_website`. The `includeFirmographics` input is gone; `minConfidenceScore` is new. New output fields: `linkedin_confidence_score`, `linkedin_verification`.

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
    "mamba-linkedin-company-presence-mapper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-linkedin-company-presence-mapper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `map_linkedin_company_presence`.

## Inputs

Tool: `map_linkedin_company_presence`

| Input | Type | Meaning |
|---|---|---|
| `company_domain` | string | Bare company domain, for example shopify.com. Supply this or a handle. |
| `company_name` | string | Optional. A page whose name is identical to it verifies (score 80). |
| `handle` | string | Optional. The company slug from linkedin.com/company/<slug>. Skips discovery; returned as given. |
| `includeFollowerCounts` | boolean | Default true. Reads the follower count, page name and description from the search result. False returns the URL only. |
| `skipCache` | boolean | Default false. True forces a fresh lookup. |
| `minConfidenceScore` | integer | Default 70. A page scoring under it is not returned. |

## Example prompts

- "What is the LinkedIn company page for gitlab.com, and what does its tagline say?"
- "Find the LinkedIn company page for stripe.com and tell me how it was verified."
- "Find the LinkedIn pages for notion.com, figma.com and gitlab.com, with follower counts where they are available."

## Source

- Repository: https://github.com/mambalabsdev/mcp-linkedin-company-presence-mapper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-linkedin-company-presence-mapper
- Publisher: Mamba Labs (mambalabsdev)
