---
license: MIT-0
name: iron-bird-causes
description: Investigate a failure without confusing the visible symptom with its cause. Compare rival predictions and choose a distinguishing check.
---

# What happened before the joint opened?

Use on paper or in conversation without plugins. Start with a description
that two people who disagree about the cause could both sign.

## Investigation sheet

Record the incident ID, author, date, specimen, build revision, operating
conditions and evidence sources. Separate what was seen from what was
expected. Mark gaps in timing, attribution and measurement resolution.

For each possible cause, write:
- Mechanism and prediction: what would differ if this were true?
- Supporting record and strongest contrary record, with scope and limits.
- Next check, owner and predicted outcomes under each explanation.
- Status, uncertainty and what would change your mind.

Keep the prior sheet when adding evidence. Missing records are not contrary
evidence. Ask whether the mechanisms could interact or a third cause could
explain the same symptom. Distinguish immediate containment from a fix.

## Synthetic bridge case A, joint J3

The observer reports early separation during loading. A still image shows
the gap. It cannot establish the load history or whether twist preceded
opening. The cure history of adhesive X is unknown.

**Incomplete cure.** Reduced bond strength could permit early separation.
A verified short cure interval would support this explanation. A matching
batch record showing the specified time and conditions would weaken it,
but would not prove the bond was sound. Ask the build lead for A's original
mix and cure log and the applicable specification.

**Twist.** Off-centre loading could peel the joint. Rotation before the
first gap would support this sequence. Adequate synchronized views showing
no prior rotation would weaken it. Ask the test lead for placement records
and time-aligned views of A. Rotation seen only after opening may be an
effect. If timing uncertainty overlaps the gap onset, leave order unknown.

**Disposition: both open.** A short cure record would not resolve twist;
a clear rotation sequence would not establish cure. Hold reliance on J3
and request the records above. Do not authorize another load or declare a
root cause from this exercise.

Optional desk check: run node causes.test.mjs here with Node 24. The
synthetic time intervals below are in milliseconds on one clock, including
timing uncertainty. They are alternatives, not observations of the incident.

```json
{"specimen":"A","joint":"J3","gap":[90,100],"rotation":{"prior":[50,60],"ambiguous":[85,95],"later":[105,120]}}
```
