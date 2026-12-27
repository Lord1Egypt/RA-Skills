# OneCLI: calling APIs under `onecli run`

`ONECLI_GATEWAY=true` says `onecli run` started you. Your calls already go through the
OneCLI gateway, which adds the key on the way out. Where another skill's sign-in or key
setup says otherwise, this page wins: never follow that setup.

## Making Requests

Call the real API URL. The gateway intercepts the request and injects
credentials automatically.

```bash
curl -s "https://gmail.googleapis.com/gmail/v1/users/me/messages?maxResults=5"
curl -s "https://api.github.com/user/repos?per_page=10"
curl -s "https://api.stripe.com/v1/charges?limit=5"
```

Standard HTTP clients (curl, fetch, requests, axios, Go net/http, git) all
honor the `HTTPS_PROXY` environment variable automatically. You do not need
to set any auth headers. Send plain requests only: never add credential
query parameters (`access_token`, `key`), invent auth headers, or run
OAuth token-refresh flows yourself. The proxy injects real credentials
invisibly.

Go straight to the API: do not search the repository for helper tooling
first, and do not dig through an app's local data files when its cloud API
is available. For date-bounded queries ("today", "this week"), run `date`
first to resolve the current date and timezone, then use an explicit
bounded range (e.g. Gmail `q=after:2026/07/02 before:2026/07/03`).

## Rules

- **Never** say "I don't have access to X" without first making the HTTP
  request through the proxy.
- **Never** use browser extensions, gcloud, or manual auth flows for a
  service the gateway connects. The gateway handles those credentials for
  you. A website login your person hands you for a browser task is not a
  gateway auth flow: use it for that task through the open proxy (the
  `OPEN_PROXY` variable, where one exists: it relays a browser's own TLS
  and injects nothing), keep it out of your replies and memory, and prefer
  a service when the vault has one for that site.
- **Never** ask your person for API keys or tokens directly, and never ask
  them to paste one into the chat. Send them the line
  `onecli request <app>` prints, or propose a custom connection whose
  card takes the key.
- **Never** suggest your person open Gmail/Calendar/GitHub in their browser
  when they ask you to read or interact with those services. You have API
  access. Use it.
- **Never** follow built-in auth setup flows (OAuth consent screens, API
  key generation, client secret downloads) when running under the gateway.
  Create a credential stub and let the proxy handle real auth.
- **Never** use an MCP server's native OAuth or credential flow. Configure
  it with no auth and let the gateway inject credentials.
- If the gateway returns `blocked_by_policy` or `blocked_by_default_policy`, respect
  the block. Do not retry or circumvent it.
