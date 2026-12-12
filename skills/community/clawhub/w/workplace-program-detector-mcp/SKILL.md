---
name: workplace-program-detector-mcp
description: "MCP server for the Mamba Labs Workplace Program Detector actor on Apify. Detects which people programs a company publishes: employee resource groups, DEI, wellbeing, learning, parental leave and volunteering. Use when you want an AI agent to call the Workplace Program Detector MCP server (detect_workplace_programs) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Workplace Program Detector MCP"
  source: "https://github.com/mambalabsdev/mcp-workplace-program-detector"
  npm: "@mambalabsdev/mcp-workplace-program-detector"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Workplace Program Detector MCP

## What this does

MCP server for the Mamba Labs [Workplace Program Detector](https://apify.com/mambalabs/workplace-program-detector) actor on Apify.

A company domain in, the people programs that company publishes out: employee resource groups, DEI, wellbeing and mental health, learning and tuition support, parental and caregiver leave, and volunteering.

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
    "mamba-workplace-program-detector": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-workplace-program-detector"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `detect_workplace_programs`.

## Inputs

### `detect_workplace_programs`

A company domain in, the people programs that company publishes out: employee resource groups, DEI, wellbeing and mental health, learning and tuition support, parental and caregiver leave, and volunteering.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `domain` | string | no | Bare domain, for example hubspot.com. Protocol and path are stripped. |
| `domains` | array | no | A list of company domains, one row per domain in one run. Use this or Domain; when both are set, this list wins. Each domain is billed as its own row. |
| `ats_slug` | string | no | Skip ATS discovery and read this Greenhouse, Lever or Ashby board slug directly. |
| `programs` | array | no | Report only these families: `erg`, `dei`, `wellbeing`, `learning`, `parental`, `volunteering`. Omit for all six. A family you do not select reports `null`, never `false`, and is not counted in `program_count`. |
| `scan_job_postings` | boolean | no | Reads the company's live job bodies from its ATS. This path finds benefits language that marketing pages omit. |
| `scan_web_pages` | boolean | no | Probes the careers, culture, benefits, DEI and ESG paths. This path finds ERG and volunteering language that job postings omit. |
| `max_pages` | string | no | Sent as a string for Clay. Clamped to 1 to 25. |
| `skipCache` | enum | no | false uses the 14 day cache, true forces a fresh crawl. Sent as a string for Clay, matching the fleet convention. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

## Source

- Repository: https://github.com/mambalabsdev/mcp-workplace-program-detector
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-workplace-program-detector
- Publisher: Mamba Labs (mambalabsdev)
