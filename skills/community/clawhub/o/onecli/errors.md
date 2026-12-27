# OneCLI: what the gateway refuses with

The gateway's own answers carry `X-OneCLI-Decision` and an `error` code. Find the code
here. An answer with no such header is the API's own.

## When a Request Fails

First classify the gateway error code, not just its HTTP status:

- `manual_approval_denied` ends only that approval request. The request
  was not forwarded. `reason=declined` means the reviewer declined it.
  `reason=expired` means approval expired without a decision. Older
  responses may omit reason. Neither outcome is a permanent policy block.
  Do not automatically retry or bypass approval. If your person asks for edits,
  revise the draft without sending. When your person explicitly asks to send or
  try again, submit a new request through the same gateway, even if the
  content is unchanged. After an expiry, show them the `approve_url` first
  (`onecli status` prints it): that page is where they answer in time.
  When it was one of a group (a list, a batch, or
  several declined or expired together), resend ALL the remaining ones
  together, in parallel, under a new `X-OneCLI-Batch` id, so they come back
  as one card: never one at a time, waiting on each. Each new request requires fresh approval for its
  exact method, URL, and body. Never reuse a previous approval or treat a chat
  message as approval. Do not tell your person to change policy or reconnect
  merely because one approval request was declined or expired.
- `blocked_by_policy` and `blocked_by_default_policy` are actual policy
  blocks. Report the restriction and stop. Do not retry or circumvent it.
- `service_host_mismatch` (421) means the request went to a host the
  service is not bound to (for example a placeholder such as
  `your-domain.my.salesforce.com` copied from documentation). The body's
  `services[].host` is the real host: re-send the identical request to
  that host. Never invent or copy an example hostname. The gateway tells you
  the correct one.
- `multiple_services` (409) means more than one service of your session
  could serve this request: several accounts of one app, or several keys
  that set the same header or parameter on this host (those show
  `provider: "custom"` and their name as `label`). The request was not
  sent. Pick the right one from the body's `services` (ask your person if the
  choice is not obvious from the task) and re-send the identical request
  with the header `x-onecli-service-id: <id>`. Keep sending that header
  for later requests to the same API. The gateway strips it before
  forwarding. A tool that cannot add a header can run as
  `onecli exec --service-id <id> -- <command>` instead: every call it
  makes uses that choice. `onecli services` shows every id. git prints
  the line that pins one, scoped to the repository's URL
  (`git -c http.https://github.com/.extraHeader=...`): a header git sends
  everywhere also reaches the host Git LFS keeps files on, which refuses it.
- `service_not_found` (404) means the `x-onecli-service-id` you sent
  names nothing your session can use on this host. The request was not
  sent. Pick an id from the body's `services` instead. Never guess one.
  An empty list there means your session has no service for this host:
  send the request without the header.
- `x-should-retry: false` disables automatic retries. It does not prohibit
  a new submission your person explicitly asks for after an approval rejection.
- `service_needs_reconnect` (401) means the connected account's saved
  login was rejected by the app (it expired or was revoked), so the
  request was NOT sent and no approval was requested. Do not retry it, and do
  not tell your person to approve anything. Show your person the `url`
  from the error so they can reconnect that account, then retry the same
  request once they confirm. Reconnecting keeps the service and its
  permissions.
- `github_org_access_required` (403) means one GitHub organization (the
  body's `org`) refused the connected account: it has not approved OneCLI
  yet (`reason=approval_required`) or requires SSO sign-in
  (`reason=sso_required`). Only your person, and for approval an owner of
  that organization, can fix it. Do not retry, and never paste GitHub's own
  SSO or authorization links. Tell your person which organization refused and
  why, give them the `url` (it walks them through the fix), and
  retry once they confirm. Requests outside that organization are
  unaffected.
- GitHub through a **GitHub App** connection acts as an installation, not a
  person. List what it can reach with `GET /installation/repositories`.
  Address an organization's repositories under `/orgs/<org>/...` (create
  one with `POST /orgs/<org>/repos`). Never use the personal `/user/...`
  paths (`GET /user/repos`, `POST /user/repos`): an installation cannot
  act as a user, and GitHub refuses them, sometimes with a misleading 403
  "Rate Limit Exceeded".
  gh's GraphQL calls (`gh repo view`, `gh pr create`, `gh issue create`
  and most others) name no account, so with a personal account in your
  session they use it. When gh cannot find a repository that a GitHub App
  of your session serves, run it with the App:
  `onecli exec --service-id <app id> -- gh <command>`.
  A 403 "Resource not accessible by integration" means the app was not
  granted a permission it needs here. GitHub names it in the
  `X-Accepted-GitHub-Permissions` response header (creating a repository
  takes "Repository creation" or "Administration", write). Do not retry:
  tell your person which permission is missing. It is added in the GitHub
  App's settings and then approved by whoever installed it (an organization
  owner, for an organization).
