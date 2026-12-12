---
name: person-social-footprint-mapper-mcp
description: "MCP server for Person Social Footprint Mapper. Find a person's public GitHub, Bluesky, personal site, Substack, and X profiles from their name and company domain, with a match confidence per platform. No emails or phones. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Person Social Footprint Mapper MCP server (map_person_social_footprint) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Person Social Footprint Mapper MCP"
  source: "https://github.com/mambalabsdev/mcp-person-social-footprint-mapper"
  npm: "@mambalabsdev/mcp-person-social-footprint-mapper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Person Social Footprint Mapper MCP

## What this does

Find a person's public profiles from a name and a company domain. You get one row per person with the GitHub profile, Bluesky profile, personal website, Substack newsletter, and X profile, each with public follower counts where the platform shows them, a status (`found`, `ambiguous`, `not_found`, `skipped`, `skipped_rate_limit`, `blocked`), and a confidence from 0 to 1.

A profile is `found` only at 0.8 or more, which needs evidence that ties it to the company or to another profile of the same person: a link to the company domain, the company's own team page listing it, the GitHub company field or organization membership, or two profiles that link to each other. A matching name alone is never enough, and a likely match that is not certain comes back `ambiguous` with no handle. No email address or phone number is ever returned, LinkedIn is never opened, and Substack is never read.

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
    "mamba-person-social-footprint-mapper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-person-social-footprint-mapper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `map_person_social_footprint`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults. Give `full_name` with `company_domain`, or `persons`. The two keys are read from this server's environment, never from tool arguments.

| Input | Type | Required | Description |
|---|---|---|---|
| `full_name` | string | no | First and last name, for example Mitchell Hashimoto. |
| `company_domain` | string | no | The company the person works at, for example hashicorp.com. |
| `persons` | array | no | Several persons, one per entry as `Full Name \| company.com`. Up to 200 per run. |
| `linkedin_url` | string | no | A weak hint from the words in the URL. LinkedIn is never opened. |
| `location` | string | no | City or country, a small boost when a profile agrees. |
| `platforms` | array | no | Any of github, bluesky, personal_site, substack, x. Omit for all five. |
| `suppress_profile_urls` | array | no | Profile URLs never to return. |
| `max_charge_usd` | string | no | Optional cost cap for the run. |
| `proxy_mode` | string | no | auto or direct. Default auto. |

## Example prompts

- "Find Mitchell Hashimoto's public GitHub and Bluesky profiles. He founded hashicorp.com."
- "For these five founders and their company domains, which have a personal site or a newsletter?"
- "Does the CTO of hubspot.com have a public GitHub profile?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `person-mapped`, per person with at least one profile found | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.0002 | $0.0002 | $0.0002 | $0.0002 |

A person with nothing found, and blocked and error rows, are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-person-social-footprint-mapper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-person-social-footprint-mapper
- Publisher: Mamba Labs (mambalabsdev)
