# Read-only sweeps and audits

Use when the helper looks for forgotten work, stale docs, inconsistencies or bugs and reports, changing nothing.

## The brief

- A lighter model is usually enough, if you choose the model.
- Put everything in the brief: the goal, sources with paths and read-only commands, what is known or ruled out, and
  the output sections you want.
- Read other revisions with `git show REV:path` or `git diff`, never `git checkout`.
- Strictly read-only: no posts, no edits, one draft report in a scratch folder.
- Ask for evidence on every claim (file and line, or a message link), quotes copied exactly, and what was read in full
  versus sampled.
- Ask for a lean result: a few strong proposals beat many weak ones, plus a section "what should not change". A
  forgotten-work audit also covers ideas proposed and dropped, and ends with what the owner explicitly refused, so it
  is not revived.

## Check before reporting

- Verify every high-impact finding against the files. Fix or drop what does not hold.
- Reproduce a bug before listing it, and keep the probe so the next audit can rerun it.
- Give every gap in an inventory ("lacks", "missing") a status on the day of the report: **approved** (becomes a task),
  **open** (someone checks the facts and earlier decisions first) or **declined** (with the owner's reason). Turning
  every gap into work is the opposite mistake.

## Report

Save the checked report in a dated file and say it was a delegated sweep that you verified. Share the top findings, the
link and only the questions the owner must answer.