- **Bitbucket Cloud**: the REST API is `https://api.bitbucket.org/2.0/`
  (repositories under `/repositories/<workspace>/<repo_slug>/...`: find
  your person's workspaces with `GET /user/workspaces`, then list one's
  repositories with `GET /repositories/<workspace>`). Clone and push over
  HTTPS as `https://bitbucket.org/<workspace>/<repo>.git` with no
  credentials in the URL: the gateway signs git in. A 403 "Your credentials
  lack one or more required privilege scopes" means the Bitbucket OAuth
  consumer was not granted that scope (creating a repository takes
  `repository:admin` and deleting one `repository:delete`, which OneCLI
  does not request). Do not retry: tell your person which scope is missing. It
  is added on the consumer in the Bitbucket workspace settings, and the
  account is then reconnected. Bitbucket removed its issue tracker: track
  work in Jira instead.
- `not_in_session` means the vault already has a service for this host,
  but your agent session does not include it. Do not retry, and do not ask
  your person to connect the service again. Show them the error's
  `url` as a bare URL on its own line: it opens the session's page,
  where they can add it. Retry once they confirm.
- `no_service` means the vault has nothing for this host. Show your person
  the error's `url` the same way, where they add
  one. Retry once they confirm.
- `credential_unavailable` means your session HAS the service, but OneCLI
  could not read its stored value, so the request went out without it. Do
  not ask your person to connect or add anything. Show them the
  `url` as a bare URL on its own line: it opens the page where they
  re-enter the value. Retry once they confirm.
- `permission_not_set` means your session HAS the service, but nobody has
  set what agents may do with it yet, and the gateway gives nothing until a
  person picks a level. The request went out without the credential. There
  is nothing to connect, and a new session changes nothing. Do not retry. Show your person the `url` as a bare URL on its
  own line: it opens the service's page, where they set it. Retry once they
  confirm: the same session then works.
- `permission_never` means your session HAS the service, but the vault is
  set to never give it to agents, so the request went out without it. That
  is your person's choice, not a fault. Do not retry, and do not look for
  another way round.
  Tell them which service it is (the error's `service_id`) and show the
  `url` in case they want to change it: only they can.
- `claim_required` (403) means your OneCLI account is unclaimed: an agent
  made it, and no person has claimed it yet. Until one does, the gateway
  sends only calls that carry a credential of the account's own, which is
  its Test key's host. Nothing was sent. Do not retry, and do not look for
  another way round. Tell your person once, with the message
  `onecli status` shows: it holds the link they claim with. The error
  itself carries no link. Go on when `onecli status` says the account is
  claimed and the service is connected.
- `cleartext_refused` (403) means the request was plain `http://` and
  would have carried a credential that is not allowed over clear text.
  Nothing was sent. Re-send it to the error's `https_url`. If the
  service only speaks plain HTTP, tell your person: whoever owns the
  credential for that `host` can allow plain HTTP for it.
- `websocket_signing_unsupported` (403) means a WebSocket to the
  error's `host` would have carried your session's AWS credential, and
  OneCLI does not sign WebSocket handshakes. The WebSocket was not opened.
  Do not retry it. Use the service's HTTP API, where OneCLI signs each
  call. If the WebSocket needs no AWS credential, ask your person for a
  session without the AWS service.
- `method_override_refused` (403) means the request asked the service to
  run a different method than the one you sent (an override header or
  parameter). It was not sent. Send it again with the method you mean as
  the HTTP method itself, and without the override.
- `destination_not_allowed` (403) means the error's `host` resolves to
  a private, loopback or link-local address that this gateway does not
  reach. Nothing was sent. Do not retry. Tell your person: only whoever runs
  the gateway can allow internal destinations.
- `upstream_unreachable` (502) means the gateway could not reach the
  error's `host`, or the host closed the connection (the `message`
  says which). Check the hostname first: it may not exist. This is not a
  credential problem, so do not ask your person to connect anything.
- `destination_lookup_timeout` (504) means the name lookup for the
  error's `host` did not answer in time. Nothing was sent, so it is safe
  to send the request again.
- `upstream_timeout` (504) means the service took the request and did
  not answer in time. It may or may not have run. Do not send it again
  blindly: first check whether it took effect, or ask your person.
