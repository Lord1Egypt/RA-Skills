---
name: wcag-accessibility-audit-mcp
description: "MCP server for WCAG Accessibility Audit. Audit any website with axe-core in a real browser and get one row per domain: WCAG 2.0, 2.1, and 2.2 issues found by automated checks by severity, top failing rules, sample elements, a score, European Accessibility. Use when you want an AI agent to call the Wcag Accessibility Audit MCP server (audit_wcag_accessibility) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Wcag Accessibility Audit MCP"
  source: "https://github.com/mambalabsdev/mcp-wcag-accessibility-audit"
  npm: "@mambalabsdev/mcp-wcag-accessibility-audit"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Wcag Accessibility Audit MCP

## What this does

Audit websites for accessibility with axe-core in a real browser. Give one domain or a list; each domain returns one row with the WCAG issues automated checks find (distinct failing rules by impact, affected element count, top failing rules with help links, sample selectors), a 0 to 100 score, European Accessibility Act exposure signals, and optional presence checks for an accessibility statement, an accessibility overlay widget, a privacy policy, a German Impressum, and the US privacy choice link and GPC file. Blocked, timed out, or unreachable sites return a free row that says why. Automated checks find a subset of WCAG failures and the result is never a conformance claim. A run that does not succeed is returned as an error with its run ID. Read-only on the audited sites; requires an APIFY_TOKEN and consumes Apify credits per audited domain.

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
    "mamba-wcag-accessibility-audit": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-wcag-accessibility-audit"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `audit_wcag_accessibility`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `domain` | string | one of the two | One website domain. The homepage is audited. |
| `domains` | array | one of the two | A list of website domains, one row per domain. |
| `standard` | string | no | `wcag21aa` (default), `wcag22aa`, `wcag2aa`, `wcag2a`, `section508`, `ada`, or `en301549`. |
| `pages` | string | no | `1` to `5` pages per domain. Default `1`. |
| `viewport` | string | no | `desktop` (default) or `mobile`. |
| `compliance_checks` | array | no | Any of `accessibility_statement`, `overlay`, `privacy_policy`, `impressum`, `us_privacy_links`. |
| `skipCache` | string | no | `false` (default) reuses an identical audit from the last 24 hours; `true` audits fresh. |
| `max_charge_usd` | string | no | Optional cost cap for the run, in USD. |

## Example prompts

- "Audit mambabuilt.com and example.de against WCAG 2.2 AA and list the critical issues."
- "Check these 20 EU shop domains for EAA exposure and whether each links an accessibility statement."
- "Does this German site have an Impressum, and which required fields does it show?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `domain-audited`, per domain with a rendered audit | $0.01 | $0.0095 | $0.009 | $0.0085 |
| `page-audited`, per page after the homepage | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `compliance-checked`, per domain with any compliance check | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.0025 | $0.0025 | $0.0025 | $0.0025 |

Blocked, timed out, and unreachable domains are never charged.

## Source

- Repository: https://github.com/mambalabsdev/mcp-wcag-accessibility-audit
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-wcag-accessibility-audit
- Publisher: Mamba Labs (mambalabsdev)
