---
name: growth-autopsy
description: "Diagnose a change in conversion or growth using funnel losses and audience mix. Use when aggregate performance drops or segments disagree."
---

# Growth Autopsy

## Verify the signal

Obtain event definitions, population, dates, source grain and the decision at stake. Check logging changes, deduplication, delayed conversions and exposure windows before diagnosing demand. Use aggregated or redacted data. If snapshots are incomplete, label the missing periods.

## Decompose

For a nested funnel compute distinct entrants, completed steps, conditional rates and absolute losses. Compare matched periods. For a segmented rate, hold the old segment weights fixed and apply new within-segment rates. Subtract the old aggregate for the within effect, then subtract the fixed-weight rate from the new aggregate for the mix effect. Require consistent exhaustive segments and flag new or absent groups. Show percentage points and reconcile both effects to the total change.

## Decide what to investigate

Rank hypotheses by recoverable volume, evidence strength and cost of falsification. Return a waterfall table, a measurement caveat and the cheapest test that could rule out the leading cause. Do not claim causation from a before/after comparison. Make no live changes.

## Worked example

Segment rates stay at 20% and 5%. The first segment falls from 80% to 40% of traffic. Diagnose the drop.

Overall conversion moves from 17% to 11%, a six-point mix effect with zero within effect.

**Boundary case** — The second segment was not measured before. Flag the missing baseline and withhold the full attribution.
