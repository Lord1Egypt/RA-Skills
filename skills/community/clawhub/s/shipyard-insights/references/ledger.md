# The ledger: did the fix work?

Every applied fix is one line in `~/.shipyard/insights/ledger.json`, written by the script:

```bash
node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-ledger.mjs" add --change "Rule: merge my own PRs when green" --signal permission_stall
node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-ledger.mjs" add --change "Brevity rule" --signal too_long --applied 2026-09-15
node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-ledger.mjs" list
node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-ledger.mjs" check
node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-ledger.mjs" retire 3 --note "replaced by the deploy skill"
```

- `--applied`: the day the fix took effect (default today). A fix made before the ledger existed can be added with its real date.
- `--baseline-days`: how many days before that day to compare with (default 28).
- `add` records the baseline from the saved counts (run the miner first). The saved counts only grow: every run is merged into them field by field, each number the larger of the two and each list of session tags the union, so a run that sees fewer chats (or counts a signal more strictly) never lowers a day. The recorded baseline is kept too, so cleaning up old chats never erases what a fix is measured against. Adding the same fix again after a fuller miner run refreshes a baseline that was too small.

## Verdicts

`check` compares one share on both sides: of the **distinct sessions** the person typed in during the baseline days, how many the signal fired in; then the same for the days from `--applied` to the last day the miner counted. A session counts once however many days it runs, and a signal that fires 30 times in one bad session counts as one session, so a single burst cannot decide a verdict; the report still shows how often it fired. (The miner saves a short one-way tag per session to count them, never the session id or any chat text. Counts saved before the tags existed fall back to counting each session once a day, on both sides.) Run the miner first; `check` warns when its counts are a week old, prints a **Next** step per fix, and exits with 1 when a fix made things worse.

A share also moves on its own from week to week. So "working" and "worse" need a third test: on every earlier day with enough sessions, the ledger compares the same number of days (up to 28) with the baseline days before them, as if a fix had been made that day (no fix was made on most of those days, so they show how far the signal moves on its own). The change since the fix must be one that at most 5% of those earlier comparisons reach. With fewer than 20 of them (a short history), the usual ups and downs are unknown and the verdict stays "no clear change". In a test on a few months of real chats, pretending a fix was made on every past day (with nothing changed) gave "working" or "worse" on under 5% of those days. The price: with a few dozen sessions a fortnight, only a large change gets a verdict.

| Verdict | Means | Do |
|---|---|---|
| working | the share fell by 40% or more, chance alone would explain that less than 1 time in 20, and the signal rarely fell that far on its own before | keep it; after a month of staying low, retire it from the ledger so newer fixes are judged on their own |
| no clear change | anything else, including a big-looking change on so few sessions that chance could explain it, or one inside the signal's usual ups and downs | make it stronger: read the new samples (the fix missed the cause, or the signal measures something else), rework it once (sharper wording, a hook instead of a rule), then try a different kind of fix |
| worse | the share rose by 25% or more, not by chance, and the signal rarely rose that far on its own before | undo it or rework it now |
| too early | under 7 days or 20 sessions since | wait |
| not enough data | under 20 sessions in the baseline, or the signal fired in under 5 of them; said from the first day, since waiting cannot grow a baseline | no verdict is possible: track the fix with a signal that fires more often, use a longer `--baseline-days`, or keep the fix without a verdict |
| never fired | the signal was zero before and since | the signal does not measure this fix: retire it and track the fix with a signal that does |

"Chance" here is a standard test for comparing two shares (Fisher's exact test): if the fix changed nothing, how often would the sessions with the signal split this unevenly between before and since? With few sessions, even a halving is often just luck, so the ledger says "no clear change" rather than "working".

Several fixes on one signal at once blur each other: `check` says when a verdict belongs to a group. Say so in the report.

A share can still move for reasons other than the fix (other fixes, a different kind of work in the same weeks); every "working" and "worse" line says so. When a verdict surprises, look at the weekly trend in the miner's report before acting on it.
