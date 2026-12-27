# Lead response audit

Snapshot: 2026-11-12 12:00, 13 leads, 11 answered, 2 never answered.

## Verdict: NEEDS WORK

Replies are slower than they should be, or too many leads go quiet. Fixable, see the fixes below.

## Headline numbers

| Measure | Clock time | Business-hours time |
|---|---|---|
| Median first reply | 45 min | 30 min |
| Slowest 10% (p90) | 1.0 days | 1.5 h |
| Within 5 min (goal) | 27% | 36% |
| Within 60 min (SLA) | 55% | 82% |
| Within 24 hours | 82% | 100% |
| Never answered | 2 (15%) |, |

## Where the wait comes from

- 9 leads arrived inside business hours, 4 outside it.
- Median wait for in-hours arrivals: 38 min; for after-hours arrivals: 14.7 h (clock time).
- Never answered: 1 arrived in hours, 1 arrived after hours.
  If most of the wait is after-hours arrivals, the fix is coverage (evenings/weekends). If in-hours leads wait too, the fix is routing (who owns it, and how fast).

## Never answered (2)

- L008 (website), waiting 3.8 days, arrived after hours
- L007 (google), waiting 1.9 days, arrived in hours

## By source

| Source | Leads | Answered | Never | Median (business) | Within SLA |
|---|---|---|---|---|---|
| facebook | 2 | 2 | 0 | 45 min | 100% |
| google | 4 | 3 | 1 | 45 min | 67% |
| referral | 1 | 1 | 0 | 2 min | 100% |
| website | 6 | 5 | 1 | 30 min | 80% |

## Follow-up cadence

- Median touches per answered lead: 1
- One-and-done (one touch, nothing after): 7 of 11 (64%).

## Won rate by response time (your own data)

| First reply | Leads | Won | Win rate |
|---|---|---|---|
| under 5 min | 2 | 2 | 100%, small sample, read with care |
| 5 min - 1 hour | 1 | 0 | 0%, small sample, read with care |
| 1 - 24 hours | 0 | 0 | 0%, small sample, read with care |
| over 24 hours | 0 | 0 | 0%, small sample, read with care |
| never answered | 0 | 0 | 0%, small sample, read with care |

These are your own leads, not a published study. A band with few leads can mislead, that is why small samples are flagged.

## Illustrative leak scenario (not a forecast)

2 never-answered leads x 25% close rate x $250 average job = **$125 at stake**, if those leads had behaved like your average lead. It is a scenario to size the problem, not a promise of what you will earn by replying faster.

## What to fix first

1. Cover after hours: 31% of leads arrive outside business hours. Add an after-hours acknowledgement + AI reception so those leads get a reply the same evening, not the next morning.
2. Stop losing leads to silence: 2 of 13 leads (15%) never got a first reply. Add instant acknowledgement on every channel and one named owner per lead, with automatic reassignment when nobody acts within 60 minutes.
3. Speed up in-hours handling: the median reply takes 30 business minutes. Give the owner a live queue sorted oldest-first and a 15-minute nudge when a lead waits unclaimed.
4. Follow up, don't just reply once: 64% of answered leads got one touch and nothing after. Add a 3-touch follow-up sequence (day 1, day 3, day 7) that stops the moment a lead replies.

## Rows that could not be used (2)

- line 14: skipped, duplicate lead_id 'L012' (counted once)
- line 16: skipped, unrecognised timestamp: 'not-a-date'

## What this audit cannot tell you

- Speed is not quality. A fast useless reply scores well here.
- "First response" is whatever timestamp the export records, a sent reply, a logged call, or an auto-reply. The CSV cannot tell them apart.
- Published research (HBR 2011: firms replying within an hour were ~7x more likely to qualify a lead) describes other companies in 2011. It is context, not your forecast.
