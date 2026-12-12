---
name: complexity-reduction
description: Use when a repository has CodeScene, SonarQube, SonarLint, ESLint complexity, radon, gocyclo, RuboCop Metrics, review warnings about high cyclomatic or cognitive complexity, or complexity refactors that risk helper, wrapper, API, or code-size bloat.
license: MIT
metadata:
  author: cow chan
  repository: https://github.com/cowcfj/workhorse-ai-skills
---

# Complexity Reduction

Reduce cyclomatic or cognitive complexity with measurement-driven, scoped refactoring. Work at the approved scope: specific findings, Top-N functions, or an entire high-complexity module. Preserve behavior and public contracts, and avoid crossing architecture boundaries unless the user approves a broader plan.

**Announce at start:** "I'm using the complexity-reduction skill to reduce code complexity."
**Output language:** Always respond in the user's language, including reports, tables, and explanations.

## When to Use

- Static-analysis reports show rising average complexity.
- A reviewer or CI flags specific high-complexity functions or line numbers.
- Preventive maintenance needs a bounded, measurable complexity pass.
- **Not for:** exploratory cleanup, full rewrites, broad architecture changes, or unrelated readability refactors.

## Core Rules

1. **Measure first, never estimate** — establish baseline complexity from actual tool output before editing. Never mentally calculate, guess, or fabricate test or complexity scores; wait for real terminal output after every test, lint, or measurement command.
2. **Name the scope** — choose line-number findings, Top-N functions, or whole-module cleanup before editing.
3. **Stay inside the approved boundary** — whole-module cleanup may split the scoped module, but must not drift into unrelated modules or architecture changes.
4. **One function at a time, verify both** — after refactoring each target function, immediately run relevant tests **and** remeasure that function (or its replacements) before moving to the next target. Never batch multiple functions and measure only at the end.
5. **Behavior stays fixed** — baseline test coverage must exist before refactoring. Run relevant tests before and after each refactor, add focused tests during Pre-Flight when coverage is missing, and stop if tests cannot be safely created.
6. **Do not buy lower scores with bloat** — do not trade a complexity finding for meaningless helpers, wrappers, unused options, public API surface, or unexplained code-size growth.
7. **Project policy wins** — follow the repository's instructions for branch, test, lint, commit, and review workflow.

## Pre-Flight

Before editing:

1. Read repository instructions that define workflow, test commands, and commit policy.
2. Identify the language, authoritative complexity tool, target threshold, and scope mode.
3. Identify and run the relevant baseline tests.
   - If the command is unknown or blocked by environment setup, stop and ask the user.
   - If coverage is missing, write focused baseline tests for the target behavior and verify they pass before refactoring.
   - If tests cannot be safely generated without risking unintended side effects, stop and ask the user for baseline tests.
   - If any baseline test fails before your changes, stop and report the baseline failure.
4. Establish baseline complexity for the target files or functions.

## Scope Modes

- **Line-number findings:** Use when SonarLint, SonarQube, CodeScene, CI, or review comments provide file and line targets (e.g., "Complex Method at L218, L490").
  1. **Skip full-repo scanning** — treat the reported lines as the approved target set.
  2. Read those exact lines and surrounding code to identify function names, boundaries, and source spans.
  3. **Verify line drift** — confirm the current branch still matches the reported findings; if line drift prevents positive identification, report the drift before editing.
  4. Measure only those target functions, then refactor them one by one.
  - **Do NOT** scan the whole repo or write custom measurement scripts when targets are already named.
- **Top-N functions:** Use when the user asks for a bounded queue of the most complex functions. Build the queue from the authoritative tool (or fallback ranking), sorted highest to lowest, and process one at a time.
- **Whole-module cleanup:** Use when the user asks to clean up a high-complexity file or module. Define the boundary before editing: public exports, responsibilities, target files, and relevant tests. Splitting the scoped module is allowed; changing unrelated modules or public API contracts requires explicit approval. When using the fallback script `scripts/measure-js.js` without an authoritative tool, verify that all exported and module-level functions (including concise expression-bodied arrows or non-standard forms) are covered before declaring the module complete; if uncovered functions remain, report a blocker rather than closing on fallback output alone.

## Choose Measurement

Prefer the repository's existing tool or CI command. The authoritative tool owns the scale, threshold, and pass/fail status:

- **JavaScript / TypeScript:** ESLint `complexity`, SonarJS, CodeScene, or the bundled fallback `node scripts/measure-js.js` (resolved relative to this `SKILL.md`).
- **Python:** `radon`, `ruff` / `flake8` complexity rules, or project-provided reports.
- **Go:** `gocyclo`, `golangci-lint`, or project-provided reports.
- **Ruby:** RuboCop `Metrics/*`.

The bundled `scripts/measure-js.js` is an approximate, regex-based cyclomatic ranking aid with zero dependencies. **Never use it to close cognitive-complexity findings** from SonarJS, CodeScene, or CI, and never adapt it into an ad-hoc analyzer for other languages without explicit user approval and tests. Read `references/javascript.md` for usage, patterns, and limitations.

