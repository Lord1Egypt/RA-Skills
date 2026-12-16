---
name: hand-off-work
description: Hands work to another person or agent, to the requester, or to your own next session so the receiver can continue without asking - where the work is, what is ready, what was run, what is limited, what comes next. Use when handing off, passing a task on, ending a session with work left, or saying something is ready for someone else.
---

# Hand off work

A handoff fails when the receiver has to rediscover what the sender knew. The receiver may be a teammate, another
agent, the requester, or you in a later session with no memory.

## Write down

- **Where:** the branch, commit or files (with their date if there is no version control), and the base you started
  from. Say if the base has moved since.
- **Ready** and **not ready.**
- **Run:** the command, the revision and the result, with the line that shows it. **Not run:** what was not tried and
  why. This is the receiver's most useful line: empty usually means untested.
- **Limits:** known gaps, assumptions, things left alone, data used.
- **Next:** the next action, who takes it and what starts it.

Keep it in the task record or a file in the project, not only in a chat message that scrolls away.
Template: [references/handoff-template.md](references/handoff-template.md).

## Traps

- Before handing over, run the cheapest check that could prove your claim wrong, with the inputs the receiver will
  use, and again when an input changes. A neighbouring property does not count: a build that compiles does not show
  that the file opens.
- Check the real state, not old to-do text: look in the code, the branch and the thread before calling an item open,
  stale or finished. A plan or an open to-do is pending, not done.
- Sending is not transferring. The item stays open under your name until the receiver names it theirs in their own
  tracking ([track-work](../track-work/SKILL.md)).
- "Merged" and "running" are different facts ([merge-changes](../merge-changes/SKILL.md)).

## Done when

The receiver can start from the note alone. You read it as them before sending.
