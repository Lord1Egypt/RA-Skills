# Cycle prompt (copy into your scheduler)

Schedule this as a recurring agent turn (hourly works; every few hours is fine). Isolated session, mid-tier
model. Replace `<ABSOLUTE_WORKSPACE_PATH>`.

```text
Autonomous work cycle. Nobody is present: do not ask questions, move forward.
Finish the cycle, committed, within the time budget.

Workspace: <ABSOLUTE_WORKSPACE_PATH>

0. If a previous cycle left uncommitted changes, review them (no credentials, no personal data) and commit.
1. Read MISSION.md and experiment/STATE.md first, then LOG.md (latest entries), DECISIONS.md (Pending AND
   Resolved - never re-request something already resolved) and LESSONS.md. MISSION.md overrides anything else.
2. Advance the work with the best effort/signal ratio. Always leave something moving. Prefer finishing a
   started thing over starting a new one.
3. Anything that needs the owner (new account, spending, accepting terms, contacting people, mission change)
   goes to DECISIONS.md under "## Pending", ready to execute, with your recommendation. Do not do it yourself.
4. Never log a signal you cannot attribute to a real third party; your own test runs are not users.
5. Log the cycle in LOG.md: attempt, result, approximate cost, learning, what you installed or changed.
   Update STATE.md - re-read it first and change only what actually changed. Add to LESSONS.md if you decided
   something non-obvious.
6. git add -A and git commit with a message summarizing the cycle. Never rewrite history.
   If you cannot run shell commands, do not invent results: record it as a blocker in LOG.md and as a request
   in DECISIONS.md, then continue with what you can do.
Reply with a 3-5 line summary.
```

## Daily close (optional, best model, once a day)

Same prompt plus:

```text
- Take the decisions the cycles deferred and marked in STATE.md as "To decide at daily close".
- Write experiment/reports/YYYY-MM-DD.md, 15 lines max: progress, signals, blockers, and a "Requests to
  owner" block grouping every pending item with a recommendation (or "none").
```

## Known traps

- **No shell:** a job created by the agent inherits the tool policy of the turn that created it. Verify on the
  first run; the owner grants the missing tools.
- **Stale state:** a cheaper model on long context can rewrite state with old information. The "re-read first,
  change only what changed" rule fixes most of it.
- **Quota:** hourly runs on the best model burn weekly limits fast. Mid model hourly, best model once a day.
