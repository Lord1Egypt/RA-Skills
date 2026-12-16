# Judging a replay or a benchmark

## Correctness before speed

- Compare exact digests of the output (the saved and reopened file, the response body, the result table) with the
  baseline, and for images the dimensions, colour and alpha.
- Check that each receipt identifies its output and belongs to the input that started it.
- A reproduced correctness failure (a lost edit, an out-of-memory exit on supported input) can block a change on a
  single run.
- If the two builds produced different output for the same input (for example a drawing saved with fewer points), the
  faster one is "degraded input": report the difference, not a speed-up.

## Timing

- Start every session with an **A/A run**: the baseline build against itself, with the measuring tool's own overhead
  included. The spread is your noise floor.
- A change counts when it is repeatable, visible to a person, and outside that variance.
- Prove the harness can see a regression: inject a known delay and check that it shows up.
- Stress the machine (for example a CPU quota) once, to see how the numbers move under pressure.
- Report the first run, the warm median and the raw samples. Report a one-off tail with the pressure reading beside it.
- Time the observer: screenshots, tracing and accessibility-tree queries can dominate. Find the target node once, then
  poll its property directly, and time those calls separately so a slow query is not counted as app work.
- A sampler that takes no frame until the input call returns has no onset for a drag, only an end. Do not quote it as
  press-to-first-frame.

## Memory

- Judge what stays after all jobs end against the documented cache budgets, if there are any, and flag growth across
  comparable repeated loops.
- Report peaks, but do not fail on them until you have calibrated them.

## Reporting

One dated report: build and data identity (hashes), device and display, the three or four numbers above for each run,
the raw samples, failures and skipped runs. Thresholds wait for your own calibration; until then a flag is a review
finding, not something that blocks a change.
