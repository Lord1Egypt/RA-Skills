---
name: replay-user-flows
description: Drives whole workflows through the real entry points (screen controls, commands, requests, chat messages) and reduces any failure to the smallest seeded sequence. Use for playtesting, simulated user sessions, whole-product passes, checking a bug fix across a workflow, or when tests pass but the real thing misbehaves.
---

# Replay user flows

Unit tests prove parts. A replay proves that a person can get from nothing to a finished result, through whatever
people really use: the screen's controls, the command line, HTTP requests, messages to a bot, a notebook run from the
top. Drive only what you were given, and stop only what you started.

## The work

1. **Plan whole workflows** from the user guide. Include interruptions (cancel, close, resize, a timeout, a dropped
   connection, a repeated request), each input method that exists, undo and redo, restarting and reloading saved
   work, and several documents, users or sessions at once.
2. **Start from known, disposable input and state** (a test account, a scratch database, a copy of the data). Run GUI
   automation on a private or virtual display, and heavy runs on a machine that does not need the screen you are
   working on.
3. **After each action, confirm it hit its intended target** (across focus changes, popovers, several windows or
   channels), then look at the visible state. Hunt for hangs, hidden actions, a wrong undo, edits lost after
   reopening, and saved output that differs from the finished result.
4. **Reach the same end state by each route** (pointer, keyboard only, reduced motion; menu, shortcut, command, API).
   Interrupt moving or running work halfway and check that it settles.
5. **Record** build, seed, actions, input, environment and the first failing assertion. Keep logs and screenshots,
   including those from failures that appear only under load.
6. **Reduce a failure:** replay it with the same seed, then shrink it to the smallest failing sequence. Check related
   screens or endpoints before assuming one shared cause. Add coverage at the real entry point if existing tests would
   have missed it, then rerun the original sequence and its neighbours.

## Traps

- A driver that crashes skips its own close. After every run, list the processes started from the run's binary and
  folder, stop each by process ID, and check that no window, dialog, port or temporary account from the run is left.

## Done when

The report lists scenarios, build, confirmed failures, fixes, and what did not reproduce.

## Read more

- [references/saving-and-recovery.md](references/saving-and-recovery.md): when the flow saves, exports or recovers
  files.
- [references/whole-app-pass.md](references/whole-app-pass.md): when covering a whole product, with an inventory of
  every menu, command, endpoint, panel and empty state.
- [references/desktop-app-pitfalls.md](references/desktop-app-pitfalls.md): when driving a desktop app through
  accessibility queries.
