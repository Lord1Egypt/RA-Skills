# Pausing, delegated work and closing

## Pausing a job

When the owner says pause, hold, stop or delay, do all of this in the same turn.

1. Read what is running right now before stopping it, and note the exact step. Note what was already paused too, so resuming doesn't switch on something the owner had stopped.
2. Stop the running turn and every helper agent the task started.
3. End the background processes this task launched, by the process IDs recorded when they started. Stopping a turn does not stop child processes it launched in the background, so a build started seconds before the pause keeps going. Leave anything the task didn't start alone.
4. Pause the task's own scheduled jobs through the scheduler's controls and cancel any run already queued or in flight. Pausing usually stops future runs only.
5. Cancel outside work the task started (a build service, a queued import) through that service's own controls.
6. Don't lose state. Commit code, and check that stopping a container or dev server this task started won't wipe data held only in memory or temporary storage. Leave it running and say why if it would. System services and anything needing elevated privileges are not part of a pause. If one seems to need stopping, ask the owner.
7. Record a paused section in the task. Where it stopped, what was stopped, how to restart each piece, what was left running on purpose, and anything that will go stale while paused (sign-in tokens, temporary links).
8. Re-check afterwards. None of the task's processes still running, no running outside builds, schedules as intended.
9. If the owner gave a date, set the task to resume on that date through the tracker or a scheduled job attached to the task.

A one-off scheduled job keeps its date while paused. On resume, move it to the next equivalent slot and read back its next run time before saying when it runs. Check what anyone was told in the meantime so the new time matches.

## Resuming

- Read the live state before doing anything. A step in flight at the pause may have finished afterwards, and a routine's next scheduled run may already have started in parallel. Do only what hasn't been done.
- Restart only what this pause stopped. Move each scheduled job to its next proper time before switching it on, because some schedulers run every missed slot at once. Run a missed one late only where its result is still useful, and space them out.
- Resume as one focused pass. Establish what is already live, measure the outcome the owner cares about, fix only what still fails, then send for review.

## Following delegated work through

- The parent task stays open across every helper's return. A helper finishing is a step, and the owner should never have to chase progress through integration, deployment and the real user-visible outcome.
- A lesson that turns up late becomes a new item on the parent's acceptance list. A finished helper can't be steered.

Checking what a helper or sibling task reports is in the done-means-verified skill (its reference on reviewing delegated work). Briefing helpers and salvaging a cut-off one is in helper-agent-briefs.

## Closing a task cleanly

When the owner says a task is done or no longer needed, cut every feed into it in the same turn.

- Scheduled jobs whose instructions name the task or post into it. Point them elsewhere or have them report in their own output.
- Inbox or monitoring routines that route matching messages to the task. Tell them the task is closed and what to do with that mail now.
- Watchers and pollers started for it. Stop and remove them through the scheduler or tool that runs them.

Each feed left running reopens the task and sends it back to the owner for review again.
