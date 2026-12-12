---
name: contact-classifier-mcp
description: "MCP server for the Mamba Labs Contact Classifier actor on Apify. Contact title in, department and seniority out, with an optional check on whether the person still holds the role. Use when you want an AI agent to call the Contact Classifier MCP server (classify_contact) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Contact Classifier MCP"
  source: "https://github.com/mambalabsdev/mcp-contact-classifier"
  npm: "@mambalabsdev/mcp-contact-classifier"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Contact Classifier MCP

## What this does

MCP server for the Mamba Labs [Contact Classifier](https://apify.com/mambalabs/contact-classifier) actor on Apify.

Give it a job title and it returns the department and the seniority level. Give it a name and a company domain too, and it also checks whether that person is still listed on their employer's own website. The classification is a deterministic rule table, so it needs no API key and returns the same answer for the same title every time.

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
    "mamba-contact-classifier": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-contact-classifier"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `classify_contact`.

## Inputs

### `classify_contact`

One contact in, one classified row out. Only the job title is required.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `job_title` | string | yes | The contact's job title, exactly as you hold it. Classified by deterministic rules with no API key needed. |
| `full_name` | string | no | Only needed for position verification. Classification works without it. This name is never sent to any language model. |
| `company_domain` | string | no | Only needed for position verification. The company's website domain, with or without https. |
| `verify_position` | boolean | no | Check whether the person is still listed on their employer's own website. Adds roughly 3 seconds and 9 requests per contact, and needs both the name and the domain. Default `false`. |
| `use_llm_fallback` | boolean | no | Sends titles the rules cannot place to your own model, using the `LLM_API_KEY` secret environment variable on your own copy of the actor. Only the title is sent, never the person's name. Default `false`. |
| `llm_provider` | enum | no | `openai`, `anthropic` or `google`. Which provider your `LLM_API_KEY` belongs to. Only read when the LLM fallback is on. Default `openai`. |
| `llm_model` | string | no | Model id passed straight through to the provider. Only read when the LLM fallback is on. Default `gpt-4o-mini`. |
| `skipCache` | enum | no | Set to `true` to ignore cached results and classify from scratch. Default `false`. |
| `max_charge_usd` | number | no | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit to rely on the maximum cost per run set in Apify. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

This actor does not discover people. The name and title come from you. It classifies a title and, optionally, checks a name against a page the employer published. To find people in the first place, use [People Finder](https://apify.com/mambalabs/people-finder).

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

## Source

- Repository: https://github.com/mambalabsdev/mcp-contact-classifier
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-contact-classifier
- Publisher: Mamba Labs (mambalabsdev)
