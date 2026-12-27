---
name: plan-and-build
description: Plan-first feature builder - grills the feature until the design is unambiguous, gates on plan approval, then builds it using the repo's existing patterns. Use this skill whenever the user says "build a feature", "add a feature", "implement this feature", "/plan-and-build", "plan and build", "new feature", or pastes a feature spec and asks you to design + implement it - even if they do not name the skill. Do NOT use for bug fixes (use `diagnose`), for a single concrete task whose design is already decided (use `task-executor`), or for discovery-only design stress-testing with no build phase (use `grill-with-docs`, or `design-brief` when the output should be a spec file another skill executes later).
---

# Plan and Build

Take a feature from idea to working code: settle the design with the user, get the plan approved, then build it in the shape the repo already uses.

Two gates hold for every feature, however small: the design questions are settled before planning, and no file is written until the user approves the plan. If the user asks to skip the questions, cut them to the ones whose answers change the design, and still present the plan.

## Phase 1 — Grill

Interview the user until the design is unambiguous. Run [`grill-with-docs`](../grill-with-docs/SKILL.md) first (if installed) and come back here to build when the user can't state the intent in one sentence, the spec uses terms missing from `CONTEXT.md`, or the feature spans more than one bounded context.

- Ask one question at a time with `AskUserQuestion`, 2–4 concrete options, recommended pick first.
- Ask only when different answers lead to different designs. "Should this endpoint be secure?" changes nothing; "When an order loses priority, do we keep who set it and when?" chooses between an audit table and two columns.
- If the code answers it, read the code instead. When the user's description contradicts existing behavior, cite it and ask which wins.
- Settle fuzzy terms ("cancel": soft delete, hard delete or status change?) against the `CONTEXT.md` / `CONTEXT-MAP.md` glossary if there is one, and update the glossary when a term is resolved.

Before planning, each of these is answered by the user, answered by cited code, or explicitly deferred: intent and success signal; request, response and error shapes; entities touched; authorization and tenancy; persistence, indexes and backfill; side effects; concurrency and idempotency; edge cases; observability; and any new package, since none is added without asking.

## Phase 2 — Detect stack and conventions

Find what the plan should reuse, and record it so the user can see nothing is invented:

- Stack and framework, DI wiring, persistence layer and migration tool, validation, mapping and error-response style, folder layout.
- One recent feature slice like the requested one, read end to end from entity to tests and migration. New code matches its shape.
- The test framework the repo's test projects already reference. For a .NET repo with no test project, ask: NUnit (recommended, this skill's house default), xUnit or MSTest.
- Current docs for any pinned third-party API the plan depends on, through a docs MCP server when one is available, because a plan built on an old API shape has to be redone.

Record "none found" for anything missing. If the repo was scaffolded with `dotnet-onion-api` or `nextjs-app-router`, follow that skill's layout and forbidden patterns.

## Phase 3 — Plan

### Design It Twice

Run this only when there is a real design choice the codebase doesn't settle and you can name the axis in one sentence, such as "an `OrderAuditLog` table vs. two columns on `Orders`" or "sync response vs. background job plus status endpoint". Otherwise write a single plan.

Spawn two `general-purpose` agents in one message. Each gets the Phase 1 answers, the Phase 2 findings, the axis and one side to defend, and returns the plan contents below with the case for its side on this codebase, justifying any pattern that has no precedent. Without sub-agents, draft both yourself. Compare them (three things each does better), then present only the plan you recommend, ending with: **"Considered alternative: `<approach B name>`. Rejected because `<one-line reason>`."**

### Plan contents

1. The feature restated in the project's terms.
2. Files to create, grouped by layer, each with its purpose.
3. Files to modify, each with the change.
4. Test plan: test cases by name for each new behavior, and whether each is appended to an existing test class or needs a new one.
5. Migration plan, if the schema changes: name, tables, columns and indexes altered, any backfill and how it's gated, and the line "Migration file will be generated. No SQL, no `dotnet ef database update`, no `ExecuteSql*` calls will be run — the user runs the migration themselves."
6. Pattern reuse table: new code, and the existing example it follows with a path. Justify any row without one.
7. The observable signal that proves each step done: a named test passing, a build exiting 0, a `curl` body.

If a question is still open, go back to Phase 1 instead of presenting. Present in Plan Mode (`EnterPlanMode`, then `ExitPlanMode`) and wait. If the user pushes back, revise and present again.

## Phase 4 — Build

**API changes are test-first.** Write the tests (success, each validation rule, authorization, the Phase 1 edge cases, persistence effects), run them and see them fail for the right reason, then write enough code to pass, then remove duplication. For other work, test wherever the project has a precedent, and say in the plan when a layer has no testable seam.

**Append to existing test classes.** Look for a class covering the unit (`OrderServiceTests.cs`), then one grouped by behavior (`tests/Orders/CancellationTests.cs`), then a per-controller integration class, and reuse its setup, fixtures and `TestCaseSource`s without reordering its tests. Create a class only when none matches, named the project's way; never a `FooServiceTests2.cs`.

**When the code contradicts the plan**, stop and re-plan the remaining steps. Tell the user, and get approval again if the change is material (different files, schema or dependency). A small difference is a line in the report.

**Build the plan and nothing more.** No unrequested options, layers, base classes or cleanup; improvements you notice go in the report. Match the project's formatting, comment only a non-obvious *why*, and leave no `// TODO` without an issue link. New async .NET methods take `CancellationToken ct` last and forward it.

## Phase 5 — Migrations (generate only, never execute)

The user runs every migration. This holds even if they ask you to run it here: decline within this skill and say they can drop the skill for autonomous execution.

- Write the migration file only, following the existing ones. For EF Core, write the migration, its `.Designer.cs` and the model snapshot by hand from the previous migration; don't run `dotnet ef migrations add`. If you can't reproduce the snapshot confidently, stop and ask the user to run `dotnet ef migrations add <Name> -p <project>` and share the generated files.
- Run nothing against the database: no `dotnet ef database update`, `flyway migrate`, `knex migrate:latest`, `alembic upgrade`, `prisma migrate deploy`, no DDL, and no ad-hoc queries, even read-only. If a decision needs data, ask the user to run the query.
- Flag data-loss risk in the report: dropped columns or tables, `NOT NULL` without a default on existing data, and renames that EF Core models as drop and add.

[`migration-safety`](../migration-safety/SKILL.md) (if installed) reviews the generated file.

## Phase 6 — Verify and report

Run the affected test projects and the build. On a failure, fix what the error names and rerun; if the same check fails twice, stop and report the failing output verbatim. Don't delete, skip or loosen a test to get green. A result you did not observe is `not run`.

```
Files created: <paths, or "none">
Files modified: <paths, or "none">
Tests: <quoted summary line from the test runner, e.g. "Passed! 42 tests, 0 failed">
  <N appended to <ClassName>Tests.cs; M new test classes>
Build: <quoted exit status, e.g. "Build succeeded, 0 errors">
Migration: <name, or "none"> — user runs: <exact command>
  <data-loss risk, or omit>
Deviations from plan: <one line each, or "none">
Noticed, not changed: <one line each, or "none">
```

If the finished feature holds a choice that is hard to reverse, surprising and had real alternatives, offer an ADR.

Interview approach adapted in part from Matt Pocock's `grill-with-docs` skill.
