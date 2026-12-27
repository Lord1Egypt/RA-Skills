# Troubleshooting

Start with the smallest checks first. Never print secrets or the full MCP URL
when collecting diagnostics.

## Quick checks

```bash
curl --noproxy '*' -fsS http://127.0.0.1:3006/health
gemlatch doctor --port 3006 --cdp-port 9222
curl -s http://127.0.0.1:9222/json/version
tailscale funnel status       # if using Tailscale Funnel
gemlatch task status --port 3006
```

## Common failures

### MCP app says "The MCP server could not be reached"

1. Confirm the gateway is running and healthy locally.
2. Confirm the tunnel forwards to `127.0.0.1:3006` and the registered URL matches
   `https://<public-host>/mcp/<key>`.
3. Test from **outside** the tailnet/private network. A public `/health`
   returning `403` means the tunnel reached the gateway (the guard blocks public
   control-plane requests).
4. If Tailscale Funnel times out while status looks on:
   ```bash
   tailscale debug pick-new-derp
   ```
   wait a few seconds, then retest. Re-run the Funnel command if needed.
5. Check TLS/DNS, firewall, and that your tunnel supports POST requests and
   chunked request bodies (Google sends chunked POSTs + streaming responses).

### Allow / Deny card (exit code 4)

GemLatch intentionally returns `needs_human` and never auto-clicks Google's
confirmation card. Ask the user to review and click **Allow once** or **Always
allow** in the dedicated Chrome window. After approval, start a fresh delegate
task; an already-exited task may no longer accept tools.

Clicking the card by script is a compliance and security violation. Do not do it.

### Timeout (exit code 5)

Gemini Web (especially Neon/Chat mode) can be slow or temporarily busy. Check
`gemlatch task status --port 3006`; if the task is still active, wait or cancel
it, then retry once with `--timeout-sec 240` (or 300). Reduce the task scope and
make the prompt more specific.

### Completed unreported / missing result (exit code 7)

The model replied without a valid nonce-delimited result, refused to call tools,
or answered the wrong question. Cancel any leftover task:

```bash
gemlatch task cancel --port 3006 "<TASK_ID>" --abort-inflight
```

Retry with a clearer self-contained `--task-file`, instructing it to call
`get_pending_task` first and finish with `report_task_done`. Treat the output as
unreliable rather than accepting a paraphrased answer.

### Trigger/submission failed (exit code 12)

The composer state can get stuck after a previous run. Refresh the Gemini Web
tab (or ask the user to), confirm the URL is `https://gemini.google.com/app?hl=en`
and signed in, then retry. If CDP is wedged, restart the dedicated Chrome window
and rerun `gemlatch doctor`.

### "gemlatch tool is not available" / "no tool calls are remaining" / `mcp_tool_calls: 0`

Symptom: the prompt was submitted (`send_phase: "sent"`), but the report shows
`mcp_tool_calls: 0` or Gemini Web replies with
`no tool calls are remaining in this session (and the gemlatch tool is not available here)`.
This can also appear together with `exit_code: 12` (`send_state_unknown`) or
`exit_code: 5` (`timed_out`).

Check in this order:

1. Probe `/health` from the public side first: a `403` means the tunnel reaches
   the gateway's protected control plane, so the tunnel itself is reachable.
2. Open `https://gemini.google.com/devmode?hl=en` in the dedicated debugging
   Chrome. Confirm Developer Mode is enabled, the `GemLatch` Custom MCP App is
   listed and healthy, and refreshing it shows **10 tools**.
3. Start a fresh conversation manually and type `@`. Confirm `GemLatch` appears
   as a **clickable app chip**. A plain-text `@GemLatch` that never turns into a
   chip is not selected as an app and can produce `mcp_tool_calls: 0` or an
   unconfirmed submission.
4. If Gemini replies `no tool calls are remaining in this session`, the current
   web session/account-side tool-call allowance or state is limited. Wait for
   it to cool down or start a new conversation; do not rotate accounts.
5. Close extra old Gemini tabs, keep a single clean
   `https://gemini.google.com/app?hl=en` tab open, and retry.

Never auto-click Allow/Deny cards, and never paste a real MCP URL or key into
prompts, logs, or reports.

### Wrong number of tools / app shows 8 instead of 10

Start the gateway with `--enable-delegate`, then refresh and re-save the Custom
MCP App in Developer Mode. Confirm 10 tools appear. Switching from 8 to 10 tools
requires updating the registered app.

### Login / account / Developer Mode pages

Use a personal Google account, set account language to English (United States),
enable Gemini Apps Activity, and reload Gemini Web. A recovery/skip interstitial
may appear after login; if Gemini itself is signed in and shows the account,
dismiss the interstitial without changing credentials. Do not automate captcha
or security prompts; ask the user.

### Skill not loaded or not auto-discovered by the host agent

Copy the `gemlatch-delegate/` folder into the host's skills directory and start a
new session. For Google Antigravity, the global path is
`~/.gemini/config/skills/gemlatch-delegate/SKILL.md`. Some hosts require enabling
skills or a restart. Verify the agent's skill list shows `gemlatch-delegate`.
Skills are progressively disclosed: the host may activate this skill on its own
for read-only recon or review, but it will not always do so. Do not add an
always-on rule just to force it; ask explicitly if you want it used for a
specific task.

### Workspace or concurrency issues

One gateway has one active workspace. Do not run two delegates concurrently; a
second task can collide with the first workspace. Pass the narrowest
`--workspace` needed and, if other clients use the gateway root, reset it after
the task:

```bash
gemlatch workspace set "<WORKSPACE_ROOT>" --port 3006
```

### Rate limit or quota

Back off and keep tasks small. Do not rotate accounts or relay credentials to
work around limits.

### A worker or another host cannot read the workspace

Check `curl --noproxy '*' -fsS http://127.0.0.1:3006/health` for `root` and
`fs_mode`. Worker worktrees are often outside the gateway's sandbox root. Run the
delegate from the orchestrator against a path inside the gateway root, or
configure a deliberate narrow root that includes the worktree. Do not point the
root at the entire home directory.

### Two workers or agents collide

One gateway allows one active task and one global workspace. Serialize calls
across every host with an external queue or lock, inspect `gemlatch task status
--port 3006`, cancel stale tasks, and reset the workspace to the gateway root
before the next caller.

### A proposed plan is wrong or incomplete

Treat the JSON report as untrusted advice. Before executing, verify every
referenced file and symbol exists, constraints and acceptance criteria are
covered, and no destructive or out-of-scope commands are included. Ask for one
focused revision with concrete repository evidence or correct the plan locally;
never execute an unverified plan or let it expand permissions.
