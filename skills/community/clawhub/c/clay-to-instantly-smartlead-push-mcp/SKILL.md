---
name: clay-to-instantly-smartlead-push-mcp
description: "MCP server for the Mamba Labs Sequencer Lead Push actor on Apify. Pushes enriched lead rows into an Instantly or Smartlead campaign with ICP score gating, deduplication and a zero-write dry run. Use when you want an AI agent to call the Clay to Instantly Smartlead Push MCP server (push_leads_to_sequencer) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Clay to Instantly Smartlead Push MCP"
  source: "https://github.com/mambalabsdev/mcp-clay-to-instantly-smartlead-push"
  npm: "@mambalabsdev/mcp-clay-to-instantly-smartlead-push"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Clay to Instantly Smartlead Push MCP

## What this does

MCP server for the Mamba Labs [Sequencer Lead Push](https://apify.com/mambalabs/clay-to-instantly-smartlead-push) actor on Apify.

Push enriched lead rows into an existing Instantly, Smartlead, or HeyReach campaign. ICP score gating and deduplication are built in, and a dry run shows you the exact payload before you send anything.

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
    "mamba-clay-to-instantly-smartlead-push": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-clay-to-instantly-smartlead-push"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `push_leads_to_sequencer`.

## Inputs

### `push_leads_to_sequencer`

Maps your column names onto the sequencer's field names, drops leads below your ICP score threshold, drops leads already in the campaign, and sends the rest in batches.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `sequencer` | string | yes | `instantly`, `smartlead` or `heyreach`. HeyReach is LinkedIn native and keys a lead on `linkedin_person_url` rather than on email |
| `campaign_id` | string | yes | The target campaign. It must already exist. Instantly campaign IDs are UUIDs; Smartlead and HeyReach campaign IDs are numeric. |
| `api_key` | string | see note | Your Instantly v2 key, your Smartlead key, or your HeyReach key |
| `leads` | array | one of | Lead rows. Each needs an `email` at minimum, or a `linkedin_person_url` on HeyReach. |
| `dataset_id` | string | one of | An Apify dataset ID from an upstream run |
| `min_icp_score` | number | no | Drop leads scoring below this. Default 0. |
| `deduplicate` | boolean | no | Check the campaign first. Default true. |
| `dry_run` | boolean | no | Preview without sending. Default false. |
| `field_mapping` | object | no | Override the default column map |
| `custom_variables` | array | no | Extra columns to pass through |
| `max_charge_usd` | number | no | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit to rely on the maximum cost per run set in Apify. |

`api_key` is required for any run that calls the sequencer. A dry run with `deduplicate` false makes no calls at all and needs no key.

Returns one flat summary row: leads received, dropped for no usable identity (an email, or a LinkedIn profile URL on HeyReach), dropped by the ICP gate, dropped as duplicates, eligible, created by the sequencer, skipped by the sequencer, and failed, with the vendor's own message per failed address.

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output. The field mapping, the ICP gate, the deduplication and everything each vendor's API needs all live in the actor, not here.

The tool starts the actor run and polls it to a finished status, so a long run is not cut off at 300 seconds. The run is allowed 1,800 seconds. If it is still going two minutes after that, the call stops waiting and returns the run ID with a link to it in the Apify Console, where the results land when it finishes. A run that does not succeed comes back as an error with its run ID and status.

It writes to your sequencer campaign unless `dry_run` is true. It does not create campaigns and it does not write sequence copy.

## Source

- Repository: https://github.com/mambalabsdev/mcp-clay-to-instantly-smartlead-push
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-clay-to-instantly-smartlead-push
- Publisher: Mamba Labs (mambalabsdev)
