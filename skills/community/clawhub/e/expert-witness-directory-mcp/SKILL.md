---
name: expert-witness-directory-mcp
description: "MCP server for the Mamba Labs Expert Witness Directory actor on Apify. Expert witness and medico-legal directory records for the United States and Australia, one deduplicated record per person. Use when you want an AI agent to call the Expert Witness Directory MCP server (find_expert_witnesses) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Expert Witness Directory MCP"
  source: "https://github.com/mambalabsdev/mcp-expert-witness-directory"
  npm: "@mambalabsdev/mcp-expert-witness-directory"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Expert Witness Directory MCP

## What this does

MCP server for the Mamba Labs [Expert Witness Finder, US and Australia](https://apify.com/mambalabs/expert-witness-directory) actor on Apify.

Expert witness and medico-legal directory records for the United States and Australia, one deduplicated record per person, with specialties mapped to one taxonomy.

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
    "mamba-expert-witness-directory": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-expert-witness-directory"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_expert_witnesses`.

## Inputs

### `find_expert_witnesses`

Find expert witnesses and medico-legal assessors in the United States and Australia, filtered by specialty, region, country, and source.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `specialty` | array | no | Taxonomy codes, for example `medicine.psychiatry` or `engineering.structural`. A parent code also matches its children: `medicine.psychiatry` includes `medicine.psychiatry.forensic`. Empty returns every specialty. 55 codes. |
| `region` | array | no | State or region as the source prints it, for example Queensland, California, New South Wales. Case and accents are ignored. Empty returns every region. |
| `country` | array | no | `US`, `AU`, or both. Empty returns both. No other value is accepted: the public actor refuses a UK or Canadian request and stops the run. |
| `sources` | array | no | Directories to read. Empty reads the 18 implemented sources: `abime`, `lacourt-panels`, `sfbar`, `cccba`, `isba`, `lsba`, `aaimco`, `medilaw`, `lexmedicus`, `aushub`, `medicolegal-specialists`, `index-medicolegal`, `themis`, `integrityml`, `vmls`, `lime`, `mag-directory`, `workcover-wa`. The other 17 values the actor offers are planned or not covered; the actor skips them and names them in its `RUN_SUMMARY` record. |
| `mode` | string | no | `list` (default) returns every matching expert. `feed` returns only experts that are new, changed, or returned since the last run on the same persistent store, plus removed rows. Unchanged experts are not emitted and cost nothing. |
| `verifyNppes` | boolean | no | Off by default. Checks each US record against the free NPPES monthly file and adds `npi` and `nppes_status`. NPPES carries no email. |
| `maxItems` | integer | no | Stop after this many output rows. Default 100. `0` means no cap. A capped run never marks listings as removed. |
| `persistStoreName` | string | no | Named key-value store in your Apify account that keeps expert records between runs. Default `expert-witness-directory-store`. Reuse the same name for feed mode. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The run writes no row whose worst case cost would take its total past this amount and keeps every row already charged. Empty relies only on the maximum cost per run set in Apify. |

Nothing is required. A call with no inputs reads all 18 sources and returns up to 100 experts.

A run with `maxItems: 0` reads every listing on every source at one request per 2 seconds per host. It has not been timed, and it may pass the 3,600 second run timeout this wrapper sets. Set `maxItems` for an interactive call.

## Pricing

Expert Witness Directory is pay per event on Apify. Four events are billed.

| Event | Charged for | Price | Fires when |
| --- | --- | ---: | --- |
| `expert-record` | Expert record | $0.004 | Once per deduplicated expert row written to the dataset. In feed mode, once per new, changed, returned, or removed row; unchanged experts are not emitted and cost nothing. |
| `email-found` | Email returned | $0.01 | Once per row that carries a published email a source page printed. Removed rows never charge it. |
| `npi-verified` | NPPES check | $0.002 | Once per US row checked against the NPPES monthly file. Only when `verifyNppes` is on. |
| `apify-actor-start` | Actor start | $0.00005 | Charged by Apify when the run starts, one event per GB of memory. One event at the 1024 MB default. |

## Source

- Repository: https://github.com/mambalabsdev/mcp-expert-witness-directory
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-expert-witness-directory
- Publisher: Mamba Labs (mambalabsdev)
