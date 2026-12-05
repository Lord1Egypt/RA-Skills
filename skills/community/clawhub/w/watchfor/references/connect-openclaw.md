# Connect OpenClaw to the WatchFor MCP server

Server: `https://watchfor.io/api/mcp` (Streamable HTTP). `initialize` and
`tools/list` work without credentials, so the Gateway can connect and list
the tools before signing in; only tool calls need a sign-in or a key.

OAuth facts: OAuth 2.1 with dynamic client registration and PKCE (S256);
scopes `read`, `write`, plus `offline_access` for a refresh token. Access
tokens last 1 hour, refresh tokens 14 days and rotate on every use. Approved
apps are listed, and revocable, in WatchFor under Account settings ->
Security -> Connected apps.

## Option A - the WatchFor plugin (server + skills)

```bash
openclaw plugins install clawhub:@watchfor/openclaw
```

Then sign in: open the OpenClaw Control UI, go to the **WatchFor** plugin
page and choose **Sign in** under **Accounts** (or **Settings -> MCP**), and
approve WatchFor's consent screen. From a terminal, run
`openclaw mcp login watchfor` instead. Start a new session to pick up the
tools.

## Option B - the MCP server only, with OAuth

```bash
openclaw mcp set watchfor '{"url":"https://watchfor.io/api/mcp","transport":"streamable-http","auth":"oauth","oauth":{"scope":"read write offline_access"}}'
openclaw mcp login watchfor
openclaw mcp doctor watchfor --probe
```

`login` prints a sign-in link; approve WatchFor's consent screen in the
browser, where you choose read or read-and-write access. `offline_access`
asks for a refresh token, so the sign-in survives the 1-hour access token.
If the browser runs on another machine and can't reach the loopback
callback, finish with the `--callback-url` or `--code` command that
`login` prints.

The same entry in `~/.openclaw/openclaw.json`:

```json
{
  "mcp": {
    "servers": {
      "watchfor": {
        "url": "https://watchfor.io/api/mcp",
        "transport": "streamable-http",
        "auth": "oauth",
        "oauth": { "scope": "read write offline_access" }
      }
    }
  }
}
```

**Shared Gateway.** The sign-in belongs to the Gateway, so everyone who can
message the agent acts with that WatchFor account and its role. To give each
person their own WatchFor sign-in, set `"identity": "per-requester"` inside
`oauth` and configure `gateway.publicOrigin`; each person then connects from
their own chat.

## Option C - API key (headless Gateways, CI)

1. A human creates a key in the WatchFor dashboard under Settings -> API
   keys (`read` or `write` scope, bound to one organization, shown once).
2. Put it in the Gateway's environment, for example in `~/.openclaw/.env`
   (or `$OPENCLAW_STATE_DIR/.env`) as `WATCHFOR_API_KEY=wf_live_...`. Keep it
   out of the chat and out of committed config.
3. Save the server so the config holds only the variable name:

```bash
openclaw mcp set watchfor '{"url":"https://watchfor.io/api/mcp","transport":"streamable-http","headers":{"Authorization":"Bearer ${WATCHFOR_API_KEY}"}}'
openclaw gateway restart
openclaw mcp doctor watchfor --probe
```

A key in the plugin's place: the `mcp set` entry overrides the plugin's
OAuth definition of the same `watchfor` server; `openclaw mcp unset watchfor`
returns to it.

## Checking and removing

- `openclaw mcp status --verbose` - what is saved, and whether OAuth still
  needs authorization.
- `openclaw mcp probe watchfor` - connects and lists the tools.
- `openclaw mcp logout watchfor` - clears the stored sign-in; revoke the app
  in WatchFor as well if you no longer use it.
- `openclaw mcp tools watchfor --exclude 'delete_*'` - on a saved server
  entry (options B and C), hides tools you don't want this agent to have.

Docs: <https://watchfor.io/docs/api/mcp> ·
<https://watchfor.io/docs/api/authentication>
