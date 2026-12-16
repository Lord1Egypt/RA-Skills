# Daily browser and concurrent research

## Hand over browser consent and site login

Run `python3 scripts/run_tool.py browser-session status` as soon as the user asks
to find live jobs. Check before reading mode details or investigating browser
code. If a fresh session is needed, use the start procedure below and hand over
as soon as it waits for consent. Every message in this file is said in the user's
language; the English form is the reference, and any reply that they are done is fine.

> In your usual Chrome window, find the connection prompt and click Allow (use the button text it shows). Tell me when you have, and I'll continue the search.

In Chinese:

> 请在你平时用的 Chrome 窗口找到连接提示，点「允许」（以弹窗上的按钮文字为准）。点完回复「已允许」，我就继续找岗位。

Send this connection request by itself and wait for the reply.

If startup says Chrome's remote debugging is off or unavailable, say:

> In your usual Chrome window, open chrome://inspect/#remote-debugging and turn on the option that allows remote debugging (use the wording on the page), then tell me it's on.

In Chinese:

> 请在你平时用的 Chrome 窗口打开 chrome://inspect/#remote-debugging，勾选「允许此浏览器实例进行远程调试」（以页面上的文字为准），然后回复「已开启」。

After their reply, start once as described below and give the consent message if
Chrome asks. Use the actual selected browser and observed button label. While
waiting for the user, leave their window open and keep the search pending.

### When the daily browser cannot be reached

Treat the browser as unreachable when the user has done the steps above, one more
`start` still fails, and the error names no step the user can take. Examples:
the host's sandbox refuses to read the browser's `DevToolsActivePort`, or there
is no daily browser at all (a cloud or isolated sandbox). Stop retrying `start`,
`reset` and probes, and do not work around host permissions. Ask once, with
options, in the user's language:

> I can't reach your usual browser (reason: <the error's reason, one sentence>). How would you like to continue?
> A. Fix the connection and tell me, and I'll try once more
> B. Use only public sources that need no browser; the report lists the job sites not covered
> C. Paste the job description and I'll assess it directly

Do not substitute the host's own web search or document tools for the skill's
recorded sources or for `deliver.py`: they leave no evidence and skip the checks.

With a confirmed site login requirement, keep the page open and say:

> <Site> needs you to log in. In your usual Chrome window, switch to the <Site> page and log in, then tell me and I'll continue there.

In Chinese, for example for BOSS直聘:

> BOSS直聘需要登录。请在你平时用的 Chrome 窗口切到 BOSS直聘页面，点「登录」。登录后回复「已登录」，我就继续在这里找。

Substitute the actual name, such as 猎聘, and link the captured page when available.
When the full check confirms a site needed for the search is logged out, make
this the next message to the user. Wait for the reply before searching other
sources and follow [user-recovery.md](user-recovery.md). If the user
says to skip login, use sources that require no login and name the sites you
could not cover in the report. Use a pasted job description only at the user's
request.

## CDP only, after OpenCLI diagnosis

For browser reads, use a supported CDP connection to the user's daily browser
and profile, retaining that profile's existing login state. Public APIs, AnySearch
and static pages need no browser. AnySearch uses its HTTP API, not CDP.
Use a separate or isolated browser only if the user explicitly requests one;
connection failure does not authorize switching away from the daily browser.
Follow an explicitly selected browser. Verify
browser/profile identity before reading: a host's default may be an isolated
agent browser or an in-app browser. Do not silently use those as the daily browser.
If multiple daily profiles remain ambiguous, ask which one to use.
Never use browser extensions, including ones already installed. The browser
fallback is bundled in job-hunt; no external browser skill is needed. Run the
OpenCLI capability diagnosis first, following
[browser-fallback.md](browser-fallback.md).

1. Reuse an authorized CDP connection to the intended daily browser.
   Verify the transport and browser/profile identity before use.
   Open only task-owned tabs and retain their IDs. Do not read unrelated
   tabs, history, credentials or cookies to establish access.
2. Use the bundled `scripts/browser_cdp.mjs` for diagnosed fallback reads.
   It discovers only the selected Chrome or Edge's `DevToolsActivePort`, creates
   a task-owned tab through browser-level CDP and reads the URL. It closes the
   completed task tab, but hands a login or verification page to the user and
   leaves that page open and visible.
   Select `--browser chrome` or `--browser edge` from the customer's preference;
   it never falls back to another browser. `--endpoint` is only for an explicitly
   selected browser-level WebSocket endpoint. The bundled session service is started by the prepared runtime; no extra
   skill or separately installed service is needed. Do not restart the daily browser or copy a profile to establish access.