- `rate_limited` (429) means a policy rule limits how often this may be
  called (the error's `limit` per `window`). The count is the vault's:
  other agent sessions on the vault use it up too. Wait the
  `Retry-After` seconds, then go on. Do not retry sooner.
- `unclaimed_rate_limited` (429) means your OneCLI account is unclaimed
  and has sent all the calls it may this hour (the `message` says how
  many). Nothing was sent. Wait the `Retry-After` seconds, then send
  once. Do not loop. The limit ends when your person claims the account.
- `throttled` (429) means too many refused tokens came from your
  address, and the gateway now refuses it for a while without checking
  anything. Wait the `Retry-After` seconds, then send once, with a valid
  token. Do not loop: a retry before then is refused the same way.
- `unauthenticated` (407 or 401) means the gateway did not take your
  session's token, or you sent none: 407 from the proxy, 401 at the
  gateway's own address. It reads the same whatever the reason. Run
  `onecli status`, which says which. No session: it says how to get one.
  Over: with a key or a sign-in here, `onecli connect` starts a new
  session by itself. With only a token, ask whoever gave it for a new one.
  Inside `onecli run`, tell your person instead: they start the agent
  again. Paused: tell your person, and do not start a new session. Do not
  retry the call.
- `session_over` (401) means your agent session ended or ran out while a
  call of yours waited for approval, or while a connection stayed open. The
  call was not sent. Do not retry it. Run `onecli status`: with a key or
  a sign-in here, `onecli connect` starts a new session by itself. With
  only a token, ask whoever gave it for a new one. Inside `onecli run`,
  your person starts the agent again.
  The OneCLI API answers your session's own token with the same code once
  the session is over.
- `session_paused` (401) means your agent session is paused: what
  started it cannot use its vault now. Nobody ended it. The API answers
  it, and so does the gateway for a call that waited for approval or on a
  connection that stayed open. The call was not sent. Do not ask for a new
  session and do not retry in a loop. Tell your person: the same token
  works again when it can.
- An open WebSocket is closed by the gateway when your session ends, runs
  out or is paused, usually within 10 seconds and at the latest 70 seconds
  after: close code 1008, with `session_over` or `session_paused` as
  the reason. Treat it as that error. Do not reconnect in a loop.
- `service_no_longer_allowed` ends an open WebSocket (close code 1008)
  when a new one would no longer be let through with the service it uses:
  your person took the service out of your session, deleted it, turned it
  off or set it to never, or a rule now blocks it or asks for approval,
  which a WebSocket cannot wait for. It closes usually within seconds of
  the change, and within about two minutes if the gateway was not told. Do
  not reconnect in a loop: run `onecli check` to see what a new
  connection would do now, and tell your person.
- A database connection opened through OneCLI is closed when your session
  ends, runs out or is paused, between two statements or during one (a
  running statement is stopped): a FATAL error, code 28000, that says
  "This agent session has ended or run out" or "This agent session is
  paused", then "OneCLI closed the connection". If an answer was partway
  through reaching you, the connection simply drops with no message. A new
  login with that session's token is refused with the same code and words.
  Treat each as `session_over` or `session_paused`. Do not reconnect on
  your own: the message says what to do, and with no message
  `onecli status` says which it is.
- `approval_no_longer_valid` (403) means the call was approved, but while
  it waited its service was taken out of your session, or the rules for it
  changed, so nothing was sent. The approval (the error's
  `approval_id`) is used up. Do not send it again on your own: run
  `onecli check` to see what the call would do now, and tell your person.
- `use_tls` (407 or 401) means you sent your token over plain HTTP to a
  gateway that takes it over TLS only. Use the `https://` proxy address,
  or the `https://` gateway address for a call that goes to it directly.
- `proxy_not_served` (400) means you sent a proxy request to a port that
  does not take them, and `invalid_proxy_target` (400) means the proxy
  target was not a plain `host[:port]` (a user or password in the URL is
  not accepted). Use the proxy address OneCLI gave you, unchanged, and put
  no credentials in a URL.
- `commit_trailer_failed` (502) means OneCLI could not read a commit's
  body to add your agent's trailer, so it was not sent. Bodies over 10 MB
  are not supported: make the commit smaller.
- `gateway_restarting` (503) means the gateway restarted while your
  request waited for approval. Nobody decided anything. Send it again: it
  needs approval as before.
- `approval_store_unavailable` (502) means the approval service could
  not be reached, so the request was not sent. It is not a denial. Do not
  retry on your own: tell your person, and try again when they ask.
- `bad_gateway` and `resolution_failed` (502) are the gateway's own
  failures, not a credential or policy problem. Retry once after a short
  wait. If it fails again, tell your person the gateway has a problem, and do
  not ask them to connect anything.

For other authentication or connection failures (401, 403, or another
gateway error), open the error's `url` in your person's browser
if you can, with the URL in double quotes (it holds `&`), and always
show it too, unchanged, as a bare URL on its own line. Without one, run
`onecli request <app>` and send your person the line it prints. Retry
once they confirm. If the retry still fails, ask if they need help with
the setup.
