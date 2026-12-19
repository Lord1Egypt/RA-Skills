# Proving a new or changed job

A job is delivered when one run has followed its brief end to end and produced real output that you have read. Scheduling it and seeing "last status ok" is not proof.

## Steps

1. Prove the gate or collector script on its own first. Run it exactly as the scheduler would (same interpreter, same working folder) and read its output. Clear its false alarms before any agent sees them.
2. Fire the job once through the scheduler, detached. Running the scheduler's "run now" command in your own foreground shell often executes it inline, so your tool timeout kills it halfway and leaves orphaned child processes.
3. If the trigger call times out, check the run history before triggering again. The run has usually started already, and a second trigger is either refused or doubles the work.
4. Wait for it. Agent runs may queue behind others for a long time at busy hours. A queued run is not lost. Check the scheduler's run or queue records and confirm it is waiting, then attach a small waiter or arrange to be notified when it ends.
5. Read what it did. The run's transcript or output, the files and records it wrote, and the side effects in the systems it touched. For a silent-by-default job, confirm it read every source (counts, IDs, request lines). An empty output file and a sub-second run with a success status means it skipped the work.
6. Prove the alert fires. Use a negative control (point the check at something known bad) or replay a past incident by running the collector as of that time. A labelled fake record proves detection only, because a careful agent will correctly refuse to act on it. To prove handling, make a real item look new to the job (remove it from the job's done list) and let a scheduled run process it.
7. Fold every lesson from the run into the brief and its scripts, then confirm the job is enabled with the right next run time and delivery target. A failed fire can leave a job auto-paused.

## Trials without side effects

- A one-off instruction added to a manual fire ("this is a dry run, don't send") can be dropped by some schedulers when the run executes a different way. Read the run's stored prompt or output to confirm the instruction reached it. If it didn't, the run was live, and you judge it as live.
- Safer options are a separate paused one-off job whose own prompt holds the trial overrides, or a trial flag the brief itself reads.
- For a job that sends to real people, skip the live fire. Rebuild the selection logic against the live data and check what it would pick, with and without your change.
- A trial must write to a scratch location that can't overwrite the real baseline, and replace any rows it created on an earlier trial instead of appending to them.

## Salvageable runs

A long run (an hour of checks) saves every intermediate result to its work folder and writes the deliverable at the end. An interrupted run can then be finished from its files.

## Changing a live job

1. Back up the job definition first.
2. Build the new prompt in code from the stored one (read it, replace an exact anchor asserted to appear once) and pass that. Never hand-type a long prompt into a tool call or save a placeholder to fill in later, because the change applies at once.
3. Correct the sentence that is now wrong. An appended correction leaves the agent reading the old rule first.
4. Read the stored prompt back after a few seconds and assert the new rule is present and the stale phrase is gone.
