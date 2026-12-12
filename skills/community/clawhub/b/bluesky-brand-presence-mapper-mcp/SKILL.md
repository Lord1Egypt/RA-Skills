---
name: bluesky-brand-presence-mapper-mcp
description: "MCP server for the Mamba Labs Bluesky Brand Presence Mapper actor on Apify. Resolve a company domain to its Bluesky account with exact follower, following and post counts. Use when you want an AI agent to call the Bluesky Brand Presence Mapper MCP server (map_bluesky_brand_presence) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Bluesky Brand Presence Mapper MCP"
  source: "https://github.com/mambalabsdev/mcp-bluesky-brand-presence-mapper"
  npm: "@mambalabsdev/mcp-bluesky-brand-presence-mapper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Bluesky Brand Presence Mapper MCP

## What this does

Give it a company domain, or a Bluesky handle if you already have one, and it finds that company's official Bluesky account through the public AT Protocol API. It returns the profile URL, handle, DID, exact follower, following and post counts, display name, bio and account creation date, as one flat row.

The counts are exact rather than rounded. When the resolved handle is the company domain itself, Bluesky granted that handle only after a DNS check the company had to pass, and the row flags that as the strongest identity evidence the platform offers. A company with no Bluesky account returns `not_found`, which is a real and common answer rather than a failure.

All of the lookup runs on Apify. This package is a thin client that calls the actor and hands back the result unchanged.

The tool starts the actor run and polls it to a finished status, so a long run is not cut off at 300 seconds. The run is allowed 1,800 seconds. If it is still going two minutes after that, the call stops waiting and returns the run ID with a link to it in the Apify Console, where the results land when it finishes. A run that does not succeed comes back as an error with its run ID and status.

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
    "mamba-bluesky-brand-presence-mapper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-bluesky-brand-presence-mapper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `map_bluesky_brand_presence`.

## Inputs

- `company_domain` (optional): bare company domain, for example `shopify.com`. Supply this or a handle. With a domain the actor runs full discovery; with a handle it skips straight to the fetch.
- `company_name` (optional): improves search accuracy and is what the identity gate checks a discovered profile against, so supplying it reduces wrong matches.
- `handle` (optional): a Bluesky handle such as `shopify.com`, `mamba.bsky.social`, or a DID. Supplying it skips discovery entirely. A company that has verified its domain with Bluesky uses the bare domain as its handle, which is why this often equals `company_domain`.
- `includeFollowerCounts` (optional): when true (the default) the profile is fetched and the counts are extracted. Set false to resolve the profile URL only, which is cheaper.
- `skipCache` (optional): when false (the default) a successful lookup is cached for seven days and reused. Set true to force a fresh fetch.
- `useActorSearch` (optional): when true (the default) and the domain is not itself a verified handle, Bluesky's own account search is used. Set false to rely only on the company homepage and the domain as handle, which avoids any chance of matching a similarly named account.
- `max_charge_usd` (optional): a cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit it to rely on the maximum cost per run set in Apify.

Supply either `company_domain` or `handle`.

## Example prompts

- "Find the Bluesky account for theverge.com and give me its follower count."
- "Does shopify.com have a Bluesky account, and is the handle domain verified?"
- "Look up the Bluesky handle theverge.com and tell me when the account was created."
- "Map the Bluesky presence for npr.org without using Bluesky account search."

## Pricing

Price per event on the Apify FREE plan, from the live pricing record; paid Apify plans pay less per event.

| Event | Price (USD) |
| --- | --- |
| Actor Start (`apify-actor-start`) | 0.00005 |
| Company checked (`company-checked`) | 0.0035 |
| Profile resolved (`profile-resolved`) | 0.003 |
| Follower count extracted (`follower-count-extracted`) | 0.0025 |

## Source

- Repository: https://github.com/mambalabsdev/mcp-bluesky-brand-presence-mapper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-bluesky-brand-presence-mapper
- Publisher: Mamba Labs (mambalabsdev)
