---
name: regression-hunt
description: >-
    Find what a change can break in the code that did NOT change — trace a diff, branch, commit
    range, or named feature outward through callers, consumers, shared state, and contracts,
    rank the concrete regression scenarios by blast radius, and prove or clear each one with an
    observed test run. Zero regressions is a valid outcome. Use this skill whenever the user says
    "look for regressions", "what could this break", "did this change break anything",
    "regression check", "impact of this change", "blast radius", "what else uses this", "is
    anything else affected", or "/regression-hunt" — even if they don't name the skill. Not for
    reviewing the diff's own quality (code-review) or a bug already observed (diagnose).
---

# Regression Hunt

Start from a change and look outward, for the lines that didn't change but behave differently because of it. The quality of the changed lines themselves is `code-review`'s job, and a refactor planned as behavior-preserving belongs to `safe-refactor`.

## Evidence rules

- A caller found by search or LSP is a fact. One you expect from a name is a hypothesis; label it.
- "Looked and found none" is a result, recorded per symbol with its search: "`formatDate` — no other callers; grep `formatDate\b` across `src/` and `tests/`: 1 hit, the definition."
- `confirmed` needs a test or run that failed **because of this change**, quoted. Reading the code never confirms anything.
- `suspected` names the evidence still missing. `cleared` names the reason.
- A run you didn't observe is `not run`. A green suite with no tracing proves only what the suite already asserted.
- Zero regressions is a valid result when the report lists what was traced and run.

## Workflow

### Phase 1 — Resolve the scope and inventory the change

The scope is the dirty tree (`git diff` plus `git diff --staged`), a branch (`git diff <base>...HEAD`), a range or SHA, or a feature name resolved through `git log --grep` and file paths. Ask once if nothing resolves. Use read-only git: no checkout, stash or reset.

List every changed **surface**, specifically enough to name what changed: "`OrderService.list(includeArchived)` default went from `true` to `false`", not "changed `OrderService`". These regress silently, so they go first:

| Surface | Why it hides |
| --- | --- |
| Renamed or removed symbol, route, column, key, event name | string-keyed and dynamic callers don't fail at compile time |
| Changed default value, sort order, null/empty handling, exception type | callers keep compiling and get different answers |
| Changed signature, return shape, serialized format, enum members | consumers outside this repo, fixtures, and stored data |
| Changed shared state: DB schema, cache key, config/env name, feature flag | read by code that never imports the changed file |
| Changed timing: sync→async, added await, reordered side effects | races and ordering assumptions in callers |

### Phase 2 — Trace the blast radius

For each surface, search the whole repo for the name as a word (source, tests, configs, SQL, templates, OpenAPI files) and use LSP references where available. Then look for the uses a search on the symbol misses: string keys, reflection, template variables, SQL text, i18n keys, env names, job and queue names, CLI flags. For a rename, search for the **old** name everywhere, including non-code files. Read each hit far enough to say whether the change reaches it.

Trace shared state separately from imports: who else reads the column, key, flag or event this change writes, and who writes what it reads.

Rows already stored are callers too. When the change adds or tightens a comparison, validation or gate, count the stored values the new code treats differently (case, leading or trailing whitespace, NULL, legacy formats), with an aggregate query and never row contents. A non-zero count is a candidate: `<gate> → <N rows with shape X> → those users are refused`. With no database you may query, list the count under Not traced.

With more than 5 surfaces, or callers in 3 or more layers, spawn one read-only `Explore` sub-agent per surface group, all in one message. Give each its surfaces and the evidence rules, and tell it not to edit or spawn agents. Judge every hit they return yourself. Below that size, trace inline.

### Phase 3 — Name the candidates

Turn each reached caller into a scenario, or clear it:

`<what changed> → <who depends on the old behavior, file:line> → <observable wrong outcome>`

For example: "`formatDate` now returns ISO → `exportCsv.ts:44` splits on `/` → the date column exports empty for every row." A caller with no wrong outcome you can name is cleared, with the reason ("passes the argument explicitly, `billing.ts:12`"). Rank by blast radius, with money, auth, deletion, data migration and anything user-facing at scale first.

### Phase 4 — Check the safety net and run it

For each candidate, cite the existing test that covers the path, or say that none does and quote the search. Then:

1. Run the covering tests, narrowest set first and the full suite last, quoting each summary. Red because of the change → `confirmed`.
2. For a high-ranked candidate with no test, write one with [`write-tests`](../write-tests/SKILL.md) (if installed; otherwise assert the observable behavior and show the test can fail). Red → `confirmed`; green → `cleared by test <name>`.
3. If it can't be run (no environment, production data, timing), it is `suspected`. Suggest `e2e-verify` when a browser run would settle it.

Don't weaken an existing assertion to get green; a legitimately red test is the regression you were looking for.

### Phase 5 — Report

Use these headings in this order, with `none` under an empty one. Every candidate from Phase 3 appears once, under Confirmed, Suspected or Cleared.

```markdown
## Verdict
<one sentence: N confirmed, M suspected, K cleared across S surfaces and T traced callers>

## Confirmed
- <scenario> — `file:line` — quoted failing output — fix in one line

## Suspected
- <scenario> — `file:line` — the exact evidence that would confirm or clear it

## Cleared
- <path> — cleared by <explicit arg | test name | no reachable caller>

## Coverage
- Surfaces traced: <list>
- Searches run: <pattern → paths → hit count>, one per surface
- Tests run: <command → quoted summary line>, or `tests: not run — <reason>`
- Not traced: <anything in scope you did not reach>

## Offer
<fixes by number; apply only what the user picks, one at a time, re-running the covering test after each>
```
