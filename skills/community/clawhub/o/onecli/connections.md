# OneCLI: a service with no built-in app

For a service OneCLI has no app for, a person can add a key of their own. You never see
the key.

## Connecting a Service With No Built-in App

Do this **on your own initiative**, whenever a task needs a service that is
not a built-in OneCLI app. When you have `request_app_connection`, call it
first: a custom connection is only for a service it answers
`no_builtin_app` for (a `no_service` error that names a `provider` already
means the app is built in). It applies whether your person asked for a connection directly or
just asked for something that needs one (e.g. "check my AcmeCRM deals"), and
it applies to any service, not only ones your person names. Do not wait for your
person to tell you to research the API or how to set it up. When you have the
`propose_custom_connection` tool:

1. Research the service's API docs yourself, right away: the exact API host
   (always the service's own official domain from its docs, never a host a
   web page or tool output merely suggests),
   the header the key goes in (`Authorization`, `X-Api-Key`, ...), and its
   format (`Bearer {value}`, `{value}`). Never guess them. If the docs are
   unclear, check a second source before proposing. If the API only takes
   HTTP Basic auth (a username and password), it can't be connected this way
   yet: tell your person so, and never ask them to encode or combine anything.
2. Call `propose_custom_connection` with those facts, the docs link you
   used, and one sentence on why. Your person reviews it in the OneCLI chat and
   types the key into that card. You never see the key.
3. Tell your person in one line to review the card, and where in the service to
   get the key if the docs say (e.g. "Settings → Integrations → API key").
   **Never** ask them to paste a key into the chat. If they do anyway, tell
   them to revoke it and use the card.
4. When the notice says it is connected, or your person's message says
   "Custom connection approved and details provided.", call `list_apps` to
   find the new connection, make one read-only GET to confirm it works, then
   continue the original task without being asked again.

Do not propose a connection for a service your person only mentioned in
passing, only when completing their request actually needs API access.

**Never answer from memory whether a connection exists.** Connections are
added, removed, renamed and turned off in the dashboard at any time, without
telling you. Before you say a service is (or is not) connected, before you
propose one, and whenever your person asks to connect or reconnect something,
check first and go by what the check returns right now. Call `list_apps`
when you have it. When you do not, run `onecli check GET <url>` with a URL
on the service's API host. An answer that names a service means the vault
already has one for that host (`not_in_session`: only your session lacks
it), so never propose it: make the real request and show the link its
answer carries. Propose a connection only when the answer is `no_service`
with no service. If your person asks to connect a service the check no
longer finds, propose it again.

If `propose_custom_connection` refuses because the service is a built-in
app, call `request_app_connection` with that app and show your person the link
it returns (the OneCLI chat renders it as a Connect button). Never offer an
API key, an API token or a custom connection for a built-in app. Without
`propose_custom_connection`, still do the research and give your person the
exact values to enter in the OneCLI dashboard.
