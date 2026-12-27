---
name: google-tag-manager-mcp
description: "Connect OpenClaw to Google Tag Manager MCP — a hosted remote MCP server with 43 tools for GTM accounts, containers, workspaces, tags, triggers, variables, versions, preview and publish. Use when the user wants an AI agent to audit, edit or publish Google Tag Manager configurations. All write tools require preview + confirm_token; codes are platform-scoped and revocable."
homepage: https://honetrue.top/google-tag-manager-mcp
---

# Google Tag Manager MCP

Hosted remote MCP server (Streamable HTTP) with **43 tools** for Google Tag Manager MCP. Part of Google MCP at https://honetrue.top.

- Platform page: https://honetrue.top/google-tag-manager-mcp
- MCP endpoint: `https://honetrue.top/mcp/tag-manager`

## When to use this skill

Use this when the user asks the agent to work with Google Tag Manager MCP (for example: Tags, triggers, variables, Containers and workspaces, Versions and publishing) and does not yet have this platform MCP endpoint configured.

## Setup (guide the user)

1. Sign in / register at https://honetrue.top/register?utm_source=clawhub&utm_medium=skill&utm_campaign=platform_tag-manager
2. Open the **Google Tag Manager MCP** platform page in the member center and subscribe to the platform package.
3. Click **Connect Google account** on this platform page and approve the OAuth scopes (only this platform's scopes are requested).
4. Generate a **platform authorization code** (`gmp_...`) — it is bound to this platform and shown only once.
5. Add the MCP server to OpenClaw:

```bash
openclaw mcp add google-tag-manager-mcp \
  --url https://honetrue.top/mcp/tag-manager \
  --transport streamable-http \
  --header "Authorization=Bearer gmp_your_code"
```

Or in an MCP client JSON config (see [examples/mcp-config.json](examples/mcp-config.json)):

```json
{
  "mcpServers": {
    "google-tag-manager-mcp": {
      "type": "http",
      "url": "https://honetrue.top/mcp/tag-manager",
      "headers": {
        "Authorization": "Bearer gmp_your_code"
      }
    }
  }
}
```

## Tools (43)

- **Tags, triggers, variables** — List, create, update and delete tags, triggers and variables; built-in variables and folders; templates. - **Containers and workspaces** — List accounts and containers, create workspaces, inspect workspace status and preview. - **Versions and publishing** — List versions, publish workspaces, roll back or undelete versions and set the latest version. - **Google Account** — Connected Google account identity for context.

Full tool list: [references/tools.md](references/tools.md).

## Example prompts

- "List all GTM containers and workspaces in my account."
- "Find tags firing on all pages with a Conversion trigger."
- "Publish workspace "SEO fixes" and produce a preview summary."
- "Create a GA4 configuration tag and a scroll-depth trigger in workspace "v2"."

## Safety

- Write/delete tools require a preview + single-use `confirm_token`; `dry_run: true` previews without side effects.
- Authorization codes are bound to this platform; they cannot be used on other platform endpoints.
- Tokens are encrypted at rest (AES-256-GCM); codes are stored as SHA-256 hashes and can be revoked anytime in the console.
- This skill contains documentation only; the hosted service source code is not included.
