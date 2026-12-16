---
name: run-recurring-review
description: Runs a short, regular review of how work and the workspace are going - what was repeated or corrected, stale promises, whether yesterday's fix held, wrong reports - with evidence per finding and a log that retires checks that find nothing. Use when setting up or running a daily or weekly review, or when asked what was forgotten, stale or repeated.
---

# Run a recurring review

A review that finds nothing for weeks is waste; one that finds only what was already complained about is late. It reads
and reports: change only the review's own files, and give findings for others to their owners as items. Drop any check
the project has no input for.

## Set up

- Schedule the next run with what the project has (a calendar entry, a recurring issue, a scheduler) and close your
  own, so exactly one is open.
- Keep a hit log (one row per check per run), dated reports and a refused list (what the owner declined, with the
  reason). Template: [references/report-template.md](references/report-template.md).

## Every run

Reread this file at the start; never use an earlier copy. Walk each item, and mark an unavailable input as skipped,
with why.

1. **Said twice or corrected:** a repeated request, an overrule, a question showing an earlier reply was unclear. If no
   rule prevents it now, that is the fix. Do not read silence from the clock: people reply at any hour.
2. **Promises and claims:** "later" with no tracked item; claims untouched for a day; overdue items or a wrong next
   actor; a request with several points closed without a walk; a handed-over item the receiver never took; an answered
   question still waiting on you.
3. **Yesterday's fix:** did it hold?
4. **Wrong reports and loose ends:** a claim later disproved, and which check was skipped; a job started with no
   reported end.
5. **Workspace:** confirm storage is mounted before reading any space number; then free space, memory, scratch folders
   older than a week, checkouts or branches already merged (investigate, never delete automatically).
6. **Spend,** if usage is metered: raw counts per agent beside any money estimate; count spend toward a task only when
   tagged.

Add one rotating area per run, so a week covers everything: [references/rotation.md](references/rotation.md).

## Traps

- Every finding names its source (message link, file and line, log line). What cannot be checked is "unknown", never
  "fine".
- Check a finding is not already an open item or on the refused list before raising it.
- Helpers may do read-only sweeps; verify each finding before posting ([delegate-to-subagents](../delegate-to-subagents/SKILL.md)).

## Done when

One post, at most one screen: **Needs you** (up to six numbered questions with a recommendation, or "Nothing needs
you"), **Found** (most important first), the one fix made. Each question is a tracked item waiting on them. Details are in the dated report. Then review the review
([references/review-the-review.md](references/review-the-review.md)).

## Read more

- [references/report-template.md](references/report-template.md): when writing the report and hit log.
- [references/rotation.md](references/rotation.md): when choosing the rotating area.
- [references/review-the-review.md](references/review-the-review.md): after each run, and weekly.
