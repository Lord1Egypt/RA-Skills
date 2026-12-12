---
name: dcc-cua
description: >-
  Default general DCC-CUA route for DCC, browser, form, independent background, and non-DCC UI work. Use for explicit DCC-CUA requests or complex and dependent workflows, including reuse of an existing live process, window, and document. Plan bounded batches, parallelize isolated targets, serialize shared focus, and preserve evidence for resume.
license: MIT-0
allowed-tools: Bash Read
metadata:
  dcc-mcp:
    dcc: python
    layer: infrastructure
    compatibility: Cross-platform routing contract. The current DCC-CUA host is independently released and reached through the official dccmcp CUA forwarding contract; exact platform capabilities remain runtime-discovered.
    version: "0.19.141"
    search-hint: "default general dcc-cua DCC CUA dcc cua our dcc-cua our dcc cua 我们的 dcc-cua 我们的 dcc cua browser form independent background complex dependent workflow existing live process window document arbitrary continuing application project-owned UI control browser DOM exact PID HWND computer use automation task-jsonl mcp-server terminal_task response_projection same process scene instance continuation registry zero"
    tags: "dcc-cua, dcc-ui-control, ui-control, browser-dom, exact-window, computer-use, infrastructure"
  openclaw:
    emoji: "🖱️"
    homepage: https://github.com/dcc-mcp/dcc-mcp-agent-plugins/blob/main/plugins/dcc-mcp/skills/dcc-cua/SKILL.md
---

# DCC-CUA — Project UI Control Router

Use this Skill as the canonical route whenever the user explicitly names
`dcc-cua`, `DCC CUA`, `our dcc-cua`, or `我们的 dcc-cua`.
It is also the default project route for complex or dependent DCC, browser,
form, independent background, and non-DCC application UI work.

## Non-substitution contract

An explicit DCC-CUA request is a hard routing boundary, regardless of whether
the target is Maya, Chrome, a browser, or another desktop application.

- Use the project-owned `dcc-cua` runtime and DCC-MCP `ui-control` surface.
- Never load or call generic Codex/OpenAI Computer Use, the `computer-use`
  Skill, `@oai/sky`, or Browser/Chrome automation plugins for that request.
- Never treat a DCC-CUA runtime, binding, readiness, or permission failure as
  permission to change providers.
- Repair the project route when safely possible. Otherwise report the exact
  blocker and stop.
- Use a generic provider only after the user explicitly retracts the DCC-CUA
  requirement or explicitly requests that provider by name.

This boundary is provider selection, not an authorization bypass. DCC-CUA task
grants, target binding, interruption, and confirmation policy still apply.

## Route attestation

Before the first application-window observation or input, report all four
fields:

```text
provider=dcc-cua runtime=<version> pid=<exact-pid> hwnd=<exact-native-hwnd>
```

The discovery phase is the bounded exception: runtime-advertised
`list_apps`, `list_windows`, and capability/health probes may run with
`pid=unbound` and `hwnd=unbound` because they return metadata only and do not
capture pixels or send input. Once a specific application window is observed
or acted on, exact PID and HWND are mandatory and the attestation above must
be emitted first.

## Runtime preflight

Prefer the shared user installation (`~/.agents/skills`) and the official
`dccmcp` runtime path. Report the loaded Skill path/version and resolved runtime
path when diagnosing setup. If private copies or plugin caches disagree, compare
content hashes and use the owning installer; do not mix their instructions or
overwrite caches. Reload the Agent session after an authorized update.
Use the packaged `scripts/shared_skill_links.py status` to inspect known
user-level copies. After the user authorizes migration, its `link --migrate`
mode retains backups and points the selected agents at the shared installation.

Use the standalone CUA forwarding contract; do not download an arbitrary executable:

```bash
dccmcp cua -- manifest
dccmcp cua -- ping
dccmcp cua -- host-ensure
```

Run `host-ensure` only when installation or repair is authorized. Read-only
manifest and ping calls inspect the independently released `dcc-cua` runtime.
The forwarding command preserves the CUA runtime's own versioning and lifecycle.

