# Lead response audit

Snapshot: 2026-11-12 12:00, 16 leads, 13 answered, 3 never answered.

## Verdict: NEEDS WORK

Replies are slower than they should be, or too many leads go quiet. Fixable, see the fixes below.

## Headline numbers

| Measure | Clock time | Business-hours time |
|---|---|---|
| Median first reply | 20 min | 12 min |
| Slowest 10% (p90) | 19.3 h | 4.9 h |
| Within 5 min (goal) | 23% | 23% |
| Within 60 min (SLA) | 62% | 69% |
| Within 24 hours | 100% | 100% |
| Never answered | 3 (19%) |, |

## Where the wait comes from

- 14 leads arrived inside business hours, 2 outside it.
- Median wait for in-hours arrivals: 16 min; for after-hours arrivals: 14.7 h (clock time).
- Never answered: 2 arrived in hours, 1 arrived after hours.
  If most of the wait is after-hours arrivals, the fix is coverage (evenings/weekends). If in-hours leads wait too, the fix is routing (who owns it, and how fast).

## Never answered (3)

- E11 (portal), waiting 2.9 days, arrived in hours
- E13 (portal), waiting 1.8 days, arrived in hours
- E16 (portal), waiting 0.7 days, arrived after hours

## By source

| Source | Leads | Answered | Never | Median (business) | Within SLA |
|---|---|---|---|---|---|
| portal | 10 | 7 | 3 | 6 min | 86% |
| website | 6 | 6 | 0 | 1.4 h | 50% |

## By owner

| Owner | Leads | Answered | Never | Median (business) | Within SLA |
|---|---|---|---|---|---|
| Ana | 8 | 8 | 0 | 8 min | 100% |
| Ben | 8 | 5 | 3 | 2.5 h | 20% |

## Follow-up cadence

- Median touches per answered lead: 2
- One-and-done (one touch, nothing after): 5 of 13 (38%).

## Won rate by response time (your own data)

| First reply | Leads | Won | Win rate |
|---|---|---|---|
| under 5 min | 3 | 3 | 100%, small sample, read with care |
| 5 min - 1 hour | 5 | 2 | 40%, small sample, read with care |
| 1 - 24 hours | 5 | 0 | 0%, small sample, read with care |
| over 24 hours | 0 | 0 | 0%, small sample, read with care |
| never answered | 0 | 0 | 0%, small sample, read with care |

These are your own leads, not a published study. A band with few leads can mislead, that is why small samples are flagged.

## What to fix first

1. Stop losing leads to silence: 3 of 16 leads (19%) never got a first reply. Add instant acknowledgement on every channel and one named owner per lead, with automatic reassignment when nobody acts within 60 minutes.

## What this audit cannot tell you

- Speed is not quality. A fast useless reply scores well here.
- "First response" is whatever timestamp the export records, a sent reply, a logged call, or an auto-reply. The CSV cannot tell them apart.
- Published research (HBR 2011: firms replying within an hour were ~7x more likely to qualify a lead) describes other companies in 2011. It is context, not your forecast.
