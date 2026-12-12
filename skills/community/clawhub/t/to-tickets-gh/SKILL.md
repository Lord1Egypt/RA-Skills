---
name: to-tickets-gh
description: Publish tracer-bullet tickets as GitHub Issues
---

# To Tickets — GitHub

Read and follow `/to-tickets` completely. Read [`references/tracker.md`](references/tracker.md) completely and treat it as the configured tracker, replacing `/to-tickets`' real-tracker publication rules.

Size each ticket at roughly 700–1000 changed lines, tests excluded. The range is a rough guide that sets breakdown granularity; it refines `/to-tickets`' single-context-window rule.

Give each ticket a `Seams` section after its acceptance criteria: each public interface its tests exercise, with one line on what it catches. Show the seams in `/to-tickets` step 4; approval confirms them for `/tdd`. When the breakdown has more than 5 tickets, dispatch one subagent per group of related tickets to propose seams with `/tdd` and `/codebase-design`, and merge the proposals before step 4.

Publish blockers before dependents. Publishing is complete when every approved leaf belongs to the Epic, every dependency edge exists, and every leaf that is done by an agent is labeled `ready-for-agent`. Executions agents will check for blockers before tackling a leaf.
