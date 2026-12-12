---
name: to-tickets-local
description: Use when tracer-bullet tickets go to local files.
---

# To Tickets — Local

Read and follow `/to-tickets` completely. Read [`references/tracker.md`](references/tracker.md) completely and treat it as the configured tracker, replacing `/to-tickets`' local publication path.

Size each ticket at roughly 700–1000 changed lines, tests excluded. The range is a rough guide that sets breakdown granularity; it refines `/to-tickets`' single-context-window rule.

Give each ticket a `Seams` section after its acceptance criteria: each public interface its tests exercise, with one line on what it catches. Show the seams in `/to-tickets` step 4; approval confirms them for `/tdd`. When the breakdown has more than 5 tickets, dispatch one subagent per group of related tickets to propose seams with `/tdd` and `/codebase-design`, and merge the proposals before step 4.

Publishing is complete when every approved ticket exists in the ticket-set directory and every blocking edge names an existing ticket there.
