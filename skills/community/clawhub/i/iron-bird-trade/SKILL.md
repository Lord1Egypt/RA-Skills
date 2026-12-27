---
license: MIT-0
name: iron-bird-trade
description: Compare design options with a weighted decision matrix and find which priority changes the recommendation.
---

# Which fixture would you choose for a traveling lab?

Work on paper or in conversation without plugins. Ask who owns the decision,
what must hold regardless of score, and which tradeoffs are acceptable.
Screen mandatory constraints first. No weight compensates for a failed
safety requirement. Hold options with unknown mandatory checks.

## Decision sheet

Record the decision, owner, date, revision and operating scenario. For each
option keep its ID, constraints, measurements, units, sources and uncertainty.
Agree on scoring anchors and directions before ranking. Assign weights
summing to 100% based on the value of moving between each pair of anchors.
Use a weighted sum only if the tradeoffs are reasonably independent.

Keep missing values unknown. Request the missing evidence; do not insert
zero, drop the criterion or redistribute its weight. Keep the unranked row.
Recalculate with another plausible priority and report ties. Save both
rankings, rejected alternatives, reasons, unresolved assumptions and the
next decision. If uncertainty can reverse the order, say so.

## Synthetic study T1, revision 1

Assume all three fixtures meet the same mandatory constraints. Compare
carried mass in kg and setup time in minutes. Lower is better. For this
exercise use fixed linear scores: mass points = 10 − kg; setup points =
(20 − minutes) / 2. Only use these scales within 0–10 kg and 0–20 minutes.
The lab lead values portability on trips and quick setup between classes.

| Fixture | kg | minutes | Mass points | Setup points | Trip 75:25 | Class 25:75 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 2 | 14 | 8 | 3 | 6.75 | 4.25 |
| B | 6 | 6 | 4 | 7 | 4.75 | 6.25 |
| C | 3 | unknown | 7 | unknown | unranked | unranked |

For A on a trip: 0.75 × 8 + 0.25 × 3 = 6.75. Keep the measurements
fixed. With mass weight w and time weight 1 − w, A scores 3 + 5w and
B scores 7 − 3w. They tie at w = 0.5 with 5.5 points each.

Favor A for travel, rejecting B for its extra 4 kg. Favor B between
classes, rejecting A for its extra 8 minutes. Neither recommendation
settles the purchase. Ask the lab lead to confirm the usage mix and
time C under the same protocol before deciding.

Optional: run node trade.test.mjs in this folder to check the example.

## Synthetic T1, revision 2: enforce limits before scoring

For a new set of fixtures use a 100 g cap, 20 minute limit and 25% mass
weight. Fast (101 g, 1 minute) would lead if the cap were 101 g. At 100 g
exclude Fast for mass. Light (100 g, 10 minutes) qualifies at the boundary
and scores 6.225. Hold Pending (unknown mass, zero minutes) without a score.

Run node --test trade.test.mjs here. To reuse the example, import rankTrade
from ./trade.mjs. Supply revision (positive integer), maxMassG, maxMinutes,
massWeight (0–1) and options with distinct id, revision, massG and minutes.
Use grams, not kg. Both caps are inclusive within the original scoring
ranges. Record every reason even for zero-weight criteria. A stale option
cannot win. An empty winners list means no recommendation. Ties use exact
numeric equality; this does not model uncertainty or verify measurements.
