---
name: plan-architecture
description: Plans where each rule lives and where module boundaries go for a new layer, data format, tool or refactor. Use when designing a new module or format, adding a second kind of something, splitting a large module, renaming a concept, or when the same rule is copied in several places.
---

# Plan architecture

Most structural trouble is a rule that lives in two places, or a boundary drawn before anyone used it. Plan so each
rule has one owner, callers go through it, and the next real extension is cheap. For a small script a paragraph in your
reply is enough.

## The work

- **One owner per rule**, with enough information to enforce it. Validate sizes, ranges and formats where data enters
  the system (the request schema, the loader). Choose the owner of an input stream (a request, a connection, a drag)
  when it starts and keep it until it ends.
- **Route every real caller through the owner.** Fix a bug where its rule lives; move callers that copy the behaviour
  to the owner and delete the copies.
- **Change all callers at once** and delete the superseded path in the same change. A rename changes public
  identifiers too (routes, flags, config keys, event names, column and saved-field names).
- **Name by role**, not after the first user, machine or vendor ([write-clean-code](../write-clean-code/SKILL.md)).
- **Record the decision** where the project records architecture; if nowhere, add a short dated note to the README.
  If the options differ in ways that matter to whoever decides, settle that first with
  [decide-with-evidence](../decide-with-evidence/SKILL.md), if installed.

## Traps

- To stop callers bypassing a shared building block (a UI component, an API client), add an automated check (a lint
  rule, a search in CI, a test) with a deliberate violation that must fail it. Measure what it costs in the project's
  checks, and write down the reason for each exception. A page or test table that renders the block in every state (for
  a UI: rest, hover, focus, disabled, long labels) turns drift into a visible failure.
- When shared data changed, exercise reload, recovery, rollback and export, whichever apply
  ([make-saves-durable](../make-saves-durable/SKILL.md)).
- Historical notes and refusal fixtures may legitimately name old versions.

## Done when

The plan names: reference outputs or saved fixtures that protect behaviour across the change; a concrete input or
interleaving that could break the boundary, run through the real path for each kind; the cost of any new lint or
mutation check; and where the decision is recorded. Performance targets, if any:
[measure-performance](../measure-performance/SKILL.md).

## Read more

- [references/kinds-and-boundaries.md](references/kinds-and-boundaries.md): when a shared building block is involved,
  a second kind of something arrives, or a large module may need splitting.
- [references/compatibility-policy.md](references/compatibility-policy.md): when a rename or format change raises the
  question whether old identifiers or files are still read.
