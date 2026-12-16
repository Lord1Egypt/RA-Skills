---
name: delegate-to-subagents
description: Hands a bounded task to a helper agent with a brief it can finish alone, then verifies the report before relying on it. Use when splitting work across agents, starting a helper for a fix, review, research sweep or test run, writing a brief for another agent, or checking a helper's report.
---

# Delegate to subagents

A helper knows only its brief, and you see only its report. Use the helpers, models and limits you were given; an
example here grants no permission to start, stop or change anything.

## Decide

- Delegate bounded work whose result you can check. Keep decisions and anything outward-facing (push, publish, post)
  unless the helper was assigned it. A repeatable count is a script, not a helper.
- One helper per piece of evidence: work proven by one run goes to one helper; unrelated code and separate decisions
  go to separate helpers.
- If you choose the model: lighter for a read-only sweep, stronger for a hard bug or a review before landing.
  Shared limits (memory, a one-job-at-a-time runner, rate limits) usually cap the helper count.

## The brief

1. **Goal** in the requester's words, with what is already decided or ruled out.
2. **Where it works.** An editing helper gets its own copy of the code (checkout, branch, scratch database) from a
   named base, and the files it owns; two helpers never edit the same file. A read-only reviewer uses `git show REV:path`
   or `git diff`, never a checkout in a shared copy. Name start points by symbol and revision, not line number.
3. **Limits.** No push, post or merge unless assigned. Stop only processes it started, by process ID. No windows or
   heavy jobs on your own machine unless the task needs that screen.
4. **Proof.** The failure reproduced through the real entry point, then passing, by the smallest check that proves it;
   one focused run per slice.
5. **Boundary cases**, concrete. Examples: a file replaced while a dialog about it is open; a request retried while
   the first still runs; an input with zero rows.
6. **Report shape.** About ten lines (revisions, pass lines, what is left) plus a longer file with cause, fix,
   red-then-green output, what it could not test, open questions.
7. **Before reporting:** bring the work up to the base and show the diff touches only its files.

## Traps

- A helper test where the real path could not run is a gap, not a pass.
- A pass line must name the revision you will ship.
- Judge the diff, not the helper's adjectives.

## Done when

You opened the evidence, reran the key check yourself, and told the requester only what you verified. Fixes go back to
the same helper with the review's points quoted. Work-in-progress commits are folded into the reviewed change; a
risky change gets a second review ([review-changes](../review-changes/SKILL.md)).

## Read more

- [references/read-only-sweeps.md](references/read-only-sweeps.md): when the helper only audits or sweeps.
- [references/why-each-rule.md](references/why-each-rule.md): when a rule above seems too strict.
