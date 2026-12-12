---
name: legal-entity-resolver-mcp
description: "MCP server for the Mamba Labs Legal Entity Resolver actor on Apify. Company domain in, the registered legal entity out: legal name, company number, jurisdiction, status, LEI and VAT number. Use when you want an AI agent to call the Legal Entity Resolver MCP server (resolve_legal_entity) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Legal Entity Resolver MCP"
  source: "https://github.com/mambalabsdev/mcp-legal-entity-resolver"
  npm: "@mambalabsdev/mcp-legal-entity-resolver"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Legal Entity Resolver MCP

## What this does

MCP server for the Mamba Labs [Legal Entity Resolver](https://apify.com/mambalabs/legal-entity-resolver) actor on Apify.

Give it a company domain and it returns the registered legal entity behind it: legal name, company number, jurisdiction, status, LEI and VAT number. One flat row per domain, 24 fields, ready for Clay or a CRM.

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
    "mamba-legal-entity-resolver": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-legal-entity-resolver"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `resolve_legal_entity`.

## Inputs

### `resolve_legal_entity`

Company domain in, the registered legal entity behind it out.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `sec_requester_name` | string | yes | Your own name or your company's name, sent to the SEC. |
| `sec_requester_email` | string | yes | Your own working email, sent to the SEC with your name. |
| `domain` | string | yes | A single company domain, for example monzo.com. Protocol and path are stripped. |
| `legal_name_hint` | string | no | Skips the domain lookup and goes straight to the registers with this name. Use it when you already have the legal name and just want the register record. |
| `jurisdiction_hint` | string | no | ISO-2 country code. `GB`/`UK` asks Companies House, `US` asks SEC EDGAR, `FR` asks the French Sirene register (SIREN), `NO` asks the Norwegian Brreg register (organisasjonsnummer). Each asks GLEIF alongside. Any other code asks GLEIF alone. Leave empty to query all five. |
| `match_strictness` | enum | no | `exact` accepts a register record only when the normalized legal names are equal. `fuzzy` returns the best scoring candidate with a confidence below 100 and a warning in `rejected_candidates`. Default `exact`. |
| `validate_vat` | boolean | no | Runs any VAT number found on the company's own pages through the EU VIES service and returns the name VIES holds for it, as a cross-check against the register name. Default `true`. |
| `skipCache` | enum | no | `false` uses the cache, 90 days for a resolved company and 7 days for a null. `true` forces a fresh look. Default `false`. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

This is not a company database and not a credit or risk product. It does not score companies, rate them, or tell you whether to trade with them. It answers one question: which registered legal entity sits behind this domain.

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

## Source

- Repository: https://github.com/mambalabsdev/mcp-legal-entity-resolver
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-legal-entity-resolver
- Publisher: Mamba Labs (mambalabsdev)
