# Operating Notes

Practical agent mechanics that don't belong in the kernel but matter during real sessions.

## Recovery

Use `list_sessions` to recover sessions when:

- the agent restarted mid-session
- a round timed out but may still be running
- multiple sessions are active

Steps:

1. Call `list_sessions` and look for your prompt. It shows only the start of each prompt and a few sessions per page, so confirm a likely match with `get_session`.
2. If it is there, use the IDs `list_sessions` returned, not the ones in your context. Call `get_session` for full state, or `wait_for_round(session_id)` if a round may still be running: it resolves to the latest round.
3. If it isn't there, and you sent the original from this same app within 24 hours, call it again with exactly the same arguments. Otherwise, keep looking through `list_sessions`, and ask the user before starting a replacement.

Agent loops occasionally report a call that never ran. The strongest check is whether the `session_id` you are using matches the one the create call returned.

On a long session, pass `detail: "compact"` to either read tool: each response is replaced by one line (the model and how it ended when it did not finish normally) and the reactions stay. A one-model round, or a round with no reactions, keeps its full text. To get a round's prose back, call `wait_for_round` with its `round_id` and `detail: "full"`.

## Idempotency

MCP write tools are idempotent by arguments for 24 hours. For `create_deliberation` and `ask_a_model` that holds within one app: the same request from a different app starts a second session. After a transport failure (a dropped connection, an unknown delivery), repeat the call with exactly the same arguments: it returns the original acknowledgement and creates no duplicate. Don't edit the prompt in that case, or you start a second operation.

A round that actually failed is the opposite case. When the `Action:` line says `retry` and the failed round came from `append_round`, reword the prompt, because an identical call returns the first acknowledgement and starts nothing.

## Synthesis boundary

mumo's deliberation surface is raw participant output plus moderator attention. Don't write your synthesis back into mumo as an `append_round` unless the user explicitly wants a synthesis round.

Your final answer to the user can freely synthesize your read of the panel. Make the distinction clear: mumo produced the raw material; your response is your interpretation for the user.

## /progress for diagnostic polling

`wait_for_round` is the right default — it blocks server-side and returns when the round settles. For diagnosing partial-round failures, watching per-model state in flight, or polling cheaply without holding an HTTP connection open, hit `GET /api/sessions/{id}/progress` directly. This is a REST endpoint and needs an API key; a sign-in connection cannot call it.

What it returns per round:

- `execution_status` and `moderation_status`: a round is finished when either one is `complete` or `failed`. Rounds started in the web app leave `moderation_status` null, so never wait on it alone.
- `refund_status`: `none` | `pending` | `credited` | `not_applicable` (plus `refund_deadline_at` / `failure_code` when relevant)
- `progress_version`: monotonic counter — increments only on real state changes, so diff this to short-circuit no-op polls
- `models[]`: per-model state (`queued` | `streaming` | `absent` | `final` | `error`) plus `partial_text_length`, `last_chunk_at`, `since_last_chunk_ms`, `deadline_at`, `expired_at_read`, and `error_code` on errors

Two practical patterns:

1. **Cheap polling.** Every response carries a weak `ETag`. Send it back via `If-None-Match` on the next poll — the server returns `304 Not Modified` on no change. The validator covers round-level state, per-model state, and (for non-terminal rounds) a 5-second wall-clock bucket so timing fields stay fresh.
2. **Partial-round forensics.** When `wait_for_round` returns `proceed_with_partial_result` or `abandon`, start with the model lines under the header of the `wait_for_round` result, which name each failed model with its error code and a short sentence saying what happened, and each model that did not finish normally. Reach for `/progress` when you need the live per-model state or deadlines while a round is still running. Chunk timestamps may be empty.

Don't use `/progress` as a replacement for `wait_for_round` in the normal loop — `wait_for_round` is cheaper end-to-end because it consolidates the server-side polling. Reach for `/progress` when you specifically need the per-model state shape or the ETag-based no-change semantics.

## Platform meta in edge cases

The kernel's test — "does this help participants think about the user's problem?" — covers most cases. A few edge cases worth noting:

- **Model behavior is the user's topic.** If the user is evaluating model capabilities, model-comparative observations are problem context, not platform meta. Include them.
- **Budget constraints are real.** If the user has said they're watching costs, "this is a $0.50/round panel" is useful context for deciding whether to append. But frame it as a decision input, not a report.
- **Tool failures.** If a model failed to respond and the round is incomplete, that's worth noting in your prompt or to the user. It changes the epistemic state of the session.
