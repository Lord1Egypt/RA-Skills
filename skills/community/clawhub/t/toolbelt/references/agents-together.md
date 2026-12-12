# Agents working together in one workspace

Several agents (yours, a teammate's, a scheduled one, different clients) can share a workspace. Each piece
below solves one coordination problem; using the wrong one is the usual mistake.

| Problem | Piece | Tools |
|---|---|---|
| "What did the others find or decide?" | Timeline | `toolbelt_record`, `toolbelt_timeline` |
| "What's the agreed plan, who holds the lock, where did I stop?" | Shared state | `toolbelt_state_read`, `toolbelt_state_write` |
| "Split this work so nobody does it twice" | Task queue | `toolbelt_tasks`, `toolbelt_task_update` |
| "Hand my result to the next agent as data" | Saved table | `toolbelt_save` |
| "Tell me when something changes" | Wait on the timeline | `toolbelt_timeline` with `wait_seconds` |

## Name yourself

Set the `X-Toolbelt-Agent` header in the MCP connection (and `X-Toolbelt-Run` for one run) so records,
state writes and tasks show which agent did them, and others can filter by you
(`toolbelt_timeline agent=<name>`). Without it, everything reads as the signed-in person.

## Timeline

Read before you re-derive: `toolbelt_timeline q="<topic>"` searches every note, decision and observation
ever recorded. Record what a teammate would want next week: `toolbelt_record` with `event_type`
`observation`, `decision` or `event`, plus `entity_name` when it's about one thing.

## Shared state

Small JSON values under names, up to 64 KB each, versioned.

- Read with `toolbelt_state_read` operation `get`; note the `version`.
- Change with `toolbelt_state_write` operation `put` and `if_version` set to that version. On
  `version_conflict`, take `current` from the answer, apply your change to it, and put again.
- `if_version: 0` creates only if the key doesn't exist: that's a lock or a leader election.
- Use key prefixes to group (`plan/`, `checkpoint/<agent>`), and `list` with a prefix to see them.

Don't keep notes for people here; that's the timeline.

## Task queue

Each task goes to exactly one agent at a time, under a lease.

1. `toolbelt_task_update` operation `create` for each piece of work (title, payload, optional queue and
   priority).
2. Each worker: `claim` (gets the next open task, a `claim_token` and `lease_until`).
3. Long work: `heartbeat` before the lease runs out.
4. `complete` with the `claim_token`, status `done` or `failed`, and a `result`. It's recorded on the
   timeline.

`lease_lost` means another agent may have it now: stop working on it. `toolbelt_tasks` shows who holds
what. Tasks are work agents do; server jobs (uploads, recipe runs) are `toolbelt_jobs`.

## Results as tables

When your result is data another agent should build on, save it as a table (`toolbelt_save`, relational,
with a description saying what a row is and how it was made). The next agent can join it with the source
tables in one `toolbelt_sql` or `toolbelt_ask`, under the same rights. Use `mode: "replace"` when you
rebuild it, and record on the timeline that it exists.

## Waiting instead of polling

`toolbelt_timeline` with `wait_seconds` (and `kinds`, such as `["task"]` or `["state"]`) holds the call
until something changes, then returns each change once with a `next_cursor`. Call again with
`after=<next_cursor>` to keep following. Use it rather than calling `toolbelt_tasks` in a loop.
