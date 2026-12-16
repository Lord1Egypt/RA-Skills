---
name: review-changes
description: Reviews a change, branch, pull request or plan for correctness and regressions, and closes with a fixed three-line verdict. Use when asked to review, before merging, when reviewing your own change, or when a change crosses an ownership, save or shared-data boundary.
---

# Review changes

A review is evidence about one revision, not an opinion about a feature. Reviewing your own change, read the diff cold,
as if someone else wrote it. If the project names its own review format or approvers, follow that.

## The work

1. **Have the check result for the exact revision.** If the change has fallen behind its base, update it once and
   rerun the focused check; a full build of the affected module catches interface changes that a clean merge hides.
   Rerun after later base moves only if they change a dependency or the behaviour under review.
2. **Read the exact branch or diff** with read-only commands (`git diff`, `git show`). Use a separate checkout rather
   than change someone else's working copy.
3. **Identify the behaviour and the recorded decisions that must survive,** and check the real callers, not only the
   changed file. Find which entry point or failure sequence the author exercised; when a helper test could pass while
   the real caller misses the rule, run a realistic case yourself.
4. **Search for references to anything removed, moved or renamed:** docs, scripts, configuration.
5. **Check names:** does any new function, module, setting, command, file, message or data field carry the name of
   the first user, machine, vendor or folder it was built for? Apply the quick test in
   [write-clean-code](../write-clean-code/SKILL.md).

## Traps

- A change that crosses a module boundary, changes who owns an input or event stream, or touches saved or shared data:
  review a short brief before the code (the user path, the rule that must hold, the failure that must turn the test
  red). A small self-contained fix can start from its failing test instead. Name concrete cases, such as a record
  replaced while a request about it is open, or two users saving the same record.
- A clean merge does not prove the interfaces still fit. Match the proof to the revision or artifact under review.
- Keep the observed failure apart from its inferred cause, and a source review apart from a run or a deployment check.

## Done when

Findings give file and line and the workflow they affect. The review is finished, or returned explicitly to whoever
asked for it. A review that finds nothing is fine when it shows what was looked at. Close with exactly these three
lines, so a missing part is visible:

```
Reviewed <exact commit>: <verdict>
Checked: <what was read or run, with evidence>
Risk left: <remaining case or uncertainty>
```

## Read more

- [references/removals-and-renames.md](references/removals-and-renames.md): when the diff removes or renames anything.
