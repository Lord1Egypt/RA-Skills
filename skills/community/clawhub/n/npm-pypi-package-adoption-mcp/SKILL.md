---
name: npm-pypi-package-adoption-mcp
description: "MCP server for npm and PyPI Package Adoption. Downloads, trend, versions, and release dates per package. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Npm Pypi Package Adoption MCP server (get_package_adoption) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Npm Pypi Package Adoption MCP"
  source: "https://github.com/mambalabsdev/mcp-npm-pypi-package-adoption"
  npm: "@mambalabsdev/mcp-npm-pypi-package-adoption"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Npm Pypi Package Adoption MCP

## What this does

Give npm or PyPI package names. The actor reads the npm registry and download APIs, PyPI's JSON API, and pypistats.org, and returns one row per package: downloads over the last day, 7, 30, 180, and 365 days, the 30 day trend, monthly totals, latest version, release dates, releases in the last 12 months, license, repository, maintainers count, and deprecation. npm download counts cover 365 days; PyPI counts cover 180 days.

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
    "mamba-npm-pypi-package-adoption": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-npm-pypi-package-adoption"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_package_adoption`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `npm_packages` | array | no | npm package names or npmjs.com package URLs, for example express, @angular/core, or https://www.npmjs.com/package/react. One per line; one line can hold several names separated by commas. In Clay, put the column inside a one item list. |
| `pypi_packages` | array | no | PyPI package names or pypi.org project URLs, for example requests, django, or https://pypi.org/project/httpx/. One per line; one line can hold several names separated by commas. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Compare monthly npm downloads for express and fastify."
- "Which of these PyPI packages grew most in the last 30 days: requests, httpx, aiohttp?"
- "When did these npm packages last ship a release, and are any deprecated?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `package-row`, one package | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Package names that do not exist, repeats, rate limits, API errors, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-npm-pypi-package-adoption
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-npm-pypi-package-adoption
- Publisher: Mamba Labs (mambalabsdev)
