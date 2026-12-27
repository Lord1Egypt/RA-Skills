---
name: estimating-agent-work
description: Use when someone asks how long a task will take, when an agent starts work that someone is waiting on, or when progress changes and the time left should move. Estimates time for AI-worked tasks from comparable past work and the plan, updates it from the rate of progress and checks every estimate against what happened.
license: MIT
metadata:
  summary: "Honest time estimates for AI agent work, from past tasks and the plan, updated as steps finish and checked against actuals."
  author: TechTeamUp
  version: "1.1"
---

# Estimating how long agent work will take

People waiting on an agent want two things. How long until it comes back to them, and how far along it is. An agent asked to guess tends to give a confident single figure with nothing behind it. The fix is to estimate from measured past work, give a range, plan in steps, move the estimate as those steps finish, and log every estimate next to the actual so the next one is better.

The method and figures here come from measuring thousands of real agent tasks in a single task tracker (stretches of work, agent turns, helper runs, questions to the owner and scheduled routine runs) and backtesting several ways of estimating against them. The numbers are in `references/benchmarks.md`. They describe one setup. Treat them as a starting point and replace them with your own as soon as you have a few dozen finished stretches.

## When to use

- Someone asks "how long will this take?" or "when will it be done?".
- You start work someone is waiting on, especially in a tracker that shows time left.
- A step finishes, the plan changes, a helper starts, or you ask the owner something.
- You review how good your estimates have been.

A one-line answer given in the same reply needs no estimate. If people will do the work, such as a builder, a solicitor or the owner, use their quote or their own past times. The figures here don't apply to them.

## Method

### 1. Decide which clock you are estimating

Elapsed time on a task is several different clocks added together. Estimate them separately and never present one as another.

- Active time. The agent or one of its helpers is actually running.
- Waits inside the work. A build, a test run, a large download, a video render or a scheduled check the work can't skip.
- Owner time. The task is waiting for the person to answer a question, approve or review.
- Outside time. A third party, a scheduled date or a queue holds it.
- Parked time. The task is marked as in progress but nothing is running and nothing is due.

What the person usually wants is the time until the work comes back to them, as a question or for review. That is active time plus the waits inside the work, plus the queue delay before the agent starts if there is one (measure it as the time from the request to the first sign of the agent working). Active-time figures from history are a lower bound when the work includes waits, so add the waits you know about. Questions you will need to ask later get their own estimate.

Check: you can say which clocks your number covers, and it leaves out owner and outside time.

### 2. Classify the stretch

A stretch is one spell of work, from starting (or restarting after an answer) to handing back. What kind of stretch it is was the strongest grouping in the data.

- First stretch of new work. Reading the request, planning and doing the bulk of it. In the measured data the middle active time was about 20 minutes and a quarter ran over about 50.
- Follow-up after an answer or a small change. Usually a few minutes of active time. Three in four took under 12.
- A scheduled routine run. Estimate from that routine's own recent runs. Routines that do real work were the most predictable work measured.

The type of work adds a little more. Per task, build, design and writing work took about two to five times the active time of admin and email work. Group by kind first, then by type when you have enough comparables.

Check: the comparables you are about to use are the same kind of stretch as this one.

### 3. Start from the base rate of comparable work

Collect durations of comparable past stretches. Use active minutes where you can measure them. Status time ("how long was it marked as in progress") includes parked time and inflates estimates badly.

- Take the median as the anchor and the 25th and 75th percentiles as the range. Never use the mean. Agent work has a long tail, and the mean sat at about three to thirty times the median depending on the clock.
- Give the range with the middle figure. In backtests a single middle figure landed within ±50% of the actual less than a third of the time, while the 25th to 75th percentile range held about half of actuals and the 10th to 90th held about four in five. That is what well-calibrated ranges should do.
- Say how many comparables it rests on.

With no finished work to compare, build the figure from the job. List what the agent will read, write, run and wait for, and use any speeds you've seen from it. A letter may take seconds and a full audit hours. For multi-step tracked work, the measured data is a cross-check, with a middle of about 20 minutes of active time (range 7 to 50) for the first stretch and about 2 (range 1 to 12) for a follow-up. If you have nothing to go on, give a wide range from the job's size, say that it rests on no comparables, and replace it once two steps are done. Start logging today so you stop needing these.

If you have no tracker, you can still measure active time. Note the time each agent turn and each helper run starts and ends (most agent tools log this), and add up the time when at least one was running.

Check: the estimate has a middle, a range and a count of comparables.

### 4. Plan, then adjust the base rate

Before there is a plan, give the base rate for the kind of stretch and say it is a first figure. As soon as you have planned, write the plan as a short list of steps that are outcomes of similar size (not tool calls), and adjust.

- Parallel helpers or background jobs are the clearest up-front sign of a big task. Per task, those that used none had a middle of about 15 active minutes, one or two about 70, three to five about 140, and six or more about 290. Part of that link comes from helpers' own run time, so treat it as a sizing guide, not a law.
- Judge the rest from the plan itself. How much has to be built, changed or checked, and which steps carry known waits (step 1).
- Don't size from the length of the request. Long briefs were barely slower than short ones (rank correlation about 0.2). How many questions a task needed was just as weak a guide to active time. Questions mostly add owner time (step 6).

