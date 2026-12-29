# Connecting an agent to BacklinkGPT

The plugin includes the remote MCP server at `https://backlinkgpt.com/api/mcp` and ten skills. Check the existing connection with `get_workspace_status` before suggesting setup. If it works, confirm the selected workspace with the user.

## Sign in

The user chooses the client and signs in directly. Never install another plugin, add a server, change permissions or ask for credentials on their behalf.

- In **Claude web or desktop**, select BacklinkGPT in Connectors and choose Connect.
- In **Claude Code**, open `/mcp`, select the bundled BacklinkGPT connection and sign in.
- In **ChatGPT**, open the BacklinkGPT listing in the directory and connect it.
- In **Hermes with this plugin** (its skills are named `backlinkgpt:<skill>`), the plugin brings the server. The user runs `hermes mcp login backlinkgpt` in a terminal, in the profile that has the plugin, and starts a new session. Hermes then asks before every BacklinkGPT tool call, reads included.
- In **Codex, OpenClaw, Hermes without the plugin and other remote MCP clients**, use the client's connection settings. The [setup guide](https://backlinkgpt.com/docs/mcp-server) covers other clients and headless setup.

OAuth uses dynamic registration. For a manual connection, choose streamable HTTP and OAuth, leaving client ID and secret empty. The user selects a workspace and reviews the requested access on BacklinkGPT's consent screen. If the client lacks OAuth support, the workspace owner can review the alternatives in the guide.

## Check the connection

Call `get_workspace_status` again. If it shows the wrong workspace, stop and ask the user to reconnect to the intended one. The other BacklinkGPT skills are bundled with this one and load the same way. No extra installation is needed.
