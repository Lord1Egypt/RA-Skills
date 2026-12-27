# OneCLI: a tool that wants a key or a token file

The gateway replaces whatever credential a call carries. A tool that will not call
without one needs only a placeholder.

## When Built-In Tools Need Local Credentials

Some tools and integrations check for local credential files (token.json,
credentials.json, API key files, .env entries) before making HTTP requests.
Under the OneCLI gateway, real credentials are injected at the proxy
boundary. You do not need real local tokens.

When a tool fails because a credential file is missing or auth is not
configured:

1. **Do NOT follow the tool's manual auth setup flow.** Do not ask your person
   to create OAuth credentials, go to Google Cloud Console, generate API
   keys, or run browser-based auth. The gateway handles all credentials.
2. **Use the exact path named in the error** (e.g. the path after
   `No token at ...`) and the format the tool expects.
3. **Create a stub file** at that exact path using `"onecli-managed"` as the
   placeholder for all secret values. Match the format the tool expects.
   Set file permissions to `0600`.
4. **Retry the operation.** The HTTP request goes through the proxy, which
   replaces placeholder auth with real credentials.
5. **If the proxy returns `no_service` or `not_in_session`**, show your
   person the link from the error response (its `url`). Once they say
   the service is added, retry.

### Common stub formats

OAuth token (Google Workspace, etc.):
```json
{
  "type": "authorized_user",
  "access_token": "onecli-managed",
  "refresh_token": "onecli-managed",
  "client_id": "onecli-managed",
  "client_secret": "onecli-managed",
  "token_uri": "https://oauth2.googleapis.com/token",
  "expiry": "2099-01-01T00:00:00+00:00"
}
```

API key file:
```
onecli-managed
```

JSON credentials:
```json
{"api_key": "onecli-managed"}
```

The stub only needs to satisfy the tool's format check so the HTTP request
is actually made. The gateway replaces auth at the network level.

Do NOT modify or delete files containing `"onecli-managed"` values.
These are managed by OneCLI.

## Credential Stubs for MCP Servers

Some MCP servers need local credential files to start. Nothing writes them
for you (`onecli run` writes only Codex's own `auth.json`). Files
containing `"onecli-managed"` values are managed by OneCLI. Do NOT modify
or delete them.

If an MCP server won't start due to missing credentials, create stubs
**before** starting it. Use `"onecli-managed"` as the placeholder for all
secret values, with file permissions `0600`. See the guide at:
https://onecli.sh/docs/guides/credential-stubs/general-app

## MCP Servers Through Gateway

When your person asks to use a remote MCP server for a service the gateway
supports, configure it with **no authentication**. The gateway injects
credentials automatically via `HTTPS_PROXY`. If your tool supports
Streamable HTTP MCP servers, point it at the server's URL directly. If it
only supports stdio MCP servers, bridge the URL through a local stdio
process instead. A bridge is third-party code: use one your person already has,
or ask them which one to install. A config entry
with a bare `url` would be silently ignored there, which looks like the
server "not existing" rather than an error. Do NOT use the server's native
OAuth flow or ask for API keys. Use `"onecli-managed"` as the
placeholder for any credential env vars or config fields. The same
error-handling rules apply: if auth fails, show the error's `url`,
so your person can give your session the service.
