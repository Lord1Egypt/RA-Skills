---
name: algomo
description: Set up and run Algomo's AI customer service and sales agent through the Algomo MCP server. Use when the user wants to configure their Algomo agent (knowledge, greetings, workflows, integrations, website messenger), test its replies, or publish changes.
version: 1.0.0
homepage: https://www.algomo.com/docs/mcp/connect
---

# Algomo

Algomo is an AI customer service and sales agent. The Algomo MCP server lets an AI assistant configure the agent: its knowledge, greetings, workflows, integrations and website messenger. The assistant can also test replies and publish changes.

## Connect

- Server URL: `https://mcp.algomo.com/mcp` (Streamable HTTP)
- Sign-in: OAuth 2.1. The user signs in with their Algomo account. No API key is necessary.
- Add the URL as a remote MCP server or custom connector in your client. Setup guide for each client: https://www.algomo.com/docs/mcp/connect

If the Algomo tools are not available, tell the user to add the server URL above, then sign in.

## Tools

The server has four tools. Each tool takes a JSON envelope with an `op` field, or an array of ops.

| Tool | What it does |
|---|---|
| `algomo_read` | Reads the workspace. It never changes data. |
| `algomo_edit` | Stages configuration changes in an edit session. |
| `algomo_publish` | Makes the staged changes of a session live, or discards them. |
| `algomo_run` | Runs workflows, custom agents and test replies. |

## How to work

1. Start with `{ "op": "info:me" }` on `algomo_read` to see the signed-in user and workspace.
2. Send `{ "op": "schema" }` to list the available ops. Read the schema of an op before you use it.
3. Send `{ "op": "setup:status" }` for a new workspace. Follow the next action that it gives.
4. Make changes with `algomo_edit`. Changes stay in the edit session until the session is published.
5. Test the staged agent with `algomo_run` before you publish.
6. Show the user what changed. Ask the user before you call `algomo_publish`.

## Rules

- Do not publish without the approval of the user. Publishing makes changes live for website visitors.
- Read the current configuration before you change it.
- Use the dashboard link that the server gives when the user wants to review a change.
