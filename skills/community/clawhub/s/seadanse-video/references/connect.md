# Connect Seadanse

The server address is the same everywhere:

```text
https://mcp.seadanse.com/mcp
```

The app opens seadanse.com, the user signs in and approves the connection. There is no key to copy. The user can remove the connection at any time, in the app or on seadanse.com under **Settings → Security**.

## Claude (web, desktop, mobile)

1. Open **Customize → Connectors** (https://claude.ai/customize/connectors).
2. Choose **Add custom connector**, name it `Seadanse` and paste the address.
3. Select **Connect** and sign in to Seadanse.

## ChatGPT (web)

1. Open https://chatgpt.com/plugins, select the plus button, then **Add custom MCP server**.
2. Name it `Seadanse`, paste the address as the **Server URL** and choose **OAuth**.
3. Accept the risk warning and select **Create as a plugin**.
4. Install the plugin and sign in to Seadanse. In a chat, type `@` and pick Seadanse.

A work or school workspace may not allow custom servers; its admin decides.

## Claude Code

```sh
claude mcp add --transport http seadanse https://mcp.seadanse.com/mcp
```

Then run `/mcp` in Claude Code, choose `seadanse` and sign in.

## Codex

```sh
codex mcp add seadanse --url https://mcp.seadanse.com/mcp
codex mcp login seadanse
```

## Cursor

Add this to `~/.cursor/mcp.json`, or to `.cursor/mcp.json` in one project:

```json
{
  "mcpServers": {
    "seadanse": {
      "url": "https://mcp.seadanse.com/mcp"
    }
  }
}
```

Open **Settings → MCP** and sign in next to `seadanse`.

## Other apps

Any app that supports remote MCP servers over Streamable HTTP with OAuth sign-in can use the address above.

## Scripts and CI

Where nobody can sign in through a browser, use an API key from https://seadanse.com/settings/security in the `Authorization: Bearer` header. Keep it in an environment variable or a secret store. Never write it into a project file, a prompt or a chat.
