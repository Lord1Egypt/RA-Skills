# Weekly Review / Week Settlement

How to close out a training week, and how to reconcile it with the week that follows. Load this when the user shares a weekly activity summary (Garmin / Strava weekly view, training-calendar screenshot) or asks to "record this week".

This is the follow-on to **Route B (Weekly Planning)**: the plan was a hypothesis, the week's data is the result, and the *next* week's plan is only valid if it inherits the result.

---

## Step 1 — Extract the week, not just the runs

From the weekly screenshot, pull:

- **Volume:** total distance, run count, days off
- **Distribution:** per-run distance + avg pace + avg HR
- **Non-run load:** strength sessions, cross-training, ball sports, massage — these consume recovery budget but never appear in running mileage
- **Adherence pattern:** which days matched the prescription, which did not, and *in which direction*

Do not reduce the week to a single number. "56 km" is meaningless without knowing whether the excess came from the quality sessions or from the easy days — the two have opposite implications.

## Step 2 — Separate intensity discipline from dose discipline

These fail independently and must be judged separately:

| Discipline | Question | Failure signature | Severity |
|---|---|---|---|
| **Intensity** | Did the hard days stay hard and the easy days stay easy? | Easy-day HR crept into Z3; or a quality session was run too fast to complete | High — corrupts the stimulus |
| **Dose** | Did the volume stay inside the plan's envelope? | Easy days overshooting by 50–100%; an easy long run becoming a marathon-pace run | Medium — recoverable if intensity held |

The combination matters:

- **Intensity held, dose overshot** → the week was harder than designed but not misdirected. Accept the fitness, flag the recovery debt. Usually the *better* failure mode.
- **Dose held, intensity drifted** → looks compliant on paper, produces no adaptation. The *worse* failure mode, because it is invisible.
- **Both overshot** → interrupt: make the next week a genuine down week, not a nominal one.

Never report dose compliance without also reporting intensity compliance. A week can be "+12% volume" and still be a well-executed week.

## Step 3 — Re-derive the pace bands before judging adherence

**The most common false alarm:** a session looks like a deviation ("easy long run was run much too fast") when the real cause is that the plan's pace band was stale.

Check every reported "overshoot" against the user's *measured* recent pace at the prescribed HR:

- If they repeatedly hit HR well below the band's target at a much faster pace, the band is wrong — the band, not the athlete, is out of date.
- Re-derive a candidate easy band from observed pace-at-HR over several runs, and show the old and proposed band without writing it back. Do this whenever ≥3 easy runs in a fortnight show the same mismatch.
- Use the proposed band for the analysis, label it provisional, and leave the stored band unchanged without specific approval.

This is a Hard Rule 11 case (`Paces from calibration`): the calibration source includes the athlete's own recent easy running, not only races and time trials.

## Step 4 — Resolve contradictions between "planned" and "executed"

When a session was rewritten on the fly (easy long run → marathon-pace long run), decide explicitly which version stands:

1. **Was the executed version better or worse for the goal?** Grade it against the goal race's demands, not against the plan document.
2. **What did it consume?** A rewritten session that delivered a real stimulus still spends the recovery that was budgeted for the following week.
3. **Do not do both.** If the executed session already delivered the next week's key stimulus, the next week's version of that session is now redundant — remove or downgrade it rather than stacking.

Rule: **when a week front-loads a stimulus, show a concrete proposed adjustment to the following week's plan; do not edit the saved plan without approval.** A plan left un-revised while the body has already absorbed its main session is worse than no plan.

## Step 5 — Re-baseline the increment

Weekly progression is judged against the **most recent actual week**, not against the last planned week.

- If actual > planned, the next week's increment shrinks automatically. An oversized week can legitimately *restore* compliance — a target that looked like a +30% jump against plan may be only +7% against reality.
- If actual < planned, the next week's target must not be calculated from the plan; it must come from the actual, or the jump arrives all at once.
- State which baseline you used, so the number is auditable.

Corollary: an accidental over-volume week is not a disaster — it raises the floor. The real cost is the lost recovery, which must be repaid at the *start* of the next week (full rest or very short easy runs for the first 1–2 days), not spread invisibly across it.

## Step 6 — Close the week and open the next one in one pass

Produce four separate proposals. By default this step is read-only. Sharing a screenshot, asking for an analysis, or opting in to routine single-session logging does not authorize any weekly-review write. For any write, present the exact destination, old and new values and individual scope; get explicit approval, then reconcile only that action.

1. **Session-level:** propose logging only sessions that carry an independent reviewable signal (key workouts, long runs, quality, races) — easy runs and cross-training belong in the weekly summary, not as standalone entries.
2. **Week-level:** propose a summary with actual volume, run count and status; the week's biggest gain, biggest problem, one adjustment for next week, health note.
3. **Next-week-level:** if the settlement changed anything about next week (volume, the long run's structure, number of quality sessions), show the proposed next-week plan diff and leave the original untouched until independently approved.
4. **Profile-level:** list proposed parameter changes separately, including their evidence. Approval to update the log or plan is not approval to edit the profile.

## Step 7 — Verdict template

Keep the weekly verdict to three lines:

```
1. Did intensity hold? Did dose hold? (name the failure that occurred)
2. Which single session produced the week's most valuable signal, and what did it prove?
3. What does this change about next week — volume baseline, key session, or recovery debt?
```

Then the recovery instruction for the next 48 h, which is the only part of the review with a deadline.
