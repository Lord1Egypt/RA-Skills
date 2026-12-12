---
name: mobile-phone-waterfall-orchestrator-mcp
description: "MCP server for Mobile Phone Waterfall. Find mobile phone numbers by chaining your own Prospeo, Lusha, ContactOut, and FullEnrich keys: one row per contact with the number, line type, country, Do Not Call flag, and the provider credits used. Runs on Apify. Use when you want an AI agent to call the Mobile Phone Waterfall Orchestrator MCP server (find_mobile_phone) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Mobile Phone Waterfall Orchestrator MCP"
  source: "https://github.com/mambalabsdev/mcp-mobile-phone-waterfall-orchestrator"
  npm: "@mambalabsdev/mcp-mobile-phone-waterfall-orchestrator"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Mobile Phone Waterfall Orchestrator MCP

## What this does

Find a mobile phone number for each contact by calling your own phone data providers in order,
Prospeo, Lusha, ContactOut, and FullEnrich, until one returns a number. One row per contact with the
number in E.164 format, line type, country, a Do Not Call flag where the provider reports one, and
the provider credits it spent.

It runs the [Mobile Phone Waterfall](https://apify.com/mambalabs/mobile-phone-waterfall-orchestrator)
actor (Actor ID `6OOgPktf7RIa5XCOP`) on Apify.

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
    "mamba-mobile-phone-waterfall-orchestrator": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-mobile-phone-waterfall-orchestrator"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_mobile_phone`.

## Inputs

`contacts` (each with any of `full_name`, `first_name`, `last_name`, `company_domain`,
`company_name`, `linkedin_url`, `email`, `id`), or the single contact shortcuts `full_name`,
`company_domain`, `linkedin_url`, `email`. Optional: `provider_order`, `mobile_only`,
`max_contacts`, `max_provider_credits`, `max_charge_usd`.

A LinkedIn URL is passed to providers as an identifier. Neither this server nor the actor opens it.

## Source

- Repository: https://github.com/mambalabsdev/mcp-mobile-phone-waterfall-orchestrator
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-mobile-phone-waterfall-orchestrator
- Publisher: Mamba Labs (mambalabsdev)
