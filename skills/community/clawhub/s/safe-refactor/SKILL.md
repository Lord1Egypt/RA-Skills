---
name: safe-refactor
description: >-
  Execute a behavior-preserving refactor with a proof that behavior was preserved: extract, inline, split, move, rename or restructure code whose observable results must stay the same. Use this skill whenever the user says "refactor this", "clean this up without changing behavior", "extract this into", "restructure this module", "rename this across the codebase", "inline this", "split this function/class", or "/safe-refactor" — even if they don't explicitly say "refactoring skill". Do not use for choosing WHAT to refactor (use improve-codebase-architecture) or for changes that are supposed to alter behavior (use plan-and-build).
---

# Safe Refactor

Restructure code while proving that its observable behavior stays the same. If the request also includes behavior changes, do the refactor first and the behavior change afterwards as separate work, so each diff has one intent. The same goes for improvements you notice on the way.

## Workflow

1. **Write the behavior contract**: the observable surface of the code being moved. List public functions or endpoints and their outputs, side effects (writes, events, logs something consumes), error types, and performance where something depends on it. This list defines "preserved"; anything not on it can change.

2. **Check the safety net.** Run `git status` first. If the tree isn't clean, stop and ask the user to commit or stash, because this skill's reverts must not be able to touch their work. Then cite the covering test (`file:line`) for each contract item. Items without one get characterization tests before any restructuring, through [`write-tests`](../write-tests/SKILL.md) if installed (otherwise pin what the code does today and show each test can go red). Small refactors are not exempt.

   If the code can't be tested as it is, the first step may have to be the smallest seam that makes testing possible. Say so.

3. **Lock the baseline.** Run the full suite (single-run mode) and the build, and quote both. If anything is red, stop and tell the user; you couldn't tell your breakage from what was already there.

4. **Plan the steps and get approval.** Each step is one named transformation (extract function, move file, rename symbol, inline variable) that leaves the code compiling and the suite green. Follow the codebase's existing idiom rather than introducing a new pattern. Present the list, ask in the same message whether to commit at each rollback point, and wait. Without a yes to that question, don't commit.

5. **Execute one step at a time.** After each, build and run the tests that cover the contract items it touches, or the full suite if you can't name that set, and always the full suite at a commit point. If a step goes red, make one fix that addresses the error; if it is still red, revert the step and tell the user.

   Revert only the files this step edited. Use `git restore <file>` when the last good state is committed, and undo by hand otherwise, since `git restore` also discards earlier uncommitted steps. Never use `git reset --hard` or `git checkout -- .`.

6. **Verify renames by search.** The compiler can't see strings, configs, reflection, routes, serialized names or column mappings. From the repo root, with no path or extension filter, run `rg -n --hidden --glob '!.git' '<old-name>'` (or `grep -rn --exclude-dir=.git '<old-name>' .`). Justify each remaining hit in one line.

7. **Stop at an assertion change.** If a step breaks a test and the fix would be to change its assertion, expected value or setup, the step changed behavior. Quote the old and new behavior and ask whether the change is intended: "Step 4 moves the rounding point, so multi-line invoices total 109.31 instead of 107.10. Keep the old behavior, or split this into a follow-up?" Only mechanical renames (as in step 6) and import or path updates may touch a test without asking.

8. **Final proof.** Quote the full suite and build. Read the complete diff once, looking for behavior you changed by accident: reordered side effects, a dropped `await`, a wider catch, a changed default, iteration order, a log line something parses. Then report, tagging each line `verified` (observed this session), `inferred` (follows from something observed) or `assumed`:

   ```markdown
   ## Refactor proof
   Contract: <item> → <test file:line> — [verified|assumed]
   Baseline: <quoted suite summary> / <quoted build result>
   Steps: <n>. <transformation> → <quoted result>
   Final: <quoted suite summary> / <quoted build result>
   Rename greps: <old-name> → <hit count>, <justification per remaining hit>
   Left un-refactored: <item> — <one-line why>
   Assumptions: <what breaks if wrong>
   ```

   A result you didn't observe is `not run`.

Commit messages follow the project's convention (its CLAUDE.md, then recent `git log --oneline`); if there is none, use `refactor:` as in [`conventional-commits`](../conventional-commits/SKILL.md).
