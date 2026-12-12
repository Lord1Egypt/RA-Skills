---
name: zone-file-dropped-domains-mcp
description: "MCP server for Dropped Domains from ICANN Zone Files. Daily dropped and new domains from CZDS zone snapshots on your own ICANN account. Runs on Apify. Use when you want an AI agent to call the Zone File Dropped Domains MCP server (find_dropped_domains) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Zone File Dropped Domains MCP"
  source: "https://github.com/mambalabsdev/mcp-zone-file-dropped-domains"
  npm: "@mambalabsdev/mcp-zone-file-dropped-domains"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Zone File Dropped Domains MCP

## What this does

Give TLDs and your ICANN CZDS sign in. The actor downloads each approved zone file, reads the registered names, and compares them with the snapshot your previous run saved in your own Apify store. It returns one row per name that left the zone, and per new name on request. The first run of a zone saves the snapshot and returns no domain rows. CZDS allows one download per zone per 24 hours, and the actor enforces it.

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
    "mamba-zone-file-dropped-domains": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-zone-file-dropped-domains"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_dropped_domains`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `tlds` | array | no | Top level domains to watch, without the dot, one per line: for example xyz, online, shop. Your ICANN account must be approved for each one in CZDS (czds.icann.org). .com and .net are not in CZDS. |
| `czds_username` | string | no | The email of your own ICANN account, the one you use at czds.icann.org. Used only to sign in to CZDS for this run; never stored or logged. |
| `czds_password` | string | no | The password of that ICANN account. Used only to sign in to CZDS for this run; never stored or logged. |
| `zone_file_urls` | array | no | Optional. https URLs of zone files you are licensed to use and host yourself, gzip or plain text, one zone per file. Use this for a zone you get outside CZDS. Each URL keeps its own snapshot. |
| `include_new_registrations` | boolean | no | yes: also return the names that joined the zone since the previous snapshot, as new_domain rows. Default no. |
| `max_domains_per_zone` | number | no | At most this many dropped names (and, with new registrations on, this many new names) returned per zone per run. Default 100000, up to 1000000. The zone_status row gives the full counts. |
| `state_key` | string | no | Optional. A name for the snapshot memory, so two schedules on the same account keep separate snapshots. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Which .xyz domains dropped since yesterday?"
- "List new .online registrations from today's zone file."
- "Watch .shop and .store for dropped domains every day."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `dropped-domain`, one dropped domain | $0.0015 | $0.001425 | $0.00135 | $0.001275 |
| `new-domain`, one new domain (only when you ask for new registrations) | $0.0015 | $0.001425 | $0.00135 | $0.001275 |
| `zone-read`, one started 10 MB of zone file read | $0.03 | $0.0285 | $0.027 | $0.0255 |
| `apify-actor-start`, per run start | $0.01 | $0.01 | $0.01 | $0.01 |

A missing or refused ICANN sign in, a TLD the account is not approved for, a second download inside 24 hours, a zone with no change, summary rows, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-zone-file-dropped-domains
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-zone-file-dropped-domains
- Publisher: Mamba Labs (mambalabsdev)
