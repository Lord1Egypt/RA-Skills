# Calibrating estimates against actuals

An estimate nobody checks drifts. Keep a log, review it weekly, and feed the result back into the next estimate.

## The log

Two plain CSV files are enough. A spreadsheet or a table in your tracker works the same way. Save them as UTF-8.

Past stretches, one row per finished stretch (the history the next estimate is built from).

```
kind,type,active_minutes,status_minutes,helpers,ended
new,build,42,55,1,2025-01-14T10:31
reply,build,3,4,0,2025-01-14T11:02
routine,weekly-report,6,6,0,2025-01-15T07:06
```

- kind is new, reply or routine (see step 2 of the skill). For a routine, put the routine's name in type.
- active_minutes is the time an agent, helper or background process was actually running. If you can't measure it, leave it blank and the script falls back to status_minutes, with a warning that those figures run long.
- ended is when the stretch ended, used to keep the history recent.
- Leave out stretches that ended in a pause or were mostly parked.

Estimates, one row per estimate given.

```
task,stretch_start,made_at,estimate_minutes,low,high,source,steps_done,steps_total,ended_at
T1,2025-01-14T09:49,2025-01-14T09:50,40,20,60,judgement,0,5,2025-01-14T10:31
T1,2025-01-14T09:49,2025-01-14T10:05,20,,,step-rate,2,5,2025-01-14T10:31
```

- estimate_minutes is the time left from made_at, as you gave it. low and high are the range you gave, if any.
- source is where the figure came from. judgement for your own figure, history for a base-rate figure, step-rate for a projection from finished steps.
- ended_at is filled in when the stretch ends (it goes to the person as a question or for review, or to wait on someone outside). Leave it blank while running.
- Use ISO dates and one timezone throughout. If some times carry a timezone and some don't, the script treats the bare ones as UTC.

## The weekly review

```
python3 scripts/estimate.py calibrate estimates.csv
```

It reports these, for first estimates and for all updates, and for each source separately.

- the median of actual divided by estimated (1.0 is perfect, below 1 means you run long),
- the share within ±25% and within ±50%,
- the share that finished early,
- how often the actual fell inside the range you gave, where you gave one,
- the correction factor for judgement figures.

Read it with these questions.

1. Is the median ratio for judgement figures far from 1? Then apply the factor (below).
2. Do the ranges hold about half of actuals for a 25th to 75th range? Far fewer means your ranges are too narrow. Far more means they are too wide to help.
3. Are the misses concentrated in one kind or type? Fix that group's base rate or its plan steps, not the whole method.
4. Do step-rate figures beat judgement ones? If not, check the steps are of similar size.

## Applying a correction factor

- Factor = median of actual divided by estimated, over the first judgement estimates of your last 10 to 30 finished stretches from the last month.
- Wait for 10 before applying it. Fewer swings too much.
- Apply it to judgement figures only. History and step-rate figures are already in measured terms, and putting them in the ratio would make the factor measure the method instead of your judgement.
- Allow a wide band (the script keeps it between 0.2 and 4 and says when it clamps). A tight band hides the bias you are trying to remove.
- Recompute weekly. As your judgement improves the factor moves towards 1.

## Projecting from the step rate

From two finished steps onwards, the time left is this.

```
time_left = (now - stretch_start) / steps_done * (steps_total - steps_done)
```

Use plan-level steps that each take a similar effort. If one step is much bigger (a long build, a full test run), split it or weight it. After only one step, keep the base-rate figure, because the first step includes reading and planning. Keep the base-rate range beside the projection until about half the steps are done.

## Finding the range for a new stretch

```
python3 scripts/estimate.py range history.csv --kind new --type build
python3 scripts/estimate.py range history.csv --kind new --type build --elapsed 30
```

It prints the median, the 25th to 75th range and the 10th to 90th, and how many comparables they rest on, using the last 60 days by default (`--days` changes it). With fewer than six of that type it widens to the whole kind and says so, and it warns when even the whole kind is thin. With `--elapsed`, only comparables that ran longer than that are used, so the figure moves as the stretch goes on. Once three quarters of comparables have already finished, it says the stretch is in the long tail instead of giving a finish time.
