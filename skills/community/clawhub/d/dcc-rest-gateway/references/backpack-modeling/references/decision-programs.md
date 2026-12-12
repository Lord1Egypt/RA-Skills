# Decision-driven CUA programs

A planner can use ordinary Python to select the next finite batch from the application's observed state. The Agent Host runs the planning code. The existing DCC-CUA connection delivers the declared inputs to its bound window and keeps the agent indicator visible. A later decision can use the effect of the previous batch.

Import `Action`, `Batch`, `AskPlanner` and `run_program` from the installed skill's `scripts/checkpoint_plan.py`. Provide these application-specific callbacks.

| Callback | Contract |
| --- | --- |
| `readback(binding, actions)` | Read the exact process, window and document. Return a `Readback` containing the observed binding, one `Proof` for every requested action ID, and current JSON facts in `state`. Applied and not-applied proofs require evidence. An outstanding input or uncertain effect is reported as in-flight or unknown. |
| `decide(state, completed_batches)` | Use the observed shape, selection, mode or field values to produce a `Batch` of up to 64 named actions. Return `AskPlanner(reason)` at a visual or creative choice. Return `None` when the application evidence meets the task's completion condition. |
| `dispatch(binding, batch_id, actions)` | Translate the declared payloads into already granted calls on the attested DCC-CUA session. Verify their application effects and return a `Readback`. Limit this adapter to the commands required by the task. |
| Optional `state_after(decision_state, applied_actions)` | Predict the decision facts after the application has already applied these actions. The applied subset can span lanes, and retry order is checked independently for each lane. Preserve the expected selection, document mode and other prerequisites unless the verified edits themselves change them. Use stable facts that the adapter can independently read back. |

For a duplication task, a planner can express both the numeric operation and the point where it needs another observation.

```python
from checkpoint_plan import Action, AskPlanner, Batch, run_program

def decide(state, completed):
    if state["copies_at_target"] == 4:
        return None
    if completed or state["selected_meshes"] != state["expected_selection"]:
        return AskPlanner("Inspect the four selected source panels")
    if state["mode"] != "OBJECT" or state["orientation"] != "GLOBAL":
        return AskPlanner("Inspect the viewport mode and transform orientation")
    action = Action("panels.lift", "viewport", {
        "action": "key_sequence", "input_kind": "raw_input",
        "intent": "ordinary_edit", "delivery_mode": "foreground",
        "keys": ["SHIFT+D", "Z", "3", ".", "2", "5", "ENTER"],
    })
    return Batch("lift-selected-panels", (action,))

result = run_program("duplicate-panels", binding, ("viewport",), checkpoint_directory,
                     decide=decide, dispatch=guarded_dispatch, readback=inspect_scene)
```

In this example, the adapter verifies the source identities, expected copy identities and the world-space Z offset. Choose a new scoped directory for each task and document. The coordinator saves each batch and the facts that justified it before input. It compares those facts with a fresh readback before input and again immediately before each dispatch. On resume, it atomically journals the applied proofs as `verified` and the remaining actions as `in_flight` before dispatch, so an interrupted mixed batch is complete on disk. It verifies the applied effects and compares the projected state before sending the remaining actions. Applied actions do not need to form a prefix of the whole batch; retry order is checked separately per lane. Without a projection the original decision facts must still match. After delivery it reads the effects of the whole batch, including previously applied actions. A contradictory readback for a verified action stops the run without replaying that action. An uncertain effect or an unexplained state change stops the run.

For concurrent agents, give each worker its own persistent connection and checkpoint directory. Workers can plan concurrently. Serialize foreground gestures on a shared input desktop. Separate input desktops can execute independently after the real display, PID, window and document bindings are verified. Keep a modal operation, its selection and its commit on the same worker. For text entry, bind the actual focused editor and verify committed Unicode text. A pending IME composition calls for a decision boundary.

The repository Blender checkpoint workflow runs two generated batches against a real application fixture on Windows, macOS and Linux. The first coordinator exits after two delivered edits. The next coordinator checks Blender's objects and input receipts, completes the pending edit and generates a final batch from the updated scene. Consult the workflow report's `checkpoint.program`, `dispatched`, `app_events` and `final` fields.