Check: any move away from the base rate names what in the plan justifies it.

### 5. Check your own figure against the base rate

In the data, agents' own first estimates ran long. The work took a median of 0.3 of the quoted time and nearly all finished early. That rests on only about a dozen finished estimates from one setup, so take the direction, not the size. Your agent may run the other way. The defence is the same either way.

- Before you give a figure from judgement, compare it with the base rate from step 3. If it is far outside the 10th to 90th range, either the plan shows why or the figure is wrong.
- Once you have 10 or more finished estimates of your own made by judgement, multiply new judgement figures by the median of actual divided by estimated from the last month. Keep figures from history or the step rate out of this ratio (see `references/calibration.md`).
- Allow a wide band for the factor. Capping it at, say, 0.5 still leaves times well over the real ones when the measured ratio is 0.3.

Check: the figure you give either sits inside the base-rate range or names the reason it doesn't.

### 6. Give owner time separately when the work needs answers

If the work will need the owner's answer before it can finish, give two figures. The agent part, and the likely wait. Wait times depend entirely on the person. The owner in the measured data answered in a median of about a minute during working hours, yet questions asked in the evening or overnight had a one-in-ten tail of three to seven hours. Measure your own owner's times instead of borrowing these.

- Ask questions early and together, so the wait overlaps work you can still do.
- Never fold the wait into the agent part. It makes the agent look slow and hides that the delay is the open question.

Check: an estimate that includes a question gives the wait on its own line.

### 7. Update the estimate as work happens

Give a fresh estimate when a planned step finishes, the plan changes, a helper starts or ends, or you ask a question. Keep the step counts current (done and total).

- From two finished plan steps onwards, project from the rate so far. Time left is roughly the time per finished step times the steps left. Keep the base-rate range beside it until about half the steps are done. In a small measured set (six updates) this landed within ±50% four times against once for the agent's own revised figure, with a median miss of about 4 minutes against about 16.
- After only one step, don't project. The first step usually includes reading and planning, so it runs at a different speed. At one step done the projection under-ran badly (by three to nine times in four of five cases).
- Helpers running in parallel make finished steps arrive in bursts. Count a step when its result is in, and don't let a burst halve the time left.
- Use plan-level steps. Projecting from tool calls or micro-steps was poor (about one in six within ±50%).
- If the plan grows, raise the total. A percentage that goes backwards is honest. One that sits at 90% for an hour is not.
- Past about three quarters of comparable work, what is left is a long tail. Say "running longer than most similar work, now at N minutes" and what is holding it. Don't invent a fresh finish time every few minutes.

Check: the latest estimate was given after the latest change, and its percentage comes from steps actually finished.

### 8. Few comparables and outliers

- Fewer than about six comparables of the same kind and type. Fall back to the wider pool (same kind of stretch, any type, or every routine for a new routine), widen the range and say so.
- Outliers. Keep long cases in the history, because the tail is real. Leave out only stretches that ended in a pause or were mostly parked. In the data more than half of stretches longer than an hour were over 80% idle, so status-time history is full of them.
- Recency. Use the last month or two. Models, tools and the agent's own skills change, and older work runs at a different speed.

Check: a thin or fallback base is named as such in the estimate.

### 9. Log every estimate and compare it with the actual

Record each estimate when you give it, with where it came from (judgement, history or step rate), then the actual when the stretch ends. The layout and the weekly review are in `references/calibration.md`, and `scripts/estimate.py` computes the range and the calibration from plain CSV files.

- Judge the first estimate in each stretch. That is the one people plan around.
- Track the median of actual divided by estimated, the share within ±25% and ±50%, and how often the actual fell inside the range you gave. A well-calibrated 25th to 75th range holds about half of actuals.
- Feed finished durations back into step 3 and the judgement ratio into step 5.

Check: every finished stretch has an estimate and an actual in the log.

## How to say it

Lead with time left and how far along, in that order. "About 25 minutes left, 2 of 5 steps done." Add the range when it is wide ("usually 15 to 40 minutes for work like this"). Give a finish clock time only on request, because time left is what lets someone decide whether to walk away.

## Done means

Every stretch of work someone waits on has an estimate on the right clock, built from comparable work and the plan, checked against the base rate, updated as steps finish, and logged next to its actual so the next estimate is better.

## Common mistakes

- Estimating from how long tasks were marked as in progress. That includes parked time and inflates every figure.
- A single figure with no range. Most single figures miss.
- Never comparing estimates with actuals, so the same bias repeats for months.

## References

- references/benchmarks.md holds the measured figures, how each was measured, and the backtests behind the method.
- references/calibration.md gives the estimate log layout, the weekly calibration review and how to apply a correction factor.
- scripts/estimate.py is a standard-library Python script. `range` gives the middle and range for a new stretch from a CSV of past stretches, and `calibrate` reports estimate accuracy and the correction factor from an estimate log.
