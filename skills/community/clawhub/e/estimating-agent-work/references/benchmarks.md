# Benchmarks for AI-worked tasks

These figures come from a single task tracker, where AI agents did the work and a person asked, answered questions and reviewed. The history ran to thousands of finished tasks and stretches of work, plus many scheduled routine runs, all from recent months. The work was a broad mix of building, writing, research and admin. All figures are medians or percentiles, in minutes, unless stated.

They describe one setup. Your models, tools, task mix and owner will differ. Use these until your own log has a few dozen finished stretches, then use yours.

## How things were measured

- Stretch. One continuous spell of a task being in progress, from the moment work starts (or restarts after an answer) until it goes back to the person as a question or for review, or to wait on someone outside. Pauses ended a stretch and were left out of every comparison.
- Active time. The union of the time any agent turn, helper agent or background process for that task was running inside the stretch. Overlaps count once.
- Status time. How long the task was marked as in progress, whether or not anything ran.
- Elapsed time. From the task being created to its last stretch ending.

## Where the time goes

| Measure, per finished task | 25th | Median | 75th | 90th |
|---|---|---|---|---|
| Active time | 8 | 29 | 79 | 185 |
| Status time | 22 | 72 | 415 | 4,660 |
| Elapsed time | 34 | 109 | 600 | 6,210 |

- Active time was a median of about 31% of elapsed time.
- The mean was about 3.6 times the median for active time, about 25 times for elapsed time and about 34 times for status time.
- Of stretches over an hour long, more than half were over 80% idle. They were marked in progress while waiting on a scheduled check or simply left open.
- About a third of tasks needed two or more stretches, and about one in eight needed four or more.

## By kind of stretch (active time)

| Kind | 25th | Median | 75th | 90th |
|---|---|---|---|---|
| First stretch of new work | 7 | 22 | 53 | 115 |
| Follow-up stretch | 0.7 | 2.3 | 12 | 56 |

## By type of work (active time per task, median)

Broad groups, because the type mix of one tracker says little about yours. A task with several types counts in each.

| Type of work | Active per task |
|---|---|
| Building (code, apps, web pages) | 45 to 55 |
| Writing and research | 57 to 66 |
| Admin, email, finance and routine upkeep | 9 to 23 |

## By number of helpers or background processes (per task)

| Helpers | Active median | Active 75th |
|---|---|---|
| None | 15 | 39 |
| 1 or 2 | 73 | 127 |
| 3 to 5 | 140 | 211 |
| 6 or more | 293 | 501 |

Over a quarter of these helpers were background processes (builds, test runs, scripts), not agents. Their run time counts towards active time, so part of the link is built in.

## Questions to the owner

One owner's answer times. They will not transfer to another person.

| Measure | Median | 75th | 90th |
|---|---|---|---|
| Answer time, asked in working hours | 1.2 | 6 | 31 |
| Answer time, asked in the evening | 2.2 | 22 | 182 |
| Answer time, asked overnight | 2.8 | 74 | 394 |

| Questions in the task | Elapsed median | Active median |
|---|---|---|
| None | 72 | 24 |
| 1 | 70 | 10 |
| 2 or 3 | 181 | 17 |
| 4 or more | 1,452 | 94 |

A question here is any single decision put to the owner, so several can go in one round trip. One question barely moved elapsed time because answers came quickly in working hours. Many questions mostly meant a big task, and the overnight tail added hours.

## What predicted active time (rank correlation)

| Signal | With active time | Known up front? |
|---|---|---|
| Model calls made | 0.91 | No |
| Tokens used | 0.91 | No |
| Labelled micro-steps logged | 0.88 | No |
| Helpers or background processes | 0.64 | Partly, from the plan |
| Agent turns | 0.55 | No |
| Request length | 0.24 | Yes |
| Questions to the owner | 0.23 | Partly |

The strong signals are only known afterwards. They are useful for sizing finished work in your history (the work ran at a median of about 0.6 active minutes per labelled micro-step and about 2,000 output tokens per active minute). Up front, the plan is the better guide.

## Backtests

Point estimate (median of comparables), each stretch predicted only from stretches that finished before it. Share within ±50% of the actual.

| Grouping | On status time | On active time |
|---|---|---|
| Everything in one pool | 16% | 20% |
| By kind of stretch | 19% | 28% |
| By kind and type of work | 22% | 30% |

Range estimate on active time, grouped by kind and type, same rule. The 25th to 75th percentile range held 49% of actuals and the 10th to 90th held 78%, close to the 50% and 80% they should hold.

Conditioning on time already run (the median of only those comparables that ran at least this long) was tested on status time for new-work stretches, comparing each with all the others. The share of totals within ±50% rose from 28% at the start to 41% after an hour and 46% after two hours. Part of that rise is mechanical, since the time already run is part of the total. It shows the estimate should move as time passes. It was not tested as a time-left figure.

Scheduled routines that do real work were the most predictable. Leaving out near-instant runs, a run's length came within ±50% of the median of that routine's previous runs about two times in three. The 90th percentile run of a typical routine was about three times its median, and much more for routines whose runs vary between a quick check and a full job.

## Agents' own estimates

A small set from one setup, gathered over a short period, so treat it as a direction, not a precise figure.

- First estimates (about a dozen finished). The median actual was 0.3 of the estimate. All but one finished early. Under a third landed within ±50%.
- Revised estimates partway through (six finished) were not much better (median 0.37).
- Projecting the time left from the rate of finished plan steps (time so far divided by steps done, times steps left), with two or more steps done, landed within ±50% in four of six updates, against one of six for the agent's own revised figure on the same updates. The median miss was about 4 minutes against about 16.
- With only one step done, the same projection under-ran badly in four of five updates (by three to nine times), because the first step included reading and planning.
- Projecting from labelled micro-steps instead, at a quarter or half of the steps, landed within ±50% only about one time in six. Those steps arrive in bursts.
- A history-based estimate built on status time also ran long (median actual 0.34 of the estimate), because the history it drew on included parked time.
