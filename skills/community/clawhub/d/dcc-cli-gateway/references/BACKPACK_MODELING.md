# Repeatable backpack modeling

Rebuild the three showcase backpacks as editable geometry in Blender, Maya, or
3ds Max. The installed `dcc-mcp` skill includes the batch runner, recipe,
[native verification guide](backpack-modeling/references/rebuild.md), and
[hard-surface A/B guide](backpack-modeling/references/hard-surface.md) with its
Blender fixture. The [source manifest](backpack-modeling/source.json) pins the
exact DCC-CUA commit and file hashes. Run the bundled files directly from the
skill installation.

For a hand-built demonstration, use the [native UI plan and workflow index](backpack-modeling/references/native-ui.md).
The same guide includes a runnable [Task JSONL modeling and crash-resume example](backpack-modeling/references/native-ui.md#run-the-taREDACTED-SECRET) backed by the bundled [task_jsonl_modeling.py](backpack-modeling/scripts/task_jsonl_modeling.py).
Observe the current modeling context, group known toolbar actions and shortcuts into a bounded CUA plan, and verify each geometry milestone in the application. The installed index compiler takes reviewed operation notes from multiple DCCs and writes a separate version- and mode-scoped knowledge root for each profile.

For batches selected from live application state, read the
[decision-program guide](backpack-modeling/references/decision-programs.md) and
import the bundled [checkpoint_plan module](backpack-modeling/scripts/checkpoint_plan.py).
Provide the task's `readback`, `decide` and guarded `dispatch` callbacks. Resume
with the same program ID, document binding and checkpoint directory so pending
actions are reconciled against application evidence before further input.

The bundled `checkpoint_plan.py` is the exact pinned upstream implementation.
Upstream now contains atomic replay-safety journaling and POSIX directory
durability, so the earlier downstream override is retired. The bundled
regression verifies that an applied proof survives a failed final readback.

### Project a partially applied batch

When verified actions change the facts used to select their batch, provide
`state_after(decision_state, applied_actions)` to `run_program`. Start from the
saved decision state and project only the expected changes from those verified
actions. Preserve every remaining prerequisite, including selection, mode,
orientation and source identities. The next readback must independently match
that projection before the remaining actions can run. Without `state_after`,
the current facts must still equal the saved decision state.

Keep the projection deterministic and read-only. Use the same action IDs and
projection semantics on resume. Do not use the current readback as the expected
state or manufacture applied proofs from the prediction. Report uncertain or
in-flight effects through `Readback`; these require reconciliation before more
input. Consult the bundled decision-program guide for the complete callback
contract and start/resume example.

### Image response projection

Check the runtime manifest for `response_projection` before using this option.
For a `snapshot` or
`execute_action` whose next step consumes an observation ID and structured
evidence, pass `response_projection: "structured_only"` alongside `method`,
outside `params`. MCP replies retain `structuredContent`. Use
`host-jsonl --response-format mcp` when a CLI consumer expects that same reply
shape. Native capture, attachment validation, observation IDs and input guards
still apply. Set `capture_after` when an action needs a post-action capture.
Use `full`, or omit the field, when the planner needs
pixels for a visual decision. The choice is per request on the open connection.
On the CLI, an explicit `--output-dir` retains image bytes locally. A compact
response is an output choice and never substitutes for application readback or
checkpoint evidence.

### Terminal task entry point

Agent clients normally keep one `dcc-cua mcp-server` stdio connection open.
Terminal scripts can keep one `dcc-cua task-jsonl` process open instead. When
targeting a released runtime, use `dccmcp cua -- manifest` and require
`manifest.core_bridge.terminal_task` before selecting `task-jsonl`. Report an
absent capability instead of assuming the binary provides it. Both entry points
share the tool names, scoped task IDs, observation IDs, exact-window guards,
and cleanup of the same DCC-CUA task service.

Call `start_task` once with the exact PID/HWND and bounded scopes, then send
`dcc_cua_task_call` requests and `stop_task` on that same connection. The
terminal wire is one `{id,name,arguments}` JSON object per line, with one
ID-matched reply carrying either `result` or `error`. Check `result.isError`
before reading `result.structuredContent`. Keep application readback and
checkpoint reconciliation independent of the transport. A compact image
response never replaces fresh evidence from the application, and a visual
decision still needs native images.
If the runtime advertises `dcc_cua_record_task_outcome`, report each completed
task attempt once, including failures. Its required fields are `success` as a
boolean and `elapsed_ms` as an unsigned 64-bit integer from zero through
`18446744073709551615`. Measure the whole attempt through verification,
including model calls, tool execution and waits. One attempt can span several
`start_task` leases. Send its outcome once on the reporting connection.
Additional fields are accepted and ignored. Reports add to counters, so
reconcile an uncertain report before retrying it. Use `dcc_cua_metrics` for
connection-scoped transport and observation counters. A compact image response
or an outcome report never replaces fresh application readback and checkpoint
reconciliation.
Report exact Agent Host token counts through `dcc_cua_record_model_usage`
with a `usage` object. Keep measured model usage separate from the protocol
token estimates in `dcc_cua_metrics`.

From a writable workspace, use Python 3.10 or newer and replace the example
script path with the installed path. Choose a new output directory.

```bash
python "/path/to/installed/dcc-mcp/references/backpack-modeling/scripts/run.py" --help
python "/path/to/installed/dcc-mcp/references/backpack-modeling/scripts/run.py" blender --executable blender --output backpack-build
```

For Maya, use `maya` with `mayapy`. For 3ds Max on Windows, use `max` with
`3dsmaxbatch`. Use the full executable path if the binary is outside `PATH`.
Follow the bundled host-specific instructions and check the saved
scene and its independent reopen receipt before reporting completion.

Run the hard-surface guide's commands from the bundled recipe directory so
its `scripts/` paths resolve in this installation.

```bash
cd "/path/to/installed/dcc-mcp/references/backpack-modeling"
```

For a recorded application UI run, follow the project-owned
[cua-cli skill](https://github.com/dcc-mcp/dcc-cua/tree/main/skills/cua-cli).
Keep one authorized exact-window task for delivery and confirm the result with
application readback. If delivery is uncertain, inspect that document before
sending further input.
