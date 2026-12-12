---
name: whois-domain-lookup-mcp
description: "MCP server for WHOIS Domain Lookup. Registrar, creation and expiry dates, domain age, status, nameservers, and DNSSEC per domain from each registry's RDAP or WHOIS server. No key. Runs on Apify. Use when you want an AI agent to call the Whois Domain Lookup MCP server (lookup_domain_whois) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Whois Domain Lookup MCP"
  source: "https://github.com/mambalabsdev/mcp-whois-domain-lookup"
  npm: "@mambalabsdev/mcp-whois-domain-lookup"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Whois Domain Lookup MCP

## What this does

The actor asks each registry directly: its RDAP server from the official IANA list, a registry RDAP server the list does not carry yet for .io, .ac, .co, .us, .ch, and .li, and the registry's port 43 WHOIS server for the rest. No key and no third party lookup service. A domain the registry does not hold returns `registered` false. All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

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
    "mamba-whois-domain-lookup": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-whois-domain-lookup"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `lookup_domain_whois`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and yes or no options are sent as strings.

| Input | Type | Description |
|---|---|---|
| `domains` | array | Domains, URLs, or email addresses, up to 5,000 |
| `domain` | string | One domain |
| `follow_registrar_rdap` | string | true (default) or false |
| `include_raw` | string | true or false (default) |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "How old are these 200 prospect domains, and which ones expire in the next 90 days?"
- "Who is the registrar for acme.io, and when was it registered?"
- "Which of these domains are not registered?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `domain-lookup`, per domain the registry answered for | $0.0025 | $0.002375 | $0.00225 | $0.002125 |
| `apify-actor-start`, per run start | $0.0006 | $0.0006 | $0.0006 | $0.0006 |

Rows with no dates published, error rows, input that is not a domain, and repeats of a domain in the same run are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-whois-domain-lookup
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-whois-domain-lookup
- Publisher: Mamba Labs (mambalabsdev)