For semantic application profiles:

```bash
dcc-cua profiles
dcc-cua profile --id <profile-id>
```

Do not invent a profile ID or unadvertised CLI flags. Runtime-advertised capabilities are authoritative. `dccmcp cua -- <subcommand>` and `dcc-cua <subcommand>` accept the same exact flags.

## Simplified CLI & Closed-Loop ORAV Quickstart

Always execute a real **Observe -> Reason -> Act -> Verify (ORAV)** closed loop. Never execute blind scene scripts or start showcase recordings over uninspected UI: inspect the initial snapshot first, dismiss any startup splash card, welcome dialog, or modal blocker (e.g. Blender's Welcome Splash, Maya's Home/Warning dialog, OBS Safe-Mode prompt), and verify the workspace is clear with a fresh snapshot before continuing.

### 1. Persistent multi-step `task-jsonl` / `mcp-server` session (default for snapshot-dependent actions)

Whenever an action depends on an inspected UI snapshot (clicks, drags, dialog dismissal), keep one `dcc-cua task-jsonl` (or `dcc-cua mcp-server`) connection open from `start_task` through `stop_task` so `observation_id` stays fenced to the exact snapshot you inspected (separate one-shot CLI processes do **not** share an observation fence, so a shifted dialog or layout change can cause a click to land on the wrong control).

The bare `{id,name,arguments}` lines below are the **`task-jsonl`** wire format only. `dcc-cua mcp-server` speaks MCP over stdio, so the same calls must be sent as JSON-RPC 2.0 `tools/call` requests (see the MCP example after this block). Replace `<PID>` and `<HWND>` with the real values returned by `list --on-screen` for the window you are authorized to drive; never copy example identifiers.

```json
{"id":1,"name":"start_task","arguments":{"application_label":"Blender 5.1","surface":"window","target_process_id":<PID>,"target_window_handle":<HWND>,"observation_mode":"pixels_only","allowed_methods":["snapshot","execute_action"],"allowed_actions":[{"action":"click","authorization_category":"raw_input","input_kind":"raw_input","secret_input":false},{"action":"drag","authorization_category":"raw_input","input_kind":"raw_input","secret_input":false}]}}
{"id":2,"name":"dcc_cua_task_call","arguments":{"task_id":"<task_id>","method":"snapshot","params":{"activate_before":false}}}
{"id":3,"name":"dcc_cua_task_call","arguments":{"task_id":"<task_id>","method":"execute_action","params":{"observation_id":"<obs_id>","accessibility_state_id":"","action":{"action":"click","input_kind":"raw_input","intent":"dismiss Blender welcome splash","button":"left","x":<X>,"y":<Y>,"delivery_mode":"foreground"},"capture_after":true,"post_snapshot_delay_ms":120}}}
{"id":4,"name":"stop_task","arguments":{"task_id":"<task_id>"}}
```

MCP (`dcc-cua mcp-server`) equivalent, on one connection from `start_task` to `stop_task` (after the standard `initialize` handshake); every `tools/call` has the same `name`/`arguments` as above:

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"start_task","arguments":{"application_label":"Blender 5.1","surface":"window","target_process_id":<PID>,"target_window_handle":<HWND>,"observation_mode":"pixels_only","allowed_methods":["snapshot","execute_action"],"allowed_actions":[{"action":"click","authorization_category":"raw_input","input_kind":"raw_input","secret_input":false},{"action":"drag","authorization_category":"raw_input","input_kind":"raw_input","secret_input":false}]}}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"dcc_cua_task_call","arguments":{"task_id":"<task_id>","method":"snapshot","params":{"activate_before":false}}}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"dcc_cua_task_call","arguments":{"task_id":"<task_id>","method":"execute_action","params":{"observation_id":"<obs_id>","accessibility_state_id":"","action":{"action":"click","input_kind":"raw_input","intent":"dismiss Blender welcome splash","button":"left","x":<X>,"y":<Y>,"delivery_mode":"foreground"},"capture_after":true,"post_snapshot_delay_ms":120}}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"stop_task","arguments":{"task_id":"<task_id>"}}}
```

Substitute `<X>` and `<Y>` with the target coordinates observed from the `snapshot` response (never hard-coded guesses), and inspect the fresh post-action snapshot returned by `capture_after: true` (or an explicit follow-up `snapshot` call) to confirm the splash card or modal dialog actually closed before proceeding.

Note: Windows `pixels_only` `drag` actions take **two** screenshot-local `path` endpoints (`[{"x":x1,"y":y1},{"x":x2,"y":y2}]`), optional `button` (`left|middle|right`), `duration_ms` (`1..10000`), and `steps` (`1..200`), without `modifiers`.

### 2. One-shot exact-window CLI (for metadata discovery, standalone snapshots & typed checks)

```bash
# 1. Discover exact PID + native HWND (metadata-only)
dccmcp cua -- list --on-screen

