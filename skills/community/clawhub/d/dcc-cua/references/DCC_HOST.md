## DCC-host route

Combine typed `dccmcp` scene/asset calls with the unified `dccmcp cua --` (or `dcc-cua`) exact-window UI route whenever a DCC task involves startup splash screens, modal dialogs, menus, or interactive viewport gestures:

### 1. Universal exact-window CUA CLI (works on every DCC window without adapter `ui-control` setup)

Prefer a persistent `dcc-cua task-jsonl` / `mcp-server` session whenever an action depends on an inspected snapshot so `observation_id` remains fenced; for standalone inspection or one-shot checks, inspect `before.png` first and substitute the observed target coordinates `<X>`, `<Y>` along with `<W>` and `<H>` from `coordinate_space.width` and `coordinate_space.height` in the `before.png` snapshot result:

```bash
# Discover exact PID + HWND and attest provider=dcc-cua runtime=<ver> pid=<pid> hwnd=<hwnd>
dccmcp cua -- list --app blender.exe --on-screen

# Observe exact window first (detect & dismiss Welcome Splash / modal dialogs before scene ops!)
dccmcp cua -- snapshot --pid 1234 --window-id 5678 --pixels-only --output before.png
# Replace <X>, <Y> with observed target coordinates from before.png, and <W>, <H> with
# coordinate_space.width / coordinate_space.height from the before.png snapshot result
dccmcp cua -- act --pid 1234 --window-id 5678 \
  --action-json '{"action":"click","x":<X>,"y":<Y>,"delivery_mode":"foreground"}' \
  --observation-width <W> --observation-height <H>
dccmcp cua -- snapshot --pid 1234 --window-id 5678 --pixels-only --output after.png

# Run typed DCC-MCP scene/asset operations on the verified host instance
dccmcp list --output toon
dccmcp search --query "export obj" --dcc-type blender --output toon
dccmcp call <slug> --json '{...}' --output toon
```

### 2. Adapter-hosted `ui-control` projection (when `diagnostics.ui_control.status == "available"`)

For a registered DCC instance that exposes the embedded `ui-control` skill, you may also use its CLI projection:

```bash
dccmcp load-skill ui-control --instance-id <instance-id> --output toon
dccmcp ui-control snapshot --instance-id <instance-id> --json '{"session_id":"ui","process_id":1234,"window_handle":5678}'
dccmcp ui-control act --instance-id <instance-id> --json '{"session_id":"ui","control_id":"ok","action":"click","snapshot_id":"<snapshot-id>"}'
dccmcp ui-control act --instance-id <instance-id> --json '{"session_id":"ui","action":"invoke_menu","menu_path":["Window","Arrange","Left"]}'
dccmcp ui-control stop --instance-id <instance-id> --json '{"session_id":"ui"}'
```

Use the same exact instance and session throughout the action chain. Do not
switch to another DCC process because it looks similar.

For occlusion or foreground recovery, follow the router's
[scoped window recovery decision](https://github.com/dcc-mcp/dcc-mcp-agent-plugins/blob/main/plugins/dcc-mcp/skills/dcc-mcp/references/UI_WORKFLOWS.md#scoped-window-recovery).
An independently authorized blocker task never widens the original DCC task.

If the adapter owner configured an integrity-pinned `pixels_only` runtime,
follow the [owned pixels and secondary popup workflow](https://github.com/dcc-mcp/dcc-mcp-agent-plugins/blob/main/plugins/dcc-mcp/skills/dcc-mcp/references/UI_WORKFLOWS.md#owned-pixels-and-secondary-popup-observations)
and the installed runtime schema instead of the semantic action examples above.
Honor that workflow's release gate before using secondary popup fields.
Secondary popup images require an independently enabled owner ceiling, grant
no input authority, and never change the bound main window. Missing capability
or native proof remains a refusal; do not switch input routes.

