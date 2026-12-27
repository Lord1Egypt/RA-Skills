---
name: design-brief
description: Turn a vague feature idea into an approved design brief — a file recording the intent, every decision made (with why and cost-if-wrong), scope boundaries, exact interfaces, and constraints — that task-executor, backlog-planner, and autopilot then consume as the spec. Produces decisions, not code; nothing is implemented. Use this skill whenever the user says "brainstorm this", "let's design this first", "think through this feature with me", "spec this out", "I have an idea for", "how should we build", "before we plan this", or "/design-brief" — even if they don't name the skill. Not for a task that already has a clear spec (task-executor), a bug (diagnose), or turning a decided design into tasks (backlog-planner). Among the design-first skills this one produces a durable spec FILE and stops — use `plan-and-build` when the same conversation should end in working code, and `grill-with-docs` when an existing plan needs stress-testing against the domain rather than a new brief.
---

# Design Brief

Turn "I have an idea" into a design the user has agreed to, written where the executing skills can read it. The brief records decisions rather than ideas, and this skill never writes code, migrations or prototypes; a feasibility check is a `task-executor` spike.

`task-executor` (a task it classes as architectural), `autopilot` (a hard stop on the same) and `backlog-planner` (an undecided idea) also route here. Friction in existing code, rather than a new feature, belongs to `improve-codebase-architecture`.

## The brief contract

Path: `.claude/design-briefs/<slug>.md` in the project root, where the slug is 2–5 kebab-case words naming the feature. Every brief has these sections in this order. An empty section says `none` and why.

1. **Status** — `DRAFT` or `APPROVED <date>`. Only the user's explicit approval changes it.
2. **Intent** — one line, "this needs `___` so that `___`", plus an observable signal that it worked.
3. **Decisions** — a table: question, decision, why, cost if wrong. Every fork the interview resolved is a row, with the user's reason.
4. **Scope** — in and out, as two lists. "Out" keeps the ideas that didn't make the cut findable without building them.
5. **Interfaces** — exact names, signatures, endpoints, tables and events, as `Produces:` / `Consumes:` lines that `backlog-planner` copies verbatim.
6. **Constraints** — project-wide rules that bind every task (version floors, layering rules, platform targets), one line each, values verbatim.
7. **Precedent** — the existing feature this one follows, with `file:line`, or "no precedent found — searched `<paths>` for `<terms>`".
8. **Considered alternative** — when Design It Twice ran: `<approach B>` — rejected because `<one line>`.
9. **Open questions** — must be empty before `APPROVED`.

## Workflow

### Phase 0 — Anchor

Read the Status and Intent of every file in `.claude/design-briefs/`. If one matches this subject, resume it rather than starting a second brief under a new slug. Read `CONTEXT.md` / `CONTEXT-MAP.md` if present; their terms are canonical, and a conflict with the user's words is the first thing to settle. Write the intent line. If the "so that" can't be filled from what the user said, that is the first question.

### Phase 1 — Read the code before asking

Read the nearest existing feature, entity, endpoint or screen end to end. Record what the code answers with a `file:line` citation and ask only about a possible deviation: "Endpoints here check `requireRole()` in the route file (`src/routes/orders.ts:14`). Is this one different?"

### Phase 2 — Interview

Ask one question at a time with `AskUserQuestion`, 2–4 concrete options, recommended pick first. Ask a question only if different answers lead to different designs. "Should this handle errors gracefully?" changes nothing; "When an order loses priority, do we keep who set it and when?" chooses between an audit table and two columns.

Settle fuzzy words ("cancel": soft delete, hard delete or status change?), test the design with concrete scenarios, and when the user's description contradicts the code, cite the line and ask which wins. Record each answer as a Decisions row as it comes, and ask for the why if none was given.

Areas to settle, unless the code or the user already has: inputs, outputs and error cases; entities touched, new or extended; authorization and tenancy; persistence and backfill; side effects; concurrency and idempotency; edge cases; observability. The interview ends when each is answered by the user, answered by cited code, or explicitly deferred to Open questions, or when further answers would stop changing the design.

If Phases 1–2 show the idea is one change to an existing flow with no fork and no new interface, say so and hand it to `task-executor` without a brief. That is a valid outcome.

### Phase 3 — Design fork gate

Is there a real design choice that the precedent doesn't settle? Name the axis in one sentence ("new `OrderAuditLog` table vs. two columns on `Orders`"). If there is no such axis, there is one design; move on.

**Design It Twice**, when there is an axis: spawn two `general-purpose` agents in one message. Each gets the Decisions table, the Phase 1 findings, the axis and one side to defend, and returns files by layer, interfaces, any migration, a test plan by test name, and why its side fits this codebase better, citing `file:line`. They write no files. Without sub-agents, draft both yourself. Then set out three things each side does better and recommend one, naming the evidence that broke the tie. The winner becomes the brief; the loser becomes the Considered alternative line.

### Phase 4 — Write, present, approve

Write the brief as `DRAFT` with every section filled. Present a short summary (intent, number of decisions, interfaces, alternative, open questions) and ask: approve, change or drop?

- **Approve** — only possible with Open questions empty, even if the user says "sounds good". Set `APPROVED <date>`, report the path and name the next step: one PR-sized change goes to `task-executor` with the brief as its spec, several tasks go to `backlog-planner`.
- **Change** — go back to the phase it belongs to and present again.
- **Drop** — leave the file as `DRAFT` with `Dropped: <reason>` under Status.

A change after approval is a new `DRAFT` revision, with the old decision struck through and the new one dated, so nothing downstream runs on a silently edited spec.

Briefs are project files: git-ignore them or commit them on purpose. A committed brief works as a lightweight ADR.
