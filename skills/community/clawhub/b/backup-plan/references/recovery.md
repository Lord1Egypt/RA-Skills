# Recovery

## Something was deleted or overwritten

1. Stop the writers. That includes your own agent, syncs, scheduled clean-ups and backup rotation, which may be about to remove the last good copy. Pause only what you're allowed to pause, and ask for the rest.
2. Write down the time, the exact command or click and what it touched.
3. Tell the owner. An honest early message gives them choices. A late one takes them away.
4. List the possible sources and look at each. The bin or trash, version history, the newest backup from before it happened, the provider's snapshots and support team, a staging copy, someone's device, exports, emails, logs, a search engine's or web archive's copy of a page.
5. Contact the provider early. Many keep deleted data for a short time only.
6. Restore into a separate place. Check the copy contains the lost work, since last night's backup won't have this morning's edit. Compare it with whatever is left, because good new records may have arrived since the copy.
7. Bring back only what's missing. Undoing your own mistake needs no approval while the damaged version is kept. Find who used the wrong version while it was live, then check with someone who uses it.
8. Say plainly what couldn't be recovered.

Never fill a gap with made-up records, and never report a restore as complete because the command finished.

## Everything seems to be down

- Check your own network first, then test from a different one.
- If several unrelated services fail in the same minute, look for what they share, such as your connection, a name server, one host or an expired card.
- Read the provider's status page, and remember that it can be slow to update.
- Send one alert for one cause.

## Work was cut off by a restart or a crash

A run that was stopped often leaves no error, so look for work that began and never finished.

1. Machines, storage and network are back, and the storage is the right one.
2. Databases pass their own check.
3. Lock files left by dead runs are cleared, once you've confirmed the run is dead.
4. List interrupted jobs. For each one, find the last step that really finished, at the place it happened. The sent folder, the order list, the live page.
5. For messages, payments and orders, match every one that was started with proof that it went. Settle the unclear ones with the provider before sending anything again.
6. Restart the rest from its last finished step.
7. Look at which scheduled jobs missed their turn, and whether the next one is soon enough.
8. If your network address changed, get the new one allowed and working first, then have the old one removed. It may belong to a stranger now.

Plan for this beforehand. Save progress after each item, and give every send a fixed ID that's recorded before it goes, so a repeat can be recognised.

## Starting again after a pause

- Before pausing, note what was already paused. On the way back, restart only what you paused.
- Move each scheduled job to its next proper time first. Some schedulers run every missed slot at once.
- Run a missed job late only if the result is still useful, and space them out.
- Read the live state before continuing. Someone may have finished it by hand.
- Switch off whatever did the pausing, or it will pause everything again.

## Afterwards

Write down what was lost, how long it took to notice, how long it took to recover and which part of the plan didn't work. Fix that part, and test it by causing the same failure on a copy.
