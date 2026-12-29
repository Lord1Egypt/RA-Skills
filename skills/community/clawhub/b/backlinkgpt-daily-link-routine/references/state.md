# State between runs

A scheduled run starts with no memory. Everything it must know lives in BacklinkGPT, so the routine works in a cloud task, a chat app or a container with no disk, and two platforms can share one workspace.

## Where each kind of fact goes

| Fact | Tool | Why there |
| --- | --- | --- |
| A date something must happen ("nudge if silent by", "check placement on", "invoice expected") | `create_reminder` on the engagement or conversation; `list_reminders` with `due: true` each run; `update_reminder` done or snoozed | Shows up in `get_workspace_status` and on the thread in `list_conversations` |
| Deal terms, price, invoice, payment, walk-away for one thread | `update_deal` (its `stage` too); read with `list_deals`, `get_deal` | BacklinkGPT checks placement after a payment and reads it in reports |
| A fact about one engagement ("they only swap with DR 60+", "editor on leave until March") | `create_engagement_note` | Travels with the engagement |
| A label to filter by (`paid`, `swap`, `big-site`, `waiting:user`) | `set_engagement_tags`; `list_engagements` with `tag` | One call finds them all |
| Text reused in many messages (stats line) | `set_snippet` | Updates every waiting message at send time |
| Everything else the routine needs | `set_agent_state` / `get_agent_state` | Any JSON, versioned |

Never keep in agent state what one of the other tools holds: two copies drift.

## Agent state keys (namespace `routine`)

| Key | Value |
| --- | --- |
| `run:<YYYY-MM-DD>:<mode>:<HHmm>` | `{ "startedAt": "...", "status": "done", "spend": 1.84 }`. Claim each scheduled local time as `running` with `expectedVersion: 0`: the write that succeeds owns the run, a refused one means another run already has it |
| `cursor` | the `list_events` cursor of the last run |
| `needs-you` | `{ "reportDate": "...", "items": [{ "n": "LB1", "reportDate": "...", "kind": "reply", "site": "...", "contact": "...", "engagementId": "...", "conversationId": "...", "attemptId": null, "proposedAction": "...", "draft": { "subject": "...", "body": "..." }, "status": "open" }] }` |
| `run-mode` | `{ "mode": "run", "reason": null }` or `{ "mode": "drafts", "reason": "..." }`. Only the switch-on in `backlinkgpt-onboarding` → `references/run-mode.md` writes `run` |
| `run-mode-failures` | how many scheduled runs in a row did not finish, a number |
| `next-up` | a short list of what the next run must do first |
| `guest-slots` | the user's answer about podcasts and interviews: `{ "asked": "...", "appear": true, "speaker": "...", "topics": ["..."] }`. Asked and written only in a chat with the user (`find-link-targets` → `references/sources.md`, section 8) |
| `verdicts` | park and close decisions with one-line reasons ("parked: only swaps with DR 60+"), so later runs don't argue them again |

Always write with the version you read (`expectedVersion`). If a write conflicts, read again, merge and retry. Each value holds at most 64 KB. Split large lists by month (for example `verdicts:2026-12`). Inspect keys with `list_agent_state_keys` and remove one with `delete_agent_state`.

For sourcing, use the rationale tags described in `find-link-targets`. The `manual` total in `get_source_report` combines several methods. Ignore legacy source totals in agent state.

For a valid approval held by a draft-only job, retain the original item and add `"status": "held", "approval": { "by": "<user ID>", "at": "<ISO time>", "reportDate": "<original report date>", "text": "LB1 yes" }`. Preserve linked disclosure items and recheck before execution.

For a reply containing billing data, store both items together under `needs-you`. Keep the actual draft in the reply and the linked disclosure snapshot immutable for that revision. For example:

```json
{ "reportDate": "2026-12-20", "items": [
  { "n": "LB3", "reportDate": "2026-12-18", "kind": "reply", "conversationId": "example", "recipient": "editor@example.org", "draft": { "subject": "Invoice correction", "body": "Please bill Example Ltd." }, "disclosure": "LB4", "status": "open" },
  { "n": "LB4", "reportDate": "2026-12-18", "kind": "billing_disclosure", "for": "LB3", "recipient": "editor@example.org", "fields": { "company": "Example Ltd" }, "status": "open" }
] }
```

Persist each approval independently as `approved`. Keep pending pairs together across runs with their original report date and numbers. The outer date is the latest report date. Skip carried numbers when numbering new items. Replacing either item invalidates both approvals. Follow `approval-by-number.md` before sending.

## What is true

- `get_engagement` (real send times, touch count, conversation ids) and `get_conversation` beat any note. A held draft may already have gone out through the app.
- A "waiting on them" item is never carried forward from state: read the newest message date on the thread every run.
- A message sent or received in the user's own mailbox only exists in BacklinkGPT once logged (`log_manual_touch`), or pulled with `sync_mailbox_thread` when that mailbox is connected. A pitch logged this way has a conversation but no engagement: find it with `list_message_threads` or in `list_inbox_items` with `mailbox: "sent"`, never in `list_engagements`.
