---
name: cookie-consent-audit-mcp
description: "MCP server for Cookie Consent Audit. Check a website's cookie consent behavior from an EU address: consent platform, reject on the first layer, cookies and trackers before consent and after reject, and Global Privacy Control response. Runs on Apify. Clay-. Use when you want an AI agent to call the Cookie Consent Audit MCP server (audit_cookie_consent) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Cookie Consent Audit MCP"
  source: "https://github.com/mambalabsdev/mcp-cookie-consent-audit"
  npm: "@mambalabsdev/mcp-cookie-consent-audit"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Cookie Consent Audit MCP

## What this does

Audit one or more websites for cookie consent behavior from an EU address. Each domain is loaded in fresh browser sessions: once before any consent click, once after clicking the reject control on the first layer of the banner, and once with Global Privacy Control on. Returns one row per domain: the consent management platform found (TCF __tcfapi, OneTrust, Cookiebot, Usercentrics, Didomi, and others), whether accept and reject controls sit on the first layer, tracking cookies and requests to known tracker hosts before consent and after the reject, Google Consent Mode denied pings, the GPC comparison and /.well-known/gpc.json, a list of signals, and the version of the fixed tracker list used. Signals for review, not legal findings. Cookie values are never returned. A run that does not succeed is returned as an error with its run ID. Read-only on the audited sites; requires an APIFY_TOKEN and consumes Apify credits per audited domain.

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
    "mamba-cookie-consent-audit": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-cookie-consent-audit"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `audit_cookie_consent`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `domain` | string | no | The website to audit, for example example.de or https://www.example.de/. The homepage is audited. Give domain or domains. |
| `domains` | array | no | More domains or URLs to audit in the same run. Duplicates are skipped. Up to 500 per run. |
| `proxy_country` | string | no | The EU country the browser connects from: DE, FR, NL, IE, IT, ES, SE, PL, AT, BE, DK, FI, or none. Default DE. none is not an EU vantage point. |
| `check_gpc` | string | no | Also run the Global Privacy Control session and read /.well-known/gpc.json. Default true. |
| `max_charge_usd` | string | no | Optional. Stop the run before the audit charges would pass this amount. |
| `skip_cache` | string | no | A domain audited in the last 24 hours with the same settings comes back from cache at no charge. true audits it again. Default false. |

## Example prompts

- "Audit example.de for cookie consent from Germany and tell me what fires before consent."
- "Check these five client sites from France: is there a reject button on the first layer, and does anything still track after a reject?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `domain-audited`, per fully audited domain | $0.05 | $0.0475 | $0.045 | $0.0425 |
| `apify-actor-start`, per run start | $0.001 | $0.001 | $0.001 | $0.001 |

Blocked, timed out, partial, cached, and invalid rows are never charged.

## Source

- Repository: https://github.com/mambalabsdev/mcp-cookie-consent-audit
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-cookie-consent-audit
- Publisher: Mamba Labs (mambalabsdev)
