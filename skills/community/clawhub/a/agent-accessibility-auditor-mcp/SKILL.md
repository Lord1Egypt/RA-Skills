---
name: agent-accessibility-auditor-mcp
description: "MCP server for the Mamba Labs Agent Accessibility Auditor actor on Apify. Domain in, whether an AI agent can read that site out: llms.txt, robots AI crawler rules, structured data and endpoints. Use when you want an AI agent to call the Agent Accessibility Auditor MCP server (audit_agent_accessibility) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Agent Accessibility Auditor MCP"
  source: "https://github.com/mambalabsdev/mcp-agent-accessibility-auditor"
  npm: "@mambalabsdev/mcp-agent-accessibility-auditor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Agent Accessibility Auditor MCP

## What this does

MCP server for the Mamba Labs [Agent Accessibility Auditor](https://apify.com/mambalabs/agent-accessibility-auditor) actor on Apify.

Can an AI agent read this site? Give it a domain and it returns one flat row of 42 fields covering five families of fact: the `llms.txt` family, robots AI crawler policy including the newer Content Signal directives, structured data presence and health, render mode, and machine readable endpoint discovery.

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
    "mamba-agent-accessibility-auditor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-agent-accessibility-auditor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `audit_agent_accessibility`.

## Inputs

### `audit_agent_accessibility`

Domain in, whether an AI agent can read that site out.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `domain` | string | yes | One company domain, for example vercel.com. A full URL is accepted: the protocol and path are stripped. One domain per call. |
| `checks` | array | no | Run only these checks: `llms_txt`, `robots_ai`, `sitemap`, `openapi`, `security_txt`, `feeds`, `json_ld`, `microdata`, `open_graph`, `canonical`, `render_mode`. Omit for all of them. A check you did not run reports `null`, never `false`, and the score is rescaled over what you selected. |
| `check_endpoints` | boolean | no | Alias for the checks array: false removes `sitemap`, `openapi`, `security_txt` and `feeds`. Ignored when `checks` is set. Default `true`. |
| `check_structured_data` | boolean | no | Alias for the checks array: false removes `json_ld`, `microdata`, `open_graph` and `canonical`. Ignored when `checks` is set. Default `true`. |
| `skipCache` | enum | no | Leave as `false` to use the 7 day cache. Set to `true` to re-audit the domain from scratch. Default `false`. |
| `max_charge_usd` | number | no | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit to rely on the maximum cost per run set in Apify. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

The tool starts the actor run and polls it to a finished status, so a long run is not cut off at 300 seconds. The run is allowed 1,800 seconds. If it is still going two minutes after that, the call stops waiting and returns the run ID with a link to it in the Apify Console, where the results land when it finishes. A run that does not succeed comes back as an error with its run ID and status.

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

## Source

- Repository: https://github.com/mambalabsdev/mcp-agent-accessibility-auditor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-agent-accessibility-auditor
- Publisher: Mamba Labs (mambalabsdev)
