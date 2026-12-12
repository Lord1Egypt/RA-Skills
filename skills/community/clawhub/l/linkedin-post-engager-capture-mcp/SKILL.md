---
name: linkedin-post-engager-capture-mcp
description: "MCP server for the Mamba Labs LinkedIn Post Tracker actor on Apify. Profiles and company pages in, the posts a search engine has indexed for them out: permalink, author, excerpt, publish date. No request to LinkedIn. Use when you want an AI agent to call the LinkedIn Post Tracker and Comment Capture MCP server (capture_linkedin_posts_and_commenters) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "LinkedIn Post Tracker and Comment Capture MCP"
  source: "https://github.com/mambalabsdev/mcp-linkedin-post-engager-capture"
  npm: "@mambalabsdev/mcp-linkedin-post-engager-capture"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# LinkedIn Post Tracker and Comment Capture MCP

## What this does

MCP server for the Mamba Labs [LinkedIn Post Tracker](https://apify.com/mambalabs/linkedin-post-engager-capture) actor on Apify.

Point it at LinkedIn person profiles or company pages. It returns the posts a search engine has indexed for each one, as flat rows: permalink, author, a text excerpt, and the publish date. No request is sent to LinkedIn, and no cookie, account, or credential is used.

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
    "mamba-linkedin-post-engager-capture": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-linkedin-post-engager-capture"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `capture_linkedin_posts_and_commenters`.

## Inputs

### `capture_linkedin_posts_and_commenters`

LinkedIn profiles and company pages in, the posts a search engine has indexed for them out.

| Input | Type | Required | Meaning |
|---|---|---|---|
| `profile_urls` | array of strings | one of the two | Person profiles, for example `https://www.linkedin.com/in/williamhgates`. |
| `company_urls` | array of strings | one of the two | Company pages, for example `https://www.linkedin.com/company/microsoft`. |
| `posted_since` | string | no | ISO date. Posts published before this are skipped before anything is charged. |
| `max_charge_usd` | number | no | Spend cap for the run, in USD. The run starts no post whose charge would cross it and writes one `max_charge_reached` notice row. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

It reads only public search engine results. It sends no request to LinkedIn, holds no session cookie, and uses no LinkedIn account.

**Post rows from a person profile name that person.** When you run this you are the data controller for the personal data it returns and Apify is the processor. Your lawful basis is yours to establish; nothing here is legal advice.

This actor is **unofficial** and is not affiliated with, sponsored by or endorsed by LinkedIn or Microsoft.

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

## Source

- Repository: https://github.com/mambalabsdev/mcp-linkedin-post-engager-capture
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-linkedin-post-engager-capture
- Publisher: Mamba Labs (mambalabsdev)
