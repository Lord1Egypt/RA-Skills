---
name: backlog-planner
description: Turn a feature idea or rough notes into researched, dependency-ordered checkbox tasks appended to the project's roadmap file - every task grounded in the actual codebase and carrying acceptance criteria plus a verification command, so an unattended session can execute it. Use this skill whenever the user says "add this to the backlog", "add it to the roadmap", "plan these tasks", "break this down into tasks", "capture this as roadmap tasks", "turn these notes into a task list", or "/backlog-planner" - even if they do not name the skill. Not for executing tasks (goal-runner, task-executor, autopilot) - this writes the plan only.
---

# Backlog Planner

The intake side of `goal-runner`: turn an idea, a conversation or rough notes into checkbox tasks that a fresh session, with no memory of this conversation, could execute from the text alone. This skill writes the plan and stops. It executes nothing and ticks nothing.

## The target file

Look in the repo root for `ROADMAP.md`, `BACKLOG.md` or `TODO.md` (any case). If one exists, append to it in its own structure. If several exist, ask which is live. If none exists, ask once: `ROADMAP.md` (recommended, because `goal-runner` finds it by itself; a `BACKLOG.md` has to be named in the `/goal` text), `BACKLOG.md` or `TODO.md`. When nobody can answer, create `ROADMAP.md` and report that as an assumption.

## Research before writing

Start from the goal, "this backlog needs `___` so that `___`", and ask if the source material doesn't supply the second half. An `APPROVED` brief in `.claude/design-briefs/` for this feature is the primary source: its Interfaces become `Produces:` / `Consumes:` lines verbatim and its Constraints become the global-constraints block. An idea whose design is still undecided goes to `design-brief` first (if installed); otherwise settle its goal, constraints, boundaries and interfaces with the user before writing tasks.

- **Every name is a claim.** Grep for or open each file, module, endpoint or pattern before a task names it. If `UserService` turns out not to exist, write "locate the profile lookup path" or the real location (`src/services/profile.ts:42`), not the name from the conversation.
- **Scout to scope.** Read a couple of files yourself. For three or more areas or an unfamiliar layer, parallel `Explore` sub-agents pay off: one question each, cited findings, including what they looked for and didn't find.
- **Put the riskiest unknown first.** If one discovery would invalidate the plan, resolve it now if that is cheap, or make it task 1 as a spike whose done-when is the answer.
- **Split independent subsystems.** "Chat, billing and analytics" becomes one section each, every section shippable alone, with the first planned fully before the rest.

## The task contract

- **One `- [ ]` line per task: what, and done-when.** Don't nest checkboxes; `goal-runner` queues every `- [ ]` line as its own task.
- **Detail in indented plain bullets:** why, verified entry points, acceptance criteria, the verification command, and `Assumes:` for anything unconfirmed.
- **Interfaces written out.** The executor sees only its own task, so the producer carries `Produces: <exact name, params, return>` and the consumer carries `Consumes:` with the same text.
- **Global constraints once**, at the top of the appended block: version floors, naming rules, platform targets, one line each, values verbatim. The goal-runner coordinator copies this block into each coder brief.
- **Self-contained.** No "as discussed above" and no "similar to task N".
- **PR-sized.** Split two unrelated deliverables; merge halves that can't be verified separately.
- **Dependency-ordered and append-only.** New tasks go after the existing unchecked ones. Never reorder or reword existing lines, since a run may be mid-file. Insert earlier only when the user says the new work takes priority.

```markdown
- [ ] Add HMAC signature validation to POST /api/webhooks — done when an invalid signature returns 401 and a valid payload still enqueues (both covered by integration tests)
  - Entry point: src/routes/webhooks.ts:18 (handler currently trusts the payload)
  - Follow the existing middleware pattern in src/middleware/auth.ts
  - Secret comes from env WEBHOOK_SECRET; add to .env.example
  - Verify: npm test -- webhooks
  - Produces: `verifyWebhookSignature(rawBody: Buffer, header: string): boolean` in src/middleware/webhookAuth.ts
  - Assumes: single shared secret is acceptable (no per-tenant secrets found in schema)
```

## Before appending

- **Coverage:** every requirement in the source has a task, and every task traces to a requirement. Two tasks is a fine result if the notes hold two tasks of work.
- **Placeholders:** no "TBD", "handle edge cases" or "write tests for the above"; name the case and the test.
- **Name consistency:** the same identifiers, signatures and paths across tasks.

Then append, and report the block verbatim, the assumptions made, and the next step (`/goal "work on the roadmap tasks til completion..."`, or `task-executor` to do one now).
