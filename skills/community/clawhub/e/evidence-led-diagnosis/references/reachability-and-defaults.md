# Reachability and configured defaults

Three related traps. A capability exists but this subject never reaches it. A capability is configured but a different one is selected. A fault keeps returning because a default setting causes it, and the agent builds machinery around the setting instead of changing it.

## Exists against reachable

A function can work, be unit tested and carry a doc comment that matches the requirement exactly, and still never run for the record you care about. Every check you think to run comes back green, which is why this one ships.

An invented example. A shop wants new-order alerts sent to three staff. A search of the code finds a recipient parser that accepts a comma-separated list, with tests for every shape. The agent tells the shop it works. The consumer looks like this.

```ts
const rules = getAlertRules(order)
if (rules.length === 0) {
  notifySubscribers(order)    // the list parser lives here
  return
}
for (const r of rules) send(r.recipient)   // a single string per rule
```

This shop's orders have alert rules configured, so the list parser never runs. Each rule holds one recipient string.

Trace from the subject to the function.

1. What does the dispatcher return for this record? Evaluate the branch condition against the real row.
2. Are the branches exclusive? An early return, an else or a guard means one path shadows the other. Features that look complementary in a list are often exclusive in control flow.
3. Does the reachable branch have the capability? Compare the two implementations' types or signatures. A `recipient: string` next to `parseList(): string[]` is the finding.

Tells that you are about to make this mistake.

- You found the capability on the first search.
- Your evidence is a test or a doc comment.
- The subject is the largest, oldest or most customised instance, which is the one most likely to have a special path.
- You are about to tell a third party.

If you have already told someone, correct it plainly. State that the promise can't be kept as written and why, the step you skipped, the options with real costs, and what is unaffected.

A related smell is proposing a workaround the client has to do in their own admin. If they could have solved it there, they probably would have. It usually means the feature hasn't been found or hasn't been checked to apply.

## Exists against reachable from this channel

Access differs by channel. The same account can do something in the web console that its API token cannot, an admin role can see what a service account cannot, and an interactive browser passes checks a headless one fails. Before saying "the system can do X", say which channel you proved it through. Before saying "I can't do X", list the channels you tried and the distinct error from each.

## Configured against selected

Credentials for an alternative tool can be present while the default code path uses something else. A wrapper script in the repo shows what someone intended, not what this process runs.

- Read the variable or flag that selects the tool.
- Fingerprint the runtime from the inside (user agent, IP, version string, a session ID from the provider's own API).
- Reproduce the failure on each alternative before blaming any one of them.

The same goes for settings. Grep for the code that reads a key. A plausible key with no consumer is decoration, however well it matches the symptom. Exact repeating round numbers in a failure pattern (every request failing at exactly 60 seconds) point to a configured limit. Ragged numbers point to instability.

## The configured-default check for recurring faults

A fault reported a second time means the last fix was at the wrong layer. Before writing any cleanup job, watchdog, retry loop or scheduled maintenance that exists to keep a system away from a limit, answer three questions.

1. What is the limit and where is it set? Name the key, its default and its current value.
2. Is it clamped? Trace the value from the defaults table through initialisation to the consumer. If nothing bounds it, it is a free parameter and changing it is the cheapest fix.
3. Does the default fit this deployment? Defaults are sized for a typical install. A long-lived, heavily used one may outgrow them.

Also establish the lifecycle. If nothing in the system ever removes from a store, growth is by design and the limit is a wall. A rising level in an append-only store is normal. Hitting the wall is the fault. An alert set below the wall will fire forever and train people to ignore it.

Config is often read once at start-up. After changing it, read the value from the running process or construct the consuming object in a fresh process. A file read-back shows intent only. State which running processes have picked up the change and which need a restart. Restart through the service's own documented control, and leave a restart of a live or shared service to the owner or to one they have approved.

Leave resource cost out of the decision unless it is material. Arguments that only protect cost (tokens, cache hits, a few extra calls) tend to favour the structurally worse fix.

## Root cause first, detection only where it earns its place

1. Fix the cause at the layer that produced it.
2. Fix contradictions at their source. If a doc, a config file and a live record disagree, correct the wrong one so the next reader doesn't meet it. A note saying "ignore the doc" is a second contradiction.
3. Check the fix did not just open the guard. Pair the original failing case (now passes) with one case that should still fail (still fails).
4. Grep every caller of the changed path. Fixes to one route often leave sibling routes broken.
5. Add detection only where a recurrence would go unnoticed and the alert would fire only on the real fault. No watchdogs by reflex, since every alarm is something the owner has to live with. Where detection is warranted, use a heartbeat that the job writes on every run, including runs with nothing to do, so "found nothing" and "never ran" look different.
6. Remove detection you added once its purpose is over. A watcher left running for weeks is noise.