3. On supported Chrome (144+), the user enables remote debugging at
   `chrome://inspect/#remote-debugging` and accepts Chrome's connection prompt.
   Start `python scripts/run_tool.py browser-session start` once and wait for
   consent; use `browser-session status` instead of repeated starts while waiting.
   Start it immediately before the first live read, after every question to the
   user is answered: an idle session closes itself after 30 minutes. The 30
   minutes count from the last use, or from the moment the browser accepted the
   connection; time spent waiting for consent is not idle time.
   In WorkBuddy, run that command in its own Bash call with
   `run_in_background: true`; it serves the session and does not exit. Keep the
   returned Bash task running while using the browser. If the call ran in the
   foreground, WorkBuddy moves it to the background at its timeout and the
   session stays up: check `browser-session status` and continue, without
   `stop`, `reset` or another `start`. Its sandbox authorization is bound to
   that task; shell detachment via `&` or `nohup` loses it when the call exits.
   Startup briefly waits for an already authorized handshake. If it still reports
   `waiting_for_consent`, check status once before asking the user to find a prompt;
   an updated `connected` state needs no further manual action.
   If the connection drops, the Bash task ends, or consent expires, stop
   browser work and report the failure. When the user asks to resume in a new
   WorkBuddy chat, run `browser-session reset` before starting one new session.
   A WorkBuddy chat cannot reset a session it started, even after a clean stop.
   The one exception is an idle expiry: when `browser-session status` reports
   `"state":"stopped","reason":"idle_timeout"`, run `browser-session start`
   once in the same chat and tell the user to accept the browser's prompt again.
   A session whose process is gone is treated the same way: the task was
   killed, it crashed or the machine restarted, and `status` reports
   `"reason":"process_gone"`. Nobody stopped it and the browser did not refuse
   it, so run `browser-session start` once in the same chat; no `reset` is
   needed, and `reset` in that chat answers with the same instruction. A stop
   the user asked for, a dropped connection and an expired consent still wait
   for the user.
   Read the reason in the error before telling the user what to do. Only a
   message that itself names `chrome://inspect/#remote-debugging` means the
   setting may be off; a stopped, expired or disconnected session says the
   setting is not the cause, so do not ask the user to enable it.
   An ended session from an older install without a chat ID can be reset from
   the user's terminal. Keep `stop`, `reset` and `start` outside site and job
   retry loops.
   If a command reports that the session state file is unreadable, run
   `browser-session start` once; it clears the damaged file itself and no
   `reset` is needed. A read that fails with `BROWSER_SESSION_UNAVAILABLE`
   carries the session's own explanation; follow it, and do not rerun
   `setup_dependencies.py` for it. `A browser session state change is in
   progress` means another `start`, `stop` or `reset` is running: check
   `status` and try again shortly. A lock left by a killed command is cleared
   automatically.
   Run OpenCLI (including `auth status`) and fallback captures through
   `run_tool.py` so they reuse this connection. Close it with
   `browser-session stop` at the end. Idle sessions expire after 30 minutes;
   browser restarts or disconnections require a new explicit start and consent.
   `status` reports `upstream_connections` as measured: 1 while the one browser
   connection is open, 0 otherwise. It does not count consent prompts.
   The service listens only on loopback, uses a random private endpoint, and
   closes only client-owned tabs; a page handed to the user is released from
   automatic cleanup and survives idle expiry or session shutdown. It never
   reconnects automatically. Edge must expose its selected
   daily profile through a valid debugging endpoint too; do not promise this
   mechanism on every browser or managed machine.
4. OpenCLI is the first extraction route to diagnose. Inspect the installed
   runtime and official help before selecting its CDP endpoint.
   Version 1.8.7 still selects Browser Bridge for ordinary website adapters even
   with `OPENCLI_CDP_ENDPOINT`; upstream commit
   [4e8109b](https://github.com/jackwener/opencli/commit/4e8109b6c84afea5e535a7b9a35bc352d1b92fc2)
   fixes that selection. Re-check newer releases rather than assuming the fix is
   installed. If a website adapter selects Browser Bridge, classify its CDP
   extraction as unsupported and use built-in CDP. Never execute the adapter
   through that bridge, install an extension or patch global OpenCLI core to
   make this route work. Keep the diagnostic and browser evidence.

Chrome's consent is distinct from macOS automation permission. This is minimal
manual setup, not guaranteed zero configuration. Modern Chrome does not honor
legacy remote-debugging flags on the default data directory; do not relaunch the
user's browser with those flags, copy a profile, or export cookies as a shortcut.
Never close the daily browser or the user's original tabs. Close only completed
tabs created for this task; retain any page awaiting user login or verification,
even after disconnecting the tool. Site refusal and login
recovery rules still apply across all tools and survive a connection change.

For pages that fail to load, use [bounded network recovery](network-recovery.md)
before declaring the source unavailable: classify the failure, retry only within
the limit, and check relevant VPN/split-routing evidence when appropriate.

Official references: [Chrome existing-session connection](https://developer.chrome.com/blog/chrome-devtools-mcp-debug-your-browser-session),
[default-profile debugging restriction](https://developer.chrome.com/blog/remote-debugging-port),
[OpenCLI CDP guide](https://github.com/jackwener/opencli/blob/main/docs/advanced/cdp.md).

## Parallelize independent sources

Apply this to all research modes and information sources, including job boards,
company sites, AnySearch, WeChat public accounts, GitHub and relevant articles. Do not run
unneeded sources merely to fill a batch.

- Schedule independent reads concurrently, normally at most **4 in flight** in
  total, with at most **1 per protected site**. Lower limits from a provider or
  the host take precedence. Count individual queries inside AnySearch
  `batch_search` against the total; batch up to available capacity. If batch is
  unavailable, use bounded parallel tool calls. Inspect every success or error.
- Give each browser read its own task-owned tab ID/session. Never share a global
  active page. If a backend cannot reliably isolate targets (including an
  OpenCLI CDP endpoint that automatically picks one page), serialize that backend
  while other independent sources continue in parallel.
- Same-site pagination, dependent detail reads and login recovery are sequential.
  Classify and import a site's current capture before scheduling its next read.
  On refusal cancel queued work for that site and follow user recovery; do not
  switch tools or launch another worker. Already authorized independent sites
  may finish. Existing per-site page, query, row and detail budgets are shared
  across workers/backends, never multiplied by concurrency.
- One coordinator owns budgets and appends journal/import receipts serially as
  results arrive. Give raw captures unique filenames; workers must not append
  to the same journal concurrently. Preserve original outputs, partial failures
  and source identity, then deduplicate findings for the report.

Use native parallel tool calls; extra agents are not required. If concurrency is
not supported, serialize only the affected operations and record that limitation.
Profile reuse does not authorize a new social platform: existing per-consultation
platform authorization and anonymous-source requirements remain unchanged.
