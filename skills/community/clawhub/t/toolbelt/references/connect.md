# Connecting to Toolbelt

Toolbelt is an MCP server. Hosted, it lives at `https://mcp.toolbelt.ai/mcp`; a self-hosted install
serves the same thing at `https://<its host>/mcp`. Sign-in is OAuth: the client opens a browser, the
user signs in, and the client keeps the token. Nothing to copy by hand.

Check first. If `toolbelt_list_namespaces` is in your tool list, you're connected; skip this file.

## Add the server

Use the user's client. Replace the URL for a self-hosted install.

### Claude Code

```bash
claude mcp add --transport http toolbelt https://mcp.toolbelt.ai/mcp
```

Then run `/mcp` in Claude Code and choose **Authenticate** for `toolbelt`.

### Claude Desktop and claude.ai

Settings → Connectors → Add custom connector, URL
`https://mcp.toolbelt.ai/mcp`, then Connect.

### Cursor

Add to `~/.cursor/mcp.json` (or the project's `.cursor/mcp.json`):

```json
{ "mcpServers": { "toolbelt": { "url": "https://mcp.toolbelt.ai/mcp" } } }
```

### VS Code (Copilot agent mode)

```bash
code --add-mcp '{"name":"toolbelt","type":"http","url":"https://mcp.toolbelt.ai/mcp"}'
```

### Any other MCP client

A streamable HTTP server at the URL above, OAuth 2.1 with dynamic client
registration. Clients that can't do OAuth can send `Authorization: Bearer tb_…` with an API token
instead (see below).

After adding it, the user may need to restart the client or open a new session before the tools appear.

## One workspace only

Each workspace also has its own URL, `https://mcp.toolbelt.ai/ns/<workspace-id>/mcp`. Through it the agent works in
that workspace without passing `namespace_id`, and the workspace's saved queries show up as tools of their own. Use
the plain `/mcp` URL to work across workspaces or to create one.

## Accounts

- **No account yet** on the hosted service: the sign-in page makes one. The user enters their email and the 6-digit
  code it sends, or picks **Try without an email** for a trial account they can keep later.
- **Self-hosted**: people sign in the way their install is set up (directory, Kinetica users, SSO). Ask
  the user for their install's URL; don't guess it.

## API tokens (for the owner REST API and headless clients)

Owner-only build steps (semantic model, saved queries, verified answers, recipes) use the REST API with a
`tb_` token. The user makes one in the console: **Connect → Advanced**, or their name at the top right →
**API Tokens**. Then they set it in the environment:

```bash
export TOOLBELT_URL=https://app.toolbelt.ai   # or the self-hosted console URL
export TOOLBELT_TOKEN=tb_...                   # never paste it into chat, files or the workspace
```

`scripts/tb` reads both. Ask the user to set them themselves; never ask them to paste a token to you,
and never write one into a file, a lesson or a timeline record.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| 401 from the server | Not signed in, or the token expired. Re-run Authenticate, or make a new token. |
| Tools listed but every call says not found | Wrong workspace id. `toolbelt_list_namespaces` and pick again. |
| `toolbelt_create_namespace` refused | The connection is scoped to one workspace or uses a limited token. Connect with the bare `/mcp` URL and a full sign-in. |
| A capability says it's off | The install runs without it (no extractor, no vector store, and so on). The message names what's missing; tell the user rather than working around it. |