# 2. Observe exact window (use --pixels-only for custom GL/Vulkan DCC viewports)
dccmcp cua -- snapshot --pid <pid> --window-id <hwnd> --pixels-only --output before.png

# 3. Standalone one-shot act (no shared observation fence with step 2; prefer task-jsonl above)
#    Substitute <X>, <Y> observed from before.png and <W>, <H> from snapshot.coordinate_space
dccmcp cua -- act --pid <pid> --window-id <hwnd> \
  --action-json '{"action":"click","x":<X>,"y":<Y>,"delivery_mode":"foreground"}' \
  --observation-width <W> --observation-height <H>

# 4. Verify real post-action state:
#    - Always inspect a fresh snapshot to confirm startup splash/modal dismissal in --pixels-only
dccmcp cua -- snapshot --pid <pid> --window-id <hwnd> --pixels-only --output after.png
#    - For UIA/AX-exposed controls, assert an outcome-specific predicate (not just window.exists)
dccmcp cua -- verify --pid <pid> --window-id <hwnd> \
  --expect-json '[{"element":{"selector":{"role":"edit","label_contains":"Name"},"value_equals":"cube_01"}}]'
```

For terminal-controlled plans, use the runtime's `dcc-cua task-jsonl` process.
Agent clients normally keep one `dcc-cua mcp-server` stdio connection. When
targeting a released runtime, inspect `dccmcp cua -- manifest` for
`manifest.core_bridge.terminal_task` before selecting `task-jsonl`, and report
an absent capability instead of assuming that the binary provides it. Both
entry points use the same scoped task service and exact-window guards. The
terminal wire sends one `{id,name,arguments}` JSON object per line and returns
an ID-matched MCP tool result or protocol error. Keep `start_task`, scoped
`dcc_cua_task_call` calls, and `stop_task` on one persistent connection. Check
`result.isError` before consuming `result.structuredContent`. Never carry task
IDs or private session credentials across connections or entry points.
When the installed runtime advertises `dcc_cua_record_task_outcome`, report
each completed task attempt once, including failures, with
`{"success": <boolean>, "elapsed_ms": <unsigned 64-bit integer>}`. The required
duration ranges from zero through `18446744073709551615` milliseconds. Measure
from the start of the agent task through verification, including model calls,
tool execution and waits. An attempt can span multiple `start_task` leases.
Send its outcome once on the reporting connection. Reports add to counters,
so reconcile an uncertain report before retrying it. Additional fields are
accepted and ignored. Read `dcc_cua_metrics` from that connection when comparing
transport or observation costs. The outcome tool updates debug counters and
grants no input authority. An unconfirmed effect still requires application
readback.
When the installed runtime advertises `dcc_cua_record_model_usage`, report
exact Agent Host token counts through it using its `usage` object.
Protocol-byte token estimates remain separately identified in
`dcc_cua_metrics`.

## Unbound discovery and application launch

When the user gives a broad request without a process target, keep the first
stage metadata-only:

1. Use the runtime-advertised `list_apps` to report installed and running
   applications. Use `list_windows` to inspect window candidates when the
   application identity is still ambiguous. Do not take a screenshot, read an
   application UI tree, or send input in this stage.
2. If the user asks to open or test an application, call the runtime's
   `launch_app` with the discovered application identity (or an explicitly
   supplied path) and the task grant that allows app launch. Keep discovery,
   launch, and follow-up calls on one persistent Host connection.
3. Use the returned PID/HWND or a bounded `wait_for_window`/`list_windows`
   lookup for the launched application. Never choose the first window when the
   result is ambiguous; refresh discovery or report the ambiguity.
4. Bind the exact PID/HWND, emit the route attestation, and only then enter the
   normal observation -> one action -> fresh observation loop.

This supports broad requests such as "list available software and test launching one"
(“列出当前可用的软件，打开看看能不能用”) without widening an application session to
the whole desktop. Desktop-wide capture or desktop input remains a separate, explicitly
authorized target.

For any application that may require authentication, inspect whether an
existing session is usable after binding its exact window. If the flow reaches
password, SSO, MFA, CAPTCHA, security, or account-permission UI, stop at that
boundary and hand it to the user. Never enter or copy credentials, tokens,
recovery codes, or session data through DCC-CUA. If the user completes the
login, resume only after a fresh exact-window observation.

## Continuation and exact target identity

A request to continue or resume existing work carries the previously authorized
OS process and application document or scene into the new turn. Inspect the
local task journal for its launch identity, PID, HWND, and document; reattach to
that exact live target and take a fresh observation before acting. A DCC-CUA UI
`session_id`, task ID, or DCC-MCP instance does not identify the OS process.

A zero session-registry count proves only that no matching CUA session was
registered. It does not prove that the application or its window is absent. Do
not launch a replacement or synthesize a process, window, instance, session,
or document identifier. If the same target cannot be reattached, diagnose the
project route and report the blocker. An explicitly requested independent new
task may use a new process or document.

## Execution order

1. Prefer a typed DCC-MCP host tool when it directly expresses the operation.
2. Use DCC-CUA only for the UI behavior that typed host tools cannot expose.
3. If no target is supplied, complete only the bounded discovery/launch stage
   above; do not call window observation or input tools without an exact target.
4. Bind one exact target with process ID and native window handle before any
   application-window observation or input.
5. Open one scoped session with the minimum task grant required for the work.
6. Take a fresh observation before each action that depends on UI state.
7. Act using stable semantic control or DOM references when available.
8. Wait for a typed state transition and verify the real final state.
9. Stop the session on success, failure, interruption, or abandonment.

Continue within the existing task grant until the requested destination state
is verified, or a concrete blocker requires user action. Do not ask again for
authorized steps. An `input sent` acknowledgement is not completion evidence.

For native application menu bars, prefer the negotiated `native_menu_path`
route through `ui_control__act(action="invoke_menu", menu_path=[...])` when a
semantic menu click or Alt mnemonic cannot prove that a popup opened. A menu
invocation invalidates the current observation; honor `verification_required`
and verify the popup or resulting application state with a fresh snapshot.

## Default execution for complex tasks

Use one bounded [decision program](https://github.com/dcc-mcp/dcc-mcp-agent-plugins/blob/main/plugins/dcc-mcp/skills/dcc-mcp/references/backpack-modeling/references/decision-programs.md) for known steps. Read back the result at a dependency, visual decision or commit. Apply this to browser forms, native tools and mixed workflows without waiting for a scripting request.
Schedule independent branches concurrently when their target, input and mutable application state are isolated. An app adapter must explicitly support object-bound gestures before sharing a scene across workers. Each worker keeps its binding, connection, and checkpoint.
On a shared desktop keep the entire focus-dependent sequence together, including mouse-down through release, selection through shortcut, and IME composition through commit. Resume from [verified application evidence](references/CONTINUITY.md) and reconcile uncertain effects before replay.

For the three-backpack example use the [packaged modeling instructions](https://github.com/dcc-mcp/dcc-mcp-agent-plugins/blob/main/plugins/dcc-mcp/skills/dcc-mcp/references/BACKPACK_MODELING.md).
The standalone DCC-CUA plugin exposes the original `dcc-backpack-modeling` skill and its own installed `scripts/run.py`.
For a recorded UI run, use [cua-cli](https://github.com/dcc-mcp/dcc-cua/tree/main/skills/cua-cli) with the same exact-window binding and readback requirements.

For runtimes advertising `response_projection`, keep one persistent CLI
`host-jsonl` or MCP task connection and set `"response_projection":"structured_only"`
alongside `method` for `snapshot` or `execute_action` when structured application
evidence is sufficient. Reuse the returned observation ID on that connection.
Request `full`, or omit the field, when a visual decision needs the native image.
This per-request output choice preserves capture validation and input guards.
An explicit CLI `--output-dir` retains the captured bytes locally.

## DCC-host route

For UI in a registered DCC instance, read [DCC host commands](references/DCC_HOST.md).

## Browser and non-DCC route

For browser or non-DCC application UI, read [browser and desktop binding](references/BROWSER_AND_DESKTOP.md).
For a missing browser extension, explain its benefits and obtain any missing
setup authorization once. Then automatically complete supported installation,
native bridge configuration, exact-tab pairing and the approved verification
test. Reuse existing user authorization and gate methods on the installed
runtime; `unpaired` alone does not block other authorized browser routes.

## Visual Companion (`dcc-buddy`)

When `dcc-buddy-daemon` (or the **DCC Buddy** desktop app) is running, `dcc-cua-host` automatically emits `SessionStart`/`SessionEnd`, `Status(capture)`, `Orav(observe)`, and session-attributed `Interaction` (`type|click|long_press|drag|scrub`) events to the daemon, and performs a synchronous `YieldOverlay` (**15 ms** timeout budget) + `RestoreOverlay` handoff around every `pixels_only` capture so zero-trust screenshots stay clean. On interactive desktops, start the daemon with `dcc-buddy daemon [--skin voxy]` (or `dcc-buddy-daemon [--skin voxy]`) and inspect state with `dcc-buddy status --json` (newer builds that advertise `dcc-buddy ensure` in `dcc-buddy --help` may use `ensure`; released `v0.2.2` exposes `daemon`, `status`, `emit`, and `manifest`). When the daemon is absent or `DCC_BUDDY_DISABLE=1` is set, all client hooks no-op in `< 2 ns` with no legacy fallback overlay. Quick probes (`list`, `ping`, `doctor`) stay silent. Read [Visual Companion & Presence](references/SWARM_COMPANION.md) for `dccmcp components ensure dcc-buddy`, maximized-window ergonomics, 7-status reducer rules, `--skin`, and `dcc-buddy emit` showcases.

- **Headless / Docker / CI / SSH / Cloud VM safety**: When running inside a headless container, CI runner, SSH session, or cloud Personal Agent VM without a local desktop display, **do NOT run `dccmcp components ensure dcc-buddy`, `dcc-buddy ensure`, or start `dcc-buddy-daemon`** (unless the user explicitly asks for `dcc-buddy-daemon --headless` HTTP/SSE state aggregation). All `dcc-mcp-gateway`, `dccmcp`, `dcc-cua-host`, and Python `dcc_mcp_core` hooks carry zero GUI library dependencies and automatically degrade to a `< 2 ns` zero-cost in-memory no-op (or set `DCC_BUDDY_DISABLE=1` to skip even the initial socket probe).

## Target and evidence invariants

- Preserve PID and native window handle in observations and audit records.
- Treat a changed PID, window handle, tab target, or session owner as a fresh
  binding that requires a fresh observation.
- Keep `full` readiness strict. If only an exact-window or typed-browser route
  is independently ready, report that route-specific degraded readiness.
- Honor Escape/user interruption immediately and do not resume without fresh
  authorization and observation.
- Do not expose local usernames, internal package paths, browser profile data,
  credentials, tokens, or unrelated window titles in public evidence.
- Verify success by reading the destination state after the mutation.

## Failure behavior

When DCC-CUA cannot complete the request, report:

1. the exact component/runtime version,
2. the exact target identity that was bound,
3. the failing readiness, capability, permission, or action stage,
4. the last safe observation or typed error, and
5. the safe next repair step.

Do not mention a generic Computer Use fallback unless the user asks for one.
