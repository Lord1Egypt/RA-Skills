---
name: setup-demoly
description: Connect an AI agent to Demoly (demoly.ai) so it can create launch videos and product demo videos directly, through Demoly's MCP server. Signs in with the user's Demoly account (OAuth) in claude.ai, Claude Desktop, ChatGPT, Claude Code and Codex, or uses a Demoly API key where sign-in is not available. Use when the user wants to connect, set up, install, or configure Demoly in an AI app or MCP client, add a Demoly API key, or fix a Demoly connection that fails with 401 or 403.
---

# Set up Demoly

Demoly's MCP server lets the agent plan a video, start it, and fetch the download links without leaving the chat. It uses the user's own Demoly account and credits, with the same plan rules as the website. This Skill connects it once; after that, `product-demo-video` and `launch-video` use the Demoly tools.

The server URL is `https://demoly.ai/api/mcp` (Streamable HTTP).

## 1. Check whether it is already connected

If tools named `get_account`, `plan_video`, `start_video`, `get_video` and `list_videos` from a Demoly server are available, call `get_account`. If it returns the plan and credit balance, Demoly is connected; tell the user and stop.

## 2. Connect by signing in (recommended)

Most apps sign in to Demoly in the browser: the user adds the server URL, a Demoly page opens, they sign in and choose **Allow**. No key is copied anywhere. The Demoly page lists what the app may do (see credits and videos, create videos that spend credits, stay connected); creating videos needs that access, so tell the user to allow it.

Give the user the steps for their app:

- **claude.ai or Claude Desktop**: Settings > Connectors > Add custom connector. Name it Demoly, paste the URL, then choose Connect and sign in.
- **ChatGPT**: turn on developer mode, then add a connector with the URL and sign in when asked. Plans and workspace settings decide whether custom connectors are available.
- **Claude Code with the Demoly plugin installed**: the plugin already adds the server. Run `/mcp`, select the Demoly server (listed as `plugin:demoly:demoly`) and choose Authenticate. Do not add a second server.
- **Claude Code without the plugin**: run the command below, then run `/mcp`, select `demoly` and choose Authenticate.

  ```bash
  claude mcp add --transport http demoly https://demoly.ai/api/mcp
  ```

- **Codex with the Demoly plugin installed**: the plugin already adds a server named `demoly`. Run `codex mcp login demoly` and sign in. Do not add a second server.
- **Codex without the plugin**:

  ```bash
  codex mcp add demoly --url https://demoly.ai/api/mcp
  codex mcp login demoly
  ```

- **Other MCP clients** (Cursor, Gemini CLI and others): add a remote HTTP server with the URL. If the client supports MCP sign-in, it opens the Demoly page; otherwise use an API key (step 3).

You may run the Claude Code or Codex command for the user if they ask; the browser sign-in is always theirs to do. The user can see and disconnect connected apps at https://demoly.ai/app/settings/api.

## 3. Connect with an API key (scripts, CI, clients without sign-in)

1. The user signs in at https://demoly.ai, opens https://demoly.ai/app/settings/api and chooses "Create API key". They name it after the tool and computer it is for and leave "Read only" off (a read-only key cannot create videos).
2. They copy the key. It starts with `dy_sk_` and is shown only once.
3. They set `DEMOLY_API_KEY` in their own shell profile (for example `export DEMOLY_API_KEY=...` in `~/.zshrc` or `~/.bashrc`) and open a new terminal. Give them the line with a placeholder; let them paste the key themselves.

**Never ask the user to paste the key into the chat, and do not repeat, store or log it.** If they paste it anyway, tell them to revoke that key on the same page and create a new one, because the chat transcript now contains it. Do not write the key into project files or commit it.

Then add the server with the key as a Bearer token. With the Demoly plugin installed, its server stays unauthenticated; in Claude Code the user can turn it off in `/mcp`, and in Codex they can use the plugin's `demoly` server name for the block below instead of adding another, so the tools are not listed twice.

Claude Code (in a terminal where `DEMOLY_API_KEY` is set):

```bash
claude mcp add --transport http demoly https://demoly.ai/api/mcp --header "Authorization: Bearer $DEMOLY_API_KEY"
```

Codex, in `~/.codex/config.toml`:

```toml
[mcp_servers.demoly]
url = "https://demoly.ai/api/mcp"
bearer_token_env_var = "DEMOLY_API_KEY"
```

Other clients: the header `Authorization: Bearer <key>`, using the client's own way of reading an environment variable where it has one. Never put the literal key in a command.

## 4. Restart and verify

Most agents pick up a new MCP server only in a new session. Ask the user to restart their agent or start a new chat (in Claude Code, `/mcp` shows whether `demoly` is connected), then call `get_account` and report the plan and the credit balance.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| The app says it can't reach the server, or asks to sign in again | The sign-in was not finished, was denied, or the app was disconnected in Demoly's settings. Connect again and choose Allow. |
| The Demoly page says "Can't connect this app" | The sign-in link expired or was already used. Start again from the app. |
| 401 `UNAUTHORIZED` with an API key | The key is wrong, revoked, or the variable was empty when the server was added. Check `echo ${DEMOLY_API_KEY:0:6}` prints `dy_sk_`, create a new key if needed, add the server again. |
| 403 `API_KEY_REQUIRED` | A website login token was used instead of an API key or sign-in. Connect by signing in, or use a `dy_sk_` key. |
| 403 `INSUFFICIENT_SCOPE` | The key is read-only, or the app was not given permission to create videos. Create a key with "Read only" off, or disconnect the app and connect again. |
| 402 `INSUFFICIENT_CREDITS` | Not enough credits. Point the user to https://demoly.ai/pricing. |
| Tools do not appear | The agent was not restarted, or the server was added in a different project or profile. |

Do not state prices or credit amounts yourself; `get_account` and https://demoly.ai/pricing are the sources.
