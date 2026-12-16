# Runner capacity and feedback time

A runner is whatever executes checks: a CI job slot, a worker process, a machine.

## Replaying arrivals to compare layouts

Question: with a fixed CPU budget, is it better to run one wide runner or several narrow ones? Skip this if one person
or agent submits changes one at a time; it matters when changes arrive in overlapping bursts.

## Inputs

- A real trace of when check requests arrived over a few days, with each request's set of checks.
- Measured service times per check, **cold** (first run on a fresh checkout or empty cache) and **warm** (repeat).
- The candidate layouts: for example, one runner with 12 jobs, or two runners with 6 jobs each.

## Method

1. Replay the trace through a simple queue model for each layout, using the measured times for how long a request
   takes in that layout.
2. Record for each layout: median and 95th percentile wait, median time to result, and the time until the whole burst
   is done.
3. Check the model against one real burst before trusting its predictions.

## What to expect

In one such comparison, a single wide runner gave the best warm median (1 min 23 s) because each request got every CPU,
but two narrow runners (2 min 7 s median) finished a burst of arrivals sooner, because requests no longer waited behind
each other. Your numbers will differ; the point is that the two metrics can point different ways.

## Decide with both numbers

If people mostly wait on the first result of one change, favour the wide runner. If they submit in bursts and wait for
all of them, favour more runners. Say which you chose and why, and keep the trace so the choice can be re-checked when
the workload changes.

## Feedback as people experience it

Measure from submission to result, using the runners' own receipts (CI timestamps work). For delivery time, record
which checks held up a dependent step and count overlapping waits once. Changes landed per day give context for the
numbers.
