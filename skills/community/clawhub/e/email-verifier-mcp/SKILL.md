---
name: email-verifier-mcp
description: "MCP server for Email Verifier. Verify email lists on your own ZeroBounce, NeverBounce, MillionVerifier, or BounceBan key: one flat row per address with a valid, invalid, catch all, risky, or unknown verdict plus role, free, and disposable flags. Runs on A. Use when you want an AI agent to call the Email Verifier MCP server (verify_emails) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Email Verifier MCP"
  source: "https://github.com/mambalabsdev/mcp-email-verifier"
  npm: "@mambalabsdev/mcp-email-verifier"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Email Verifier MCP

## What this does

- **One flat row per address**: `verdict` (valid, invalid, catch_all, risky, or unknown), the service's own `provider_status` and `provider_sub_status`, `is_role`, `is_free_email`, `is_disposable`, and `did_you_mean` for a spelling fix.
- **One layout for every service**: the four services spell their answers differently; every row uses the same five verdicts and the same columns.
- **Credits protected**: an address with broken syntax is never sent, a repeat is checked once, and a rejected key or an empty service balance stops the run from sending more.

Bad input returns one free row whose `error_reason` starts with `input_invalid:`. With no key set, the tool refuses before any run starts, so nothing is charged.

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
    "mamba-email-verifier": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-email-verifier"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `verify_emails`.

## Inputs

Every buyer facing input of the actor except `api_key`, which comes from `EMAIL_VERIFIER_API_KEY` in the server environment so it never passes through the conversation. Omitted inputs take the actor's own defaults. Numbers are sent as strings.

| Input | Type | Description |
|---|---|---|
| `emails` | array | Required. The addresses to verify, 1 to 5,000 per run |
| `email` | string | One more address, added to `emails` |
| `provider` | string | zerobounce (default), neverbounce, millionverifier, or bounceban. The service your key belongs to |
| `concurrency` | string | Addresses checked at the same time, 1 to 20. Default 5 |
| `max_charge_usd` | string | Optional. The run stops before an actor charge that would pass this amount |

## Example prompts

- "Verify these 40 addresses with my NeverBounce key and list the ones that are not valid."
- "Which of these leads are catch all or role addresses?"
- "Check jane@example.com and tell me if the domain looks like a typo."

## Pricing

Two separate bills. Your verification service bills each check to your account there, at your plan's price. The actor charges per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `email-verified`, one address your service answered valid, invalid, catch all, or risky | $0.0016 | $0.00152 | $0.00144 | $0.00136 |
| `apify-actor-start`, per run start | $0.0006 | $0.0006 | $0.0006 | $0.0006 |

Unknown answers, error rows, addresses with broken syntax, repeats in the same run, and refused input are free. Mamba Labs pays the Apify platform costs of the run.

## Source

- Repository: https://github.com/mambalabsdev/mcp-email-verifier
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-email-verifier
- Publisher: Mamba Labs (mambalabsdev)