## Workflow

1. Confirm baseline tests pass (or add focused baseline tests in Pre-Flight).
2. Measure baseline complexity for the approved targets using actual tool output.
3. Build the approved scope queue (line-number findings, Top-N list, or whole-module boundary).
4. For each target in the queue, **one function at a time**:
   1. Record current score, line number, target score, complexity sources, intended strategy, anti-bloat budget (expected helpers, API impact, net LoC expectation), and test command.
   2. Refactor only the current target within the approved boundary.
   3. Run relevant tests and inspect actual output. If tests fail, fix the regression; if the failure cannot be traced to the current refactor, stop and report a blocker.
   4. Remeasure the same function (or its replacement functions) using actual tool output — never estimate.
   5. Check the anti-bloat budget (no score-only wrappers, no shifted warnings, no added public API).
   6. If the target is met, checkpoint per repository policy and move to the next approved target.
   7. If not met, adjust the strategy and retry until met or a blocker condition triggers.
5. After all approved targets finish, run final tests, lint, and measurement, and report the final warning count or average with the exact command used and whether the source is authoritative or fallback.

## Target Selection

Set each function's target in this order:

1. User-approved or project-defined threshold.
2. Default `<= 5` for cyclomatic complexity if no per-function threshold exists (unless the tool uses another scale).
3. **Exceptionally high starting score:** if meeting the threshold requires architecture changes, target at least a **20% reduction** on the same tool's scale for this pass, document the remaining complexity, and ask before widening scope.

Stop refactoring a function once it meets its target; do not keep extracting for lower numbers.

## Refactor Patterns

Prefer **in-place restructuring before extraction**: guard clauses / early returns, lookup tables / dispatch maps, and merged duplicate branches reduce decision density without increasing surface area.

When extracting helpers, name them by domain intent (`should*`/`is*`/`has*`, `build*`/`format*`, `handle*`/`process*`). Every extracted helper must do at least one of:

- Express clear domain intent
- Eliminate duplicated conditions
- Centralize an invariant
- Create a meaningful test boundary
- Make the caller read like the business flow

**Anti-bloat gates:**

- Avoid 1-line helpers that only relocate syntax without reducing decision density.
- Pure complexity cleanup must not add public APIs, unused parameters, callbacks, extension points, or response fields.
- If net LoC clearly increases, state the contract, test, or module boundary gained.
- If a complexity warning simply moves into a helper or new file, collapse or change strategy before marking the target complete.
- If the bottleneck shifts from one function to file-level size or function count, split a cohesive submodule instead of adding wrappers.

See `references/javascript.md` for concrete refactoring patterns and anti-patterns.

## Blockers & Rollback

Stop work on the current function immediately when any of these apply:

- Meeting the target requires architecture changes outside the approved scope.
- **Three extraction attempts** fail to reduce complexity sufficiently.
- Tests fail in a way that cannot be traced to the current refactor.
- Baseline test commands are unknown or blocked by environment setup.
- Missing baseline tests cannot be safely written without risking unintended side effects.
- The next useful change touches code outside the approved scope.
- Only fallback regex output is available, while the user needs authoritative CI/tool parity.

**When stopping:** revert only uncommitted changes introduced for the current function, preserve unrelated user changes, report attempted strategies and measured scores, and ask before widening scope.

## Red Flags — STOP

| Rationalization | Reality |
| --- | --- |
| "I can tell the new complexity is 4 by reading the code" | Never estimate. Run the measurement tool and read real output. |
| "I'll refactor all 5 functions first, then measure once at the end" | Batching hides regressions and shifted warnings. Test and measure after every function. |
| "Since I'm in this file, I'll clean up this other messy function too" | Stay strictly inside the approved scope. Log out-of-scope debt separately. |
| "The user said skip tests — it's a pure refactor" | Zero tests means unverified behavior. Add focused baseline tests first or report a blocker. |
| "Two more attempts and I'll force this state machine under 5" | 3 failed attempts or tangled shared state is a blocker. Revert the current attempt and ask before redesigning. |
| "`measure-js.js` says 4, so SonarQube / CodeScene will pass" | Regex cyclomatic != cognitive complexity. Label fallback scores honestly; authoritative CI decides. |

## Subagents

Subagents may assist **only** with read-only analysis (identifying complexity sources, proposing strategies, reviewing diffs). Never delegate parallel code edits; the main agent refactors, tests, measures, and checkpoints one function at a time.

## Success Criteria

- Baseline tests were known and passing before editing (or a blocker was reported before any refactor).
- Scope mode was explicitly named (with line drift checked for line-number findings) and did not expand without approval.
- Every touched function was tested and remeasured with actual tool output right after refactoring (including highest replacement helper complexity if split).
- Anti-bloat checks were explicit: helper, API, and LoC growth were justified, minimized, or rejected.
- Final verification reports the exact command run and labels the measurement source as authoritative or fallback.
- Remaining high-complexity functions or blockers are documented rather than silently ignored.

## References

- JavaScript/TypeScript complexity sources, patterns, and fallback script usage: `references/javascript.md`
