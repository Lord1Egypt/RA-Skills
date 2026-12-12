---
name: sanctions-list-screening-mcp
description: "MCP server for Sanctions List Screening: names against OFAC, UN, EU, and UK sanctions lists. Use when you want an AI agent to call the Sanctions List Screening MCP server (screen_sanctions_lists) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Sanctions List Screening MCP"
  source: "https://github.com/mambalabsdev/mcp-sanctions-list-screening"
  npm: "@mambalabsdev/mcp-sanctions-list-screening"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Sanctions List Screening MCP

## What this does

Takes company and person names and screens each against the OFAC SDN and Consolidated, UN Security Council, EU, and UK sanctions lists, read from the official files on every run. Returns match status, scores, and the listed entries with their programs and source links.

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
    "mamba-sanctions-list-screening": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-sanctions-list-screening"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `screen_sanctions_lists`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `names` | array | no | Company or person names, one per line. Commas inside a name are kept ("PUTIN, Vladimir"). Up to 10,000 names a run. In Clay, put the column inside a one item list. |
| `lists` | array | no | Lists to screen against: ofac_sdn, ofac_consolidated, un, eu, uk, or all. ofac means both OFAC lists. Empty screens against all five. |
| `entity_type` | string | no | any (default) keeps every match. person, organization, vessel, or aircraft keeps only listed entries of that type. |
| `min_score` | number | no | Lowest score, 60 to 100, that counts as a match. Default 85. Lower finds more spelling variants and more false matches. A value outside 60 to 100 uses the default. |
| `max_matches_per_name` | number | no | Most matches returned for each name, best first, 1 to 25. Default 5. |
| `allow_partial` | boolean | no | false (default): if any chosen list cannot be read, nothing is screened and nothing is charged. true: screen against the lists that loaded; each row names the list that failed. |
| `dedupe` | boolean | no | true (default) screens each name once per run; a repeat returns a free row. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Screen Bank Melli Iran, Rosneft, and Acme Widgets LLC against all sanctions lists."
- "Check whether these five suppliers appear on the OFAC SDN list, persons excluded."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `name-screened`, one name screened | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.01 | $0.01 | $0.01 | $0.01 |

Repeats, empty names, summaries, refused input, and runs where a chosen list could not be read are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-sanctions-list-screening
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-sanctions-list-screening
- Publisher: Mamba Labs (mambalabsdev)
