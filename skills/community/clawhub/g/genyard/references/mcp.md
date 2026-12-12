# Use the Genyard MCP server

The Genyard MCP server, at `https://mcp.genyard.ai`, does the work of `geny` as tools of your agent app. Each tool describes itself. Use this file when one of these conditions occurs:

- `geny` has no binary for this system.
- You have no shell.

The setup is complete when the person is signed in to the server. Then tell the person that Genyard is ready, and use the Genyard tools in place of `geny`.

## You have a shell

Run the command of your agent app yourself. The person only approves.

| Agent app | Command |
|---|---|
| Claude Code | `claude mcp add --transport http --scope user genyard https://mcp.genyard.ai` |
| Codex | `codex mcp add genyard --url https://mcp.genyard.ai` |
| Gemini CLI | `gemini mcp add --transport http --scope user genyard https://mcp.genyard.ai` |

Cursor and VS Code have no command here. Add the entry to `mcpServers`, and keep the other entries:

- Cursor: `"genyard": { "url": "https://mcp.genyard.ai" }` in `~/.cursor/mcp.json`.
- VS Code: `"genyard": { "type": "http", "url": "https://mcp.genyard.ai" }` in `.mcp.json` at the root of the workspace.

The agent app loads a new server when a session starts. Then the person signs in:

- Claude Code: tell the person to start a new session, type `/mcp`, select `genyard`, and sign in.
- Codex: the add command starts the sign-in, so run it in the background. It prints a sign-in URL: give it to the person, and wait until the command ends. If it ends with no sign-in, run `codex mcp login genyard` in the background in the same way. Then tell the person to start a new session.
- Gemini CLI: tell the person to start a new session, type `/mcp auth genyard`, and sign in.
- Cursor: tell the person to open the settings of Cursor, find `genyard` in the MCP part, select **Connect**, and sign in.
- VS Code: tell the person to sign in when VS Code asks.

For a different agent app, do the steps of the section "You have no shell".

## You have no shell

The person adds the server in the settings of the agent app. Give the person these steps in simple words, one step at a time:

- Claude (the website or the desktop app): open **Customize** (or **Plugins**), then **Connectors**. Select **+**, then **Add custom connector**. Type the address `https://mcp.genyard.ai`, select **Continue**, then **Add**. Select **Connect** and sign in. On a Team or Enterprise plan, an Owner adds the connector with the same address in **Organization settings**, then **Connectors**, then **Add**, then **Custom**, then **Web**. Then the person selects **Connect** on the Connectors page.
- ChatGPT, on the web: open **Plugins**, select **+**, then **Add custom MCP server**. Type the name `Genyard` and the address `https://mcp.genyard.ai`, and select **OAuth**. Select **I understand and want to continue**, then **Create as a plugin**. Install it, sign in, and select **Genyard** in a chat. Genyard can generate only on the Business, Enterprise, and Edu plans. If ChatGPT does not let the person add it, an admin of the workspace must add it.
- A different agent app: in the docs index of `SKILL.md`, find the Agent quickstart, read its `.md` page, and give the person the steps of that app. If the page does not name the app, tell the person to add a remote MCP server with the address `https://mcp.genyard.ai` in the settings of the app, and to sign in.
