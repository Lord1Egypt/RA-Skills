<!--
  ⚠️  DO NOT EDIT, auto-generated from skills/shippo/references/sign-in.md by scripts/build-clawhub-bundle.js
  Edits here will be overwritten on the next sync.
  To change this content, edit the canonical source and re-run the sync script.
-->

# Sign-in

How a user connects and signs in to Shippo's hosted MCP server, and what to do when the Shippo tools are missing.

---

## If the Shippo tools are not available

The four Shippo tools (`shippo_list_tools`, `shippo_describe_tool`, `shippo_read_execute_tool`, `shippo_write_execute_tool`) come from Shippo's hosted MCP server at `https://mcp.shippo.com`. A client may load these skills before the server is connected, and offer the tools only once it is.

Before you treat the tools as missing:

- If your client loads tools on demand, search for the Shippo tools by name first.
- If the client shows the Shippo server as still connecting, wait and look again.
- If the Shippo tools are missing in this turn although the user has connected Shippo, ask them to send the request again and mention Shippo (in ChatGPT, type **@Shippo**, or open the **+** menu in the message box and select **Shippo**) before you treat the server as not connected.

If you still cannot find them, the Shippo MCP server is not connected in this session. The user may not have signed in yet; the server may also not be added, or may be turned off.

1. Tell the user that the Shippo MCP server is not connected, so you cannot reach Shippo. If the client reports an error for the server, pass the error on.
2. Give them the step for their client from the list below. If you cannot tell which client this is, give the "Any other MCP client" step.
3. Ask them to ask again once the server is connected.

Do not try to reach Shippo another way: no REST calls, no `curl`, no scripts, and never ask for a Shippo API token. Never answer a question about the user's Shippo data (rates, tracking status, labels, addresses) from a web search or from memory while the tools are missing: say that Shippo could not be reached.

---

## Sign in, by client

The server uses per-user Shippo OAuth. The user signs in once with their own Shippo account in the browser; there is no API key to copy.

- **Claude Code:** run `/mcp`, select the Shippo server, and complete the sign-in in the browser. From a shell: `claude mcp login <server name>`; the Shippo plugin's server is named `plugin:shippo:shippo-mcp`.
- **Claude apps (claude.ai, Desktop, Cowork):** open **Customize > Connectors**, find the Shippo connector and select **Connect**. On Team and Enterprise plans an Owner adds the connector first, under **Organization settings > Connectors**; each member then connects their own account.
- **ChatGPT and Codex:** in the Codex CLI, run `codex mcp login shippo`. In the ChatGPT desktop app, open **Settings > MCP servers** and select **Authenticate** next to the Shippo server; in the IDE extension, open the gear menu, then **MCP servers**, then **Authenticate**. In ChatGPT on the web, open the **Plugins** tab, install the Shippo plugin and connect it with your Shippo account.
- **Google Antigravity:** in the Antigravity App, open **Customizations > Installed > MCP Servers** and select **Authenticate** next to the Shippo server, then paste the authorization code shown after sign-in into **Enter authorization code**. In the Antigravity CLI, run `/mcp`, select the Shippo server marked `[Auth Needed]` and choose **Authenticate** (or open `/plugin`, expand the Shippo plugin under **Installed** and choose **Sign in**), then paste the code.
- **OpenClaw:** with the Shippo plugin, open the plugin's page and select **Sign in** under **Accounts** (the server is `shippo-mcp`). For a Shippo server you added yourself, open **Settings > MCP** and select **Sign in** for it. From a shell on the machine that runs the Gateway, while the Gateway is running: `openclaw mcp login <server name>`.
- **Any other MCP client:** open the client's MCP server settings, add `https://mcp.shippo.com` as a remote server if it is not there yet, and sign in to it.

After sign-in the four tools become available. Some clients show them only after a new message or a restart. There is nothing to refresh or rotate. A client can still ask the user to sign in again, for example when the authorization session has expired; they sign in the same way. If the client says the Shippo server needs authorization again, or reports `"OAuth bearer rejected by Shippo"`, sign in again the same way.
