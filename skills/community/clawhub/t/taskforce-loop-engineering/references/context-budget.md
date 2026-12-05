# Context budget and recovery

1. Inspect the installed OpenClaw dispatcher and queue `retry` configuration. New installations use `sessionMaxTicks: 3` and `contextBudget: { softRatio: 0.60, hardRatio: 0.75 }`. Existing explicit tick limits are retained until a reviewed integration upgrade. A package/skill update alone does not update generated workspace files. Hermes does not yet expose the OpenClaw telemetry adapter; do not claim equivalent telemetry protection there.
2. Complete as much of the current milestone as one worker turn allows, checkpointing after each verified sub-step; do not stop after a single small step, because every extra turn repeats planning, acceptance review and scheduling. Request file ranges and filtered results, aim for tool responses below 8 KiB, and save full logs to artifacts. Large task bodies are referenced through `LOOP_TASK_FILE` rather than inlined. These are worker instructions, not a universal cap on tool output or an in-turn token interrupt.
3. Read `LOOP_RESUME_FILE`, the task contract/plans, latest amendment and latest relevant checkpoint. Resolve relative references against its `workspaceRoot`. Read a previous handoff only for outstanding context; newer checkpoints and amendments take precedence. Do not reload complete transcripts or all historical checkpoints.
4. At roughly 60% context use, prepare a checkpoint; at 75%, stop adding work and hand off. If live usage is not available, keep working through the milestone with frequent checkpoints and hand off only when the remaining work clearly will not fit the turn; never invent a percentage. The runner passes the dispatch timeout as `LOOP_TURN_TIMEOUT_MS`; by about 80% of it, stop starting new sub-steps, checkpoint and hand off, because a killed turn loses unsaved work and consumes a runtime recovery attempt while a validated handoff does not. The OpenClaw adapter measures the final prompt after the worker exits from `agentMeta.lastCallUsage.input + cacheRead` against `agentMeta.contextTokens`; aggregate `usage` is not context occupancy. Cache-write tokens are not added again. Missing, malformed or oversized CLI JSON falls back to tick-based rotation. This sample is not a live high-water mark: runtime compaction may already have reduced it.
5. For unfinished work requiring a new session, write a normal progress checkpoint with `task_id`, `loop_run_id`, and `blockers`, then the bounded JSON handoff at `LOOP_CONTEXT_HANDOFF_FILE` using the schema provided in the worker prompt. Include task/run/generation/attempt binding, the checkpoint path, summary, completed and remaining work, evidence, next action, authority, pending external actions and blockers. Keep it under 16 KiB and omit secrets. The runner validates binding and a real checkpoint inside this task's checkpoint directory; missing/malformed/stale evidence stops recovery rather than accepting the task.
6. Verify pending external, paid or destructive actions against durable receipts/reservations before replay. Uncertain outcomes and authority blockers stop automatic continuation, including when the worker exits nonzero. An existing handoff is checked before any retry; malformed or stale handoffs fail closed. A clean handoff never overrides a permission failure. Effective blocked checkpoint reviews are checked before each ordinary dispatch retry and also veto runtime recovery when interruption happens before handoff creation. Ordinary and verification failures with effective blockers remain `needs_human_input`, not development revisions; resolved historical blockers do not. For new checkpoints, record `created_at` from the actual machine clock (UTC) and a task-monotonic safe-integer `sequence` above the known historical maximum; checkpoint IDs and regenerated review timestamps are not ordering evidence. Conflicting or missing chronology preserves unresolved reviews rather than guessing from names. A newer unblocked snapshot with unambiguous chronology can resolve historical blockers. Multi-milestone plans use the same rule within each milestone and count each planned milestone only once. Terminal acceptance may ignore a chronologically later `needs_human_acceptance` project snapshot only if that review independently passes acceptance and carries no materializable deferred gates. The project label alone cannot hide a blocked/revise review; missing blocker details are not proof of broader-project-only governance. Test accepted terminal + later unknown external outcome under ordinary failure (one and multiple attempts), overflow, incomplete turn and exhausted recovery, including the generated dispatcher. The veto must prevent queue re-entry, not merely change the judgement report. A handoff cannot authorize an action. The runner preserves the task id and increments the session generation on a validated handoff or recognized context overflow; it never retries a known runtime interruption in the same session. Exception recoveries use `runtimeRecoveryMaxAttempts`, default 2; exhaustion stops as `runtime_blocked`. Successful validated handoffs with nonempty, previously unseen checkpoint verification rotate without consuming or resetting this counter. Repeated or empty verification stops even if checkpoint/run IDs change. Verification fingerprints are cooperative evidence, not independent semantic proof. Accepted project progress resets the exception recovery counter.
7. Inspect task/run artifacts after each tick. Accepted unfinished project milestones rotate at the soft/hard threshold or tick limit, whichever occurs first; completed tasks are never requeued just because usage is high. Handoffs remain `runtime_interrupted`, not completed. Full worker stdout/stderr stay in per-run/per-attempt logs; bounded tails plus deduplicated diagnostic signatures reach the runner. Signatures are matched across the complete stream before clipping (including split UTF-8 chunks), using the queue's configured patterns; human-action classification retains priority over runtime recovery. CLI JSON parsing is capped at 2 MiB. No protection here guarantees that one tool-heavy turn cannot overflow: worker discipline and the underlying runtime's compaction remain necessary.

Validate with `node scripts/context-budget-self-test.mjs` and `node scripts/openclaw-install-self-test.mjs` in a source checkout. Use disposable queues and mocked workers; do not probe production queues or paid providers for these tests.

### Checkpoint clock preflight

Write `created_at` from the actual machine clock when creating a checkpoint and
choose a task-monotonic safe-integer `sequence` above the historical maximum.
A higher sequence with an earlier timestamp is ambiguous: acceptance intentionally
keeps unresolved reviews effective rather than guessing which clock is right.
The worker prompt includes a package-owned command:

```bash
node /path/to/taskforce-loop-engineering/scripts/checkpoint-preflight.mjs "$LOOP_CHECKPOINTS_DIR" "$LOOP_RUN_ID"
```

This read-only submission check rejects future/missing clocks, repeated sequences
and contradictory ordering in the current run (including unfinished handoffs).
It never rewrites old checkpoints or changes review status. A new truthful
same-milestone revision can close older conflicting snapshots after verification;
never invent or normalize historical timestamps. Passing this preflight is not
business acceptance; `checked=0` is not evidence of progress. Custom adapters can
call `checkCheckpointClocks` from `lib/checkpoint-clocks.mjs`.

Exit codes: `0` clocks are consistent (a missing checkpoints directory reports
`checked: 0`), `1` fix the current run's own new records, `2` usage or read
error, `3` `needsHuman`: an earlier run's record is dated in the future, for
example from clock skew on another host. No truthful new clock can come after
it, so the check skips ordering against it instead of failing every new record.
Do not retry or edit that record; stop and report it as a blocker needing human
repair. Legacy acceptance
semantics and existing human/authority gates are unchanged. Hermes users must
regenerate their installed dispatcher to receive the new instruction.
