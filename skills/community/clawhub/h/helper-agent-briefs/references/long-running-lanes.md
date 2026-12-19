# Long-running lanes

For helper work that runs for hours (per-item browser work, form submissions, data entry, multi-stage builds). Restarts, deploys and usage limits will hit a run that long, so every lane must survive being stopped.

## Set-up

1. Split the items into one list file per lane. Each lane gets the shared brief, its own list, its own scratch folder and the line "other lanes run in parallel, never touch their files".
2. Each lane appends one progress line per finished item (see brief-template.md).
3. Run the lanes under a small supervisor that launches them through the agent runtime's own interface, as the same ordinary user, never as a system service or with raised privileges. Before each launch it works out the lane's remaining items from the progress file, and it relaunches after a real death until a deadline. A deadline works better than a fixed attempt count, which a burst of restarts can burn through in minutes.
4. Cap how many heavy lanes run at once across the whole machine, counting other tasks' lanes too. Browser-driving lanes in particular overload a host quickly, and an overloaded host restarts and kills every lane together.
5. If a lane will need to resume in its own session (keeping its context), record the session ID it runs under so you can find it again.

## Telling a dead lane from a disconnected one

Many agent runtimes run the turn on a server and the command you launched is only a client. When the client loses its connection, the turn often keeps running.

- A disconnect or "outcome unknown" message is not a death. Check whether the lane is still active (session last-activity time, its scratch folder still changing, its browser still open) before doing anything.
- Relaunch only when the run never started (the connection failed before step one) or it has clearly stopped (no activity for a while and no live session).
- Stopping the client may leave the server-side turn running as an orphan. Before relaunching after a stop, confirm the old turn has ended, or two agents will work one list.
- A launch refused because the service is saturated is not an attempt. Wait a few minutes and retry without counting it.
- A supervisor that treats every non-zero exit as death will report "all lanes finished" while the original runs carry on, and start duplicates beside them.

## Failures that are the account's fault

Authentication errors and usage-limit answers belong to the account, not the job. A queue runner should pause everything for a while on those and not count them against the job, or one expired token marks every queued job failed in minutes. Never switch a lane to a different model or provider to get round a limit unless the owner has allowed it. Checkpoint and wait for the reset, then test with one small call before relaunching.

## Pausing and resuming

The pause and resume checklist lives in the work-in-the-open skill. For lanes, two additions. A stop request lets in-flight tool calls finish, so a deploy may still land after it. On resume, relaunch only the items the progress files show as left, with the state you found written into the brief.

## Salvage before rerun

When a lane is killed, collect its partial output from scratch logs and progress files first. Re-dispatch only items with no recorded output. Find leftover processes it started by the lane's working folder and either hand them to the new lane in its brief or stop them. Stop only processes this task started.
