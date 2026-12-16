---
name: measure-performance
description: Measures how quickly something responds (a screen, page, API call or command) and whether a change is a real improvement. Use when asked to make something faster or smoother, compare devices or setups, choose a quality tier for slow devices, or prove or disprove a performance claim.
---

# Measure performance

Keep responses quick and memory bounded on the weakest setup you support (the oldest phone, the smallest server).
Never trade correctness for speed: results must stay the same at equal settings. Use only the devices and machines you
were given.

## The work

1. Pick what applies: trigger to visible response, time to first useful and to settled result, frame intervals, peak
   memory ([what to measure](references/what-to-measure.md)).
2. Replay the same workflow and the same data on every target in scope, at the sizes your users really have. Small
   inputs belong in unit tests of behaviour.
3. Run short interactions and sustained repeated ones. Run with and without tracing to learn its cost.
4. Compare against a baseline you have measured against itself first (an A/A run).

## Traps

- Label where each number came from (virtual or real display, fresh profile or warm cache, local or remote). They can
  differ several-fold: one first-drag measurement was about 300 ms on a virtual display and about 50 ms on a real one.
- Do not call a run "cold" unless you flushed the caches.
- Realistic-size runs can write gigabytes. Delete the exports, partial files and caches you created the same day, once
  the report has the numbers, and nothing else. Run heavy ones on a machine that does not need the screen or capacity
  you are working on.

## Done when

A change counts only when it is repeatable, visible to a person and outside the baseline's own variance. A one-off
tail is reported with its system-pressure reading, not dropped.

## Read more

- [references/what-to-measure.md](references/what-to-measure.md): when choosing measures and thresholds.
- [references/judging-runs.md](references/judging-runs.md): when judging a run or comparing builds, and for the report
  format.
- [replay-user-flows](../replay-user-flows/SKILL.md): when driving the app through real controls while you measure.
