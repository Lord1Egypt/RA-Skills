# no-show-reducer

**A booked slot that nobody uses is the most expensive kind of
nothing.** Audit your no-show rate from your own booking data, see what
it costs, flag the upcoming bookings most likely to miss, and get the
exact messages to send each one - plus the one fix that fits your numbers.

Free, local, no API key. Python standard library only, offline, your data
never leaves your machine.

## Quickstart (under 2 minutes, offline)

```bash
git clone https://github.com/3447nazmul/no-show-reducer && cd no-show-reducer
python3 scripts/no_show_reducer.py samples/clinic-appointments.csv \
  --business "Bright Smile Dental" --as-of "2026-11-12"
python3 -m unittest tests.test_no_show_reducer
```

## Input format

`appointment_id,customer_name,service,appointment_datetime,booked_datetime,status,fee,reminders,confirmed,prior_no_shows,first_visit`

- `appointment_id`, `customer_name`, `service`, `appointment_datetime`,
  `status`: required. Status is `attended`, `no-show`, `cancelled` or
  `booked` (upcoming).
- `booked_datetime`: when the booking was made, for the lead-time
  breakdown and the risk score.
- `fee`: what the visit was worth. Missing fees still count in the rate,
  just not in the money.
- `reminders`: how many reminders were sent. `confirmed`: did the
  customer reply to confirm. `prior_no_shows`: how many times this
  customer missed before. `first_visit`: first time at the business.

## Options

| Flag | Meaning |
|---|---|
| `--business "Name"` | Business name, used in every draft (required) |
| `--as-of "2026-11-12"` | Snapshot date (default: today) |
| `--out plan.md` | Save the Markdown plan |
| `--json` | Machine-readable output |

## Sample output (dental clinic, 20 appointments)

```
Verdict: LEAKING - no-show rate 31.2% (5 of 16 decided appointments).
Lost revenue: 640 (average 128 per no-show). Recoverable scenario: 218.
With a reminder: 9.1% no-show. Without one: 80.0%.
Cleaning no-shows at 60.0%, check-ups at 14.3%.
Repeat no-shows: Maria Santos, 2 no-shows, 240 lost - confirmation-required.
At risk: Omar Farouk, filling, HIGH risk (score 6).
The one fix: install the reminder ladder.
```

See `samples/sample_output.md` for the full plan.

## The rules the audit follows

- **No-show rate = no-shows / (attended + no-shows).** Cancelled
  appointments are reported separately, never counted as no-shows.
- **The verdict bands are the skill's own:** HEALTHY up to 5%, NEEDS
  WORK 5-15%, LEAKING above 15%.
- **The risk score uses the two strongest published predictors**
  (Dantas 2018): long lead time and a previous no-show, plus no
  confirmation and no reminder sent. HIGH from 4 points, MEDIUM from 2.
- **One policy, from the data, in order:** reminder timing if reminders
  halve the rate; deposit and confirmation for repeat offenders if they
  cause 30% or more of no-shows; shorten the booking window if most
  no-shows were booked 8+ days ahead; deposit on high-value appointments
  if the rate is leaking; otherwise keep the ladder and re-measure.
- **The recoverable figure is a scenario:** lost revenue x 34% (Hasvold
  and Wootton 2011, 29 studies), labelled as a scenario, never a promise.

## What makes this different

No-show advice already exists. On GitHub, the closest skill is
`SkillMedev/skills` `no-show-reduction` (25 stars) - a well-written
playbook for a local service business: measure the rate by hand, a
three-rung reminder ladder with full scripts, confirmation-required vs
assumed by slot value, deposit rules, a reschedule-not-cancel script and
repeat-offender escalation. It is one SKILL.md file with no code, no CSV
input, no tests and no per-booking risk flags. `Chili-Piper/mcp-assets`
`no-show-analyzer` analyzes enterprise sales meetings through the Chili
Piper MCP - a different audience and a different data source. On Agensi
there is no dedicated no-show skill; the nearest listings are a personal
appointment tracker and a booking-workflow blueprint. "No-show Killer"
(Makani Tech) is a free n8n workflow, not a skill, and needs a WhatsApp
Business API key.

This skill is the tool that playbook points at but does not ship:

- **Computed from the booking CSV, not counted by hand.** Rate and cost
  by service, day of week, lead-time bucket and reminder status, plus a
  weekly trend. The owner sees WHERE the no-shows come from.
- **Risk flags on upcoming bookings, before they happen.** A score from
  the published predictors, so the owner calls the risky ones first.
- **Repeat offenders computed from the data.** Who no-showed twice or
  more, what they cost, and the escalation that applies - nobody has to
  remember.
- **Drafts from the booking itself.** Confirm, 24-hour reminder,
  morning-of and same-day follow-up, each carrying the customer's name,
  service, date, time and fee. No placeholders left to fill in.
- **One policy from the numbers.** Not a fixed ladder for every business.

## The research behind the numbers

- **Dantas et al. 2018, Health Policy** - systematic review of 105
  studies: average no-show rate about **23%** across specialties
  (13.2% Oceania to 43% Africa; dental 15-25%).
- **Hasvold & Wootton 2011, J Telemed Telecare** - systematic review of
  29 studies: reminders cut non-attendance by a weighted mean **34%**
  (automated 29%, manual phone calls 39%).
- **Gurol-Urganci et al., Cochrane 2013** - text reminders raised
  attendance from **67.8% to 78.6%**.
- **Robotham et al., BMJ Open 2016** - meta-analysis of 21 RCTs: text
  reminders 15% no-show vs 21% without.

See `docs/evidence.md` for every quoted number with its source, date and
caveats.

## Honest limits

- The skill measures and drafts. It does not send reminders and does not
  connect to any booking system in v0.1.0. The owner exports a CSV.
- The 34% reminder effect is a scenario input on the owner's own lost
  revenue, never a promise of what this business will recover.
- The risk score is a ranking aid. It never predicts a single booking.
- The verdict bands follow SkillMedev's red lines and the clinic
  averages, not a clinical standard.
- Built for clinics, trades and tutors (12-25% rates), not salons (1-4%).

## Tests

46 tests, all green across 4 consecutive runs (~2.0s). Every expected
value is hand-computed from the sample CSVs. See `MEASUREMENTS.md`.
