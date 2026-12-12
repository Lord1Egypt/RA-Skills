---
name: domain-to-linkedin-url-resolver-mcp
description: "MCP server for Domain to LinkedIn URL Resolver. Resolves a company domain or name to its LinkedIn company URL from public search results, with confidence scoring and optional firmographics from search snippets. Never requests a LinkedIn page. Runs on Apif. Use when you want an AI agent to call the Domain to LinkedIn URL Resolver MCP server (resolve_linkedin_url) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Domain to LinkedIn URL Resolver MCP"
  source: "https://github.com/mambalabsdev/mcp-domain-to-linkedin-url-resolver"
  npm: "@mambalabsdev/mcp-domain-to-linkedin-url-resolver"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Domain to LinkedIn URL Resolver MCP

## What this does

Give it a company domain or a company name and it finds the matching LinkedIn company URL in public search results (it never requests a page on LinkedIn), with a confidence of high, medium, or low so you know how much to trust it, plus the company's Facebook, Instagram, X, and YouTube links, all in one flat row. Firmographics (employee count, industry, headquarters, follower count, description) are read from search result snippets when you set `includeFirmographics` to true; they are off by default and null when off or when no snippet states them. Pass `domains` to resolve a list in one call ready for Clay, a CRM, or an AI agent workflow. All of the resolution runs on Apify. This package is a thin client that calls the actor and hands back the result.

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
    "mamba-domain-to-linkedin-url-resolver": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-domain-to-linkedin-url-resolver"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `resolve_linkedin_url`.

## Inputs

- `company_domain` (optional): the bare company domain, no `https://` and no trailing slash. Example: `stripe.com`
- `company_name` (optional): the company name.
- `domains` (optional, array): a list of bare domains resolved in one run, one row per domain.
- `batchSize` (optional, integer): how many domains from the list are resolved at once. 1 to 10. Default 2.
- `includeFirmographics` (optional, boolean): also read `employee_count_approx`, `industry`, `hq_location`, `follower_count`, and `company_description` from search result snippets. No request is sent to LinkedIn. Default false. Those fields are null when it is off or when no snippet states them. The string forms `"true"` and `"false"` are accepted too.
- `skipCache` (optional, boolean): ignore the 7 day cache and resolve again. Default false. The string forms are accepted too.

Provide at least one of `company_domain`, `company_name`, or `domains`. If a domain and a name are both given, the domain takes priority.

## Example prompts

- "Find the LinkedIn page for stripe.com."
- "What is the LinkedIn company URL for openai.com? Include the confidence score."
- "Resolve the company named Figma to its LinkedIn URL and firmographics."
- "Get the LinkedIn URL, employee count, and industry for datadoghq.com, with firmographics on."
- "Resolve the LinkedIn pages for stripe.com, notion.so, and figma.com."

## Pricing

Domain to LinkedIn URL Resolver is pay per event on Apify.

| Event | Price | Fires when |
| --- | ---: | --- |
| `apify-actor-start` | $0.00005 | Once per run, on start, one event per GB of memory (minimum one). Apify's start event. |
| `apify-default-dataset-item` | $0.006 (FREE tier), down to $0.0051 on GOLD and above | Once per row written to the dataset. |
| `max_charge_usd` | number | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. |

The tool starts the actor run and polls it to a finished status, so a long run is not cut off at 300 seconds. A run that does not succeed comes back as an error with its run ID and status.

## Source

- Repository: https://github.com/mambalabsdev/mcp-domain-to-linkedin-url-resolver
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-domain-to-linkedin-url-resolver
- Publisher: Mamba Labs (mambalabsdev)
