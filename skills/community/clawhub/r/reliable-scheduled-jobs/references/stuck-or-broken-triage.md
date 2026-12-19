# Is this job stuck or broken?

Answer from evidence, in this order, and act in the same turn.

1. Run history. List the job's recent runs and their outcomes before calling it broken. One failure among many successes is usually transient. No success since a checkpoint date means every run is redoing a growing backlog.
2. The newest output. An error block at the end means the run already ended. Messages saying the scheduler lost track of the run, or that the worker exited without finishing, usually mean the scheduler or its host restarted under the run. It died, it did not hang.
3. The queue. A queued or waiting state means it is in line behind other work. That is normal at busy times and the fix is patience, or capacity, never a second trigger.
4. Pause state. If the job is paused, find who paused it and why before resuming. Several jobs paused together usually means a deliberate hold with its own resume plan. Resuming one yourself overrides the owner's hold.
5. Side effects before any rerun. Check the job's own send log, the sent folder, its ledger and its state-file times. Nothing written since the run started means nothing half done, so a rerun can't duplicate. If a send did go out, reconcile before rerunning.
6. Its alert history. Before saying "monitoring missed it", read the job's stored output for that period. A monitor that flagged the gap on every run while nothing was fixed is working, and the gap is in the remediation route.

## Rerunning safely

- Rerun through the scheduler, never inline in a foreground shell.
- Check whether the scheduler already re-queued it.
- Gated jobs often record the new gate output before the agent runs. If the agent run died, the change is already consumed and a rerun is suppressed as "no change". Clear the job's stored gate state (or restore the previous output so the run sees a real diff), then trigger, and confirm from side effects that it did the work. A silent reply is not proof.
- After a restart that cut several jobs, list the day's interrupted runs. Rerun the weekly and monthly ones that would otherwise lose their period. Daily jobs can wait for their next tick.
- If you only need the job's answer now, run its check script directly. It returns in seconds while the agent run may wait in the queue. If you then act on the job's remit yourself, pause the job first so a queued run doesn't do the same work in parallel, and note the pause on its work item so it is resumed afterwards.

## Report

Say whether it died, is queued or is running, when (in the owner's timezone), why, whether anything happened twice, and where the rerun stands.
