---
name: g1-study-planner
description: Build a day-by-day study plan for the Ontario G1 knowledge test from the days left, daily study time, weak topics and recent practice scores.
homepage: https://practiceg1test.com/
---

# G1 Study Planner

## Purpose
Turn a learner's schedule and weak spots into a realistic day-by-day plan for the Ontario G1 knowledge test (road signs and rules of the road, 80% total needed).

## When to use
- A learner says when their G1 test is and wants a study schedule.
- A learner shares practice scores or topics they keep missing and wants to know what to study first.
- A learner has only a few days left and needs a short plan.

## Inputs
- `days`: days until the test (1 to 60), or a test date.
- `minutesPerDay`: study time per day (10 to 240, default 40).
- `weak`: weak topics, any of: Regulatory signs; Warning and temporary signs; Sign shapes, colours and school signs; G1 licence conditions; Right of way; Intersections, lights and roundabouts; School buses and streetcars; Speed limits and following distance; Parking and stopping; Sharing the road; Night driving and bad weather; Demerit points and penalties; Freeways.
- `signsScore`, `rulesScore`: optional recent section scores in percent.

## Procedure
1. Ask for the test date (or days left) and daily study time if missing. Ask which topics feel weak and for recent signs/rules scores if the learner has them.
2. Run the planner: `node planner.js --days 10 --minutes 40 --weak right-of-way,parking --signs 85 --rules 65` (use `--json` for structured output). Or import `plan()` from `planner.js`.
3. The planner puts weak topics first, then the weaker section if one scored under 80%, then the remaining topics. The first third of the plan focuses on learning, the rest on drills and practice tests. Mock exams are spaced through the plan, including the day before the test when there are 3 or more days. The last day is a light review.
4. Present the plan day by day with minutes per block, and explain why the weak topics come first.
5. Offer to adjust the plan if the learner's schedule changes or new scores come in.

## Outputs
A plan with total study hours, mock exam days, focus topics, and for each day: date, phase (learn, practise, mock exam, day before the test) and timed blocks.

## Notes
Study aid only. A plan is a guide, not a guarantee. Not affiliated with, or endorsed by, the MTO, DriveTest or ServiceOntario.

## Reference
Free Ontario G1 practice tests: [G1 practice test](https://practiceg1test.com/)
Source: https://github.com/nbkdevs/g1-study-planner
