# From a pattern to a fix

Pick the smallest fix that removes the cause. Work down this list and stop at the first that fits.

1. **Something already does it.** A skill the agent has but does not use, a Shipyard script, a setting, or a skill in `${CLAUDE_PLUGIN_ROOT}/skills/new-skill/references/external-skills.md`. The fix is to use it: add its trigger words to the instruction file, or install it (with a yes).
2. **A setting.** The agent's permission list, an allow rule for a command that is safe and keeps being stopped, a connector that should be on. Never weaken a safety check the person does not own, and never turn off the key guard to lower `guard_block`: make the blocked command unnecessary instead.
3. **A rule.** One line in the instruction file every session reads (`AGENTS.md`, or the agent's own global file), worded as what to do, with the reason in a few words. A rule that only lives in a memory file some sessions never load does not count as a fix.
4. **A hook or a script.** When the same check must happen every time and a rule keeps being forgotten.
5. **A skill.** When the pattern is a job with steps the person keeps asking for, or a job done differently every time. Enrich the Shipyard skill that already owns that job, or build a new one with `/shipyard:new-skill`, giving it the signal and its numbers as the reason.
6. **A Shipyard change.** When every Shipyard user would hit it (the guard blocks a common safe command, a script's wording misleads): `/shipyard:idea` with the pattern in plain words, no samples.

## Typical matches

| Signal high | Look first at | Usually fixed by |
|---|---|---|
| `guard_block` | the Tools line and samples: which commands | a Shipyard script that does the job without showing keys, or a Shipyard idea when a safe command is blocked |
| `permission_stall` | which actions, in which projects | an allow rule for that safe action, or a standing OK written in the instruction file |
| `missing_tool` | the tool names | the right tool name in a skill, a connector switched on, or a fallback in the rule |
| `stop_asking` | what was asked before | a rule naming what the agent may do without asking, per project |
| `correction` | the agent's message before | a rule for that kind of request, or a skill when it is a repeated job |
| `frustration` | what the agent did just before (it often overlaps another signal) | fix the signal it overlaps; on its own, a rule about the habit that annoys (asking, length, guessing) |
| `still_broken` | what "fixed" meant | a "done means checked live" rule, or the review or ops skill |
| `resume_chore` | when it happens | a resume watcher, smaller tasks, or handing long work to a background job |
| `too_long` | which kind of answer | one short brevity rule, not three |
| `unverified_release` | which apps and which release command | a live check that runs after every merge or deploy (a hook or the ops skill), not a rule asking the agent to say it did not check |

## A proposal

Write each one as a file in a scratch folder, and show it in a few lines:

- **Pattern:** the plain sentence, with the number and the trend.
- **Fix:** where it goes and the exact change (a patch for edits).
- **Measured by:** the signal id. No signal fits: propose a private one first.
- **Undo:** the one command or edit that takes it back.

Apply only after a yes for that fix, then record it in the ledger the same day.
