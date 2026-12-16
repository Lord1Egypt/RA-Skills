---
name: speed-up-tests
description: Makes a slow test suite or CI run faster without losing coverage. Use when tests or CI are slow, cost too much or queue, when changing which checks run for which change, or when comparing feedback time before and after.
---

# Speed up tests

The goal is trustworthy feedback sooner, not fewer tests. Measure first, change one thing, and compare under the same
conditions. Keep the checks the project requires before landing running throughout, and do not change shared CI
settings or other people's machines unless that is what you were asked to do.

## The work

1. **Baseline:** the commands, the number of checks, elapsed time by section and the revision. Split the time into
   waiting (queue, setup), building and running.
2. **Bottleneck:** remove redundant work (setup repeated per check, a build repeated per runner, a dataset reloaded
   per test) before removing fast tests.
3. **Select checks by change,** if a rule maps changed files to checks. For a stretch of real changes, log what the
   rule would have skipped while the full suite still runs. Replay past failures against it: each one must have been
   selected, and a miss is a bug in the rule. Fail on an empty selection instead of passing, and keep a full run of
   the exact candidate before it lands.
4. **Rewrite tests:** keep each distinct supported workflow and each regression case, give each test one home, and
   remove a duplicate only after confirming that its callers and outcomes are covered elsewhere.
5. **Compare** before and after on the same machine, revision range and cache state.

## Traps

- More parallel jobs on a saturated machine make every job slower: check capacity before parallelising.
- A timing difference needs the noise measured first: run the unchanged baseline against itself (an A/A run,
  [judging-runs](../measure-performance/references/judging-runs.md)).

## Done when

The report shows the checks saved, the failure coverage that remains, the elapsed time, and any extra disk or memory
pressure.

## Read more

- [references/replaying-arrivals.md](references/replaying-arrivals.md): when several changes compete for the same
  runners, or when reporting feedback time as people experience it.
