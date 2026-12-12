---
name: youtube-channel-email-finder-mcp
description: "MCP server for YouTube Channel Email Finder. Email addresses channels publish on their about page or linked website, with the source of each. No login. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Youtube Channel Email Finder MCP server (find_youtube_channel_emails) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Youtube Channel Email Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-youtube-channel-email-finder"
  npm: "@mambalabsdev/mcp-youtube-channel-email-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Youtube Channel Email Finder MCP

## What this does

Give channels, or a search term with a subscriber range. For each channel you get its stats and any address it publishes in plain text on its about page or linked website, with the page that shows it.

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
    "mamba-youtube-channel-email-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-youtube-channel-email-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_youtube_channel_emails`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `channels` | array | no | Channel URLs, @handles, or UC channel IDs, up to 500 a run. Clay users: wrap a column in a one item list. |
| `search_terms` | array | no | Optional. Themes to find channels by, such as home espresso. Search results come from YouTube's channel search, up to the maximum per search below. |
| `max_channels_per_search` | number | no | Number as text, 1 to 200. Default 20. |
| `min_subscribers` | number | no | Optional. Number as text. YouTube rounds subscriber counts, so this filter is approximate. |
| `max_subscribers` | number | no | Optional. Number as text. YouTube rounds subscriber counts, so this filter is approximate. |
| `check_websites` | boolean | no | no (default) or yes. yes reads the home page and one contact or about page on a site the channel links to, obeying robots.txt. It finds more addresses and costs more pages per run. |
| `videos_to_check` | number | no | Number as text, 0 to 10. Default 0, which is off. YouTube answered most video page reads with a sign in gate in testing, so this finds little and takes longer. Read only when no address has been found yet. |
| `check_all_sources` | boolean | no | no (default) stops at the first source with an address. yes reads them all, which takes longer. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge would pass this amount. |

## Example prompts

- "Find the published business email for @mkbhd."
- "Find home espresso channels with 10,000 to 500,000 subscribers and their published emails."
- "Which of these YouTube channels publish a contact address?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `channel-email`, one channel with a published email address found | $0.025 | $0.02375 | $0.0225 | $0.02125 |
| `search-term`, one search term read, with or without matching channels | $0.0025 | $0.002375 | $0.00225 | $0.002125 |
| `apify-actor-start`, per run start | $0.018 | $0.018 | $0.018 | $0.018 |

A channel with no published address, a refused page, and refused input are free. Each search term read is charged once. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-youtube-channel-email-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-youtube-channel-email-finder
- Publisher: Mamba Labs (mambalabsdev)
