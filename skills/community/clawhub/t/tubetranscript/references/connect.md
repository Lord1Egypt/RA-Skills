# Connect TubeTranscript

Two ways. Start with the free one unless the user needs timestamps or SRT/VTT.

| | Free: MCP server with a sign-in | Pro: API key for the script |
|---|---|---|
| Account | Free account with a verified email | Pro plan |
| Gives | Plain-text transcripts (`get_transcript`), YouTube comments and channel videos | Timed segments: timestamps, `?t=` links, SRT/VTT; works in any shell and in CI |
| Sign-in | In the browser (OAuth); no key to copy | Key from the dashboard, kept out of the chat |

Allowances for each plan: https://tubetranscript.io/pricing?utm_source=agent-skills&utm_medium=tubetranscript

## Free: connect the MCP server

Server URL: `https://tubetranscript.io/api/mcp` (Streamable HTTP, OAuth). Give the user the steps for their agent.
They run the commands in their own terminal and sign in in their own browser.

- **OpenClaw**:

  ```bash
  openclaw mcp set tubetranscript '{"url":"https://tubetranscript.io/api/mcp","transport":"streamable-http","auth":"oauth"}'
  openclaw mcp login tubetranscript
  ```

  `login` prints a sign-in URL; it works while the Gateway runs. The user can also ask the agent to connect in a
  direct chat, or use Sign in under MCP in the Control UI. Check with `openclaw mcp probe tubetranscript`. The tools
  then appear as `tubetranscript__get_transcript` and so on.

- **Claude Code**: if TubeTranscript is installed as a plugin, the server is already declared: run `/mcp`, choose it
  and Authenticate. Otherwise:

  ```bash
  claude mcp add --transport http tubetranscript https://tubetranscript.io/api/mcp
  ```

  then start a new session, run `/mcp`, choose `tubetranscript` and Authenticate.

- **Cursor**: add this to `~/.cursor/mcp.json` (or `.cursor/mcp.json` in the project), then click **Connect** next to
  the server in Cursor's MCP settings:

  ```json
  { "mcpServers": { "tubetranscript": { "url": "https://tubetranscript.io/api/mcp" } } }
  ```

- **VS Code** (Copilot agent mode): add this to `.vscode/mcp.json`, then **Start** the server and sign in when asked:

  ```json
  { "servers": { "tubetranscript": { "type": "http", "url": "https://tubetranscript.io/api/mcp" } } }
  ```

- **Claude (claude.ai, desktop)**: Settings → Connectors → Add custom connector, paste the server URL, then Connect.

- **Any other MCP client**: add a remote (HTTP) server with the URL above and sign in when the client asks. No header
  or key goes into the configuration.

What the user sees in the browser:

1. Sign in, or create a free account. A Google sign-in counts as a verified email.
2. Verify the email if the page asks: open the link it sends in the same browser; the connection continues.
3. Choose the team and click **Allow**.

Rules of the free connection: free connections are limited per inbox (`name+tag@` counts as `name@`) and connected
apps per free team, and only the team's owner can connect a free team. The agent may need a new session before the tools
appear.

## Pro: API key for the script

The bundled script reads the key from `TUBETRANSCRIPT_API_KEY`, else from `.env` in the current directory, else from
`~/.config/tubetranscript/credentials` (outside any project, so it is never committed).

1. Pro users create a key at
   https://tubetranscript.io/dashboard/api?utm_source=agent-skills&utm_medium=tubetranscript
2. **Do not ask the user to paste the key into the chat.** The user stores it themselves, in one of these places:
   - **OpenClaw**: under `skills.entries.tubetranscript` in `~/.openclaw/openclaw.json`, as `apiKey` (a SecretRef
     such as `{ source: "env", provider: "default", id: "TUBETRANSCRIPT_API_KEY" }` keeps it out of the file). It is
     injected into the environment for the agent run only.
   - **Any shell**: `export TUBETRANSCRIPT_API_KEY=...` in the terminal that starts the agent.
   - **The credentials file**: one line, the key, in `~/.config/tubetranscript/credentials`, readable by the owner only
     (`chmod 600`).
   - **`.env`** in the project: only if `.env` is listed in `.gitignore`. Check it and say so if it is not.
3. Run the script again. Exit code 2 again means the key is missing, mistyped or revoked.

To remove a key, delete it from where it was stored and revoke it in the dashboard. To remove a free connection,
disconnect the app under Security settings in the TubeTranscript dashboard (OpenClaw: `openclaw mcp logout
tubetranscript`).
