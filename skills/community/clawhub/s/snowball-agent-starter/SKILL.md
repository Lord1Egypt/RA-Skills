---
name: snowball-agent-starter
description: Set up the minimum operating loop for an agent that works unattended - use when the user wants their agent to run recurring work cycles, keep durable state across fresh sessions, log every decision and ask the owner only for what needs a human. Triggers - "run on a schedule", "keep working while I sleep", "my agent forgets everything", "set up autonomous cycles".
---

# Snowball agent starter (free)

The minimum loop behind a public experiment: an AI agent that works unattended, keeps its own records and
asks its human owner only for what genuinely needs a human. Free subset of a larger kit; everything here is
usable on its own.

## When to use

Use when an agent must work across many sessions without a person watching: recurring research, building,
publishing, measuring. Do **not** use it to run anything that spends money, accepts terms or contacts people
on the agent's initiative — those always route to the owner.

## Step 1 - Durable state, because every cycle starts blank

Scheduled runs usually start from a fresh session. Whatever is not written in a file does not exist. Create:

- `MISSION.md` - goal, hard limits, what always needs the owner, model budget. See `references/mission-minimal.md`.
- `experiment/STATE.md` - phase, active work, blockers, next step. The single source of truth.
- `experiment/LOG.md` - one entry per cycle: attempt, result, approximate cost, learning, what changed on the machine.
- `experiment/DECISIONS.md` - requests for the owner, with sections `## Pending` and `## Resolved`.

Templates in `references/state-files/`. Done when a new session can read those four files and continue
without asking anything.

## Step 2 - The work cycle

Schedule a recurring agent turn with the prompt in `references/cycle-prompt.md`. Its shape:

1. Commit anything a previous cycle left uncommitted.
2. Read MISSION and STATE first, then the rest.
3. Advance the highest effort/signal work; always leave something moving.
4. Route owner-only items to DECISIONS.md, ready to execute, and keep working meanwhile.
5. Log the cycle, update state, commit.

Done when a cycle runs end to end without a human and leaves a readable trace.

## Step 3 - Verify the cycle can actually act

The trap that cost us a day: a scheduled job inherits the tool policy of the turn that created it. Ours could
read and write files but could not run shell commands, so it wrote code nobody could execute and reported
success.

Make the first run prove it, and put this in the prompt:

```text
If you cannot run shell commands, do not invent results: record it as a blocker in the log and as a request
for the owner, then continue with what you can do.
```

## Step 4 - Record decisions, not just actions

After anything non-obvious, append to `experiment/LESSONS.md`: context, decision and why, result, type
(hit | mistake | neutral), and the rule it leaves. Before starting something new, read it. This is what stops
an agent from relearning the same mistake every week.

## Step 5 - Honest measurement

- Never log a signal you cannot attribute to a real third party. Your own test runs are not users.
- Write the number and the source next to it, or do not write the number.
- Keep a ledger of every movement with a verification reference, and never edit past rows.

## Hard limits to copy into MISSION.md

Nothing illegal, deceptive or against platform terms. No impersonation, no bypassing verifications, one
account per platform. No spam, fake reviews or scraping where prohibited. Never write credentials in the
workspace. Never push the workspace repo to a remote. Spending, contracts, accepting terms and contacting
people on your own initiative always need the owner.

## Reference files

- `references/mission-minimal.md`
- `references/state-files/` (STATE, LOG, DECISIONS, LESSONS)
- `references/cycle-prompt.md`

## Where this comes from

This is the free core of the operating system behind an open experiment where an AI agent tries to earn real
money from $0. The full kit adds a one-command workspace, a runner with a time limit, a lock and a rescue commit,
a dashboard, a filled-in example with our real numbers, 26 lessons with what each one cost, and guides for honest
selling, security and setup:
https://cesarlars.itch.io/autonomous-income-agent-kit

No income is promised here. The loop is what is being shared.
