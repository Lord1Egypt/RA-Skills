---
name: no-show-reducer
description: Audit appointment no-shows from a booking CSV — your own no-show rate and its cost, the rate by service, day, lead time and reminder status, a risk flag on each upcoming booking, the confirm/remind/reschedule messages, and one policy fix that fits the numbers. Deterministic stdlib CLI, offline, free, no API key.
---

# no-show-reducer

## When to use this skill

A small service business loses booked slots to no-shows: clinics,
dentists, physiotherapists, tutors, tradespeople. Use it to audit the
problem from the business's own booking data, flag the upcoming bookings
most likely to miss, and draft the messages that prevent the next miss.

Do not use it for salons. Salon no-shows run 1-4% (Zenoti 2026 platform
data), so the audit would solve a 2% problem. Do not use it to send
messages; the skill measures and drafts, the owner (or their booking
tool) sends.

## The workflow

### 1. Get the booking CSV

Ask the user for a CSV export from their booking system or spreadsheet.
The columns the tool reads:

- Required: `appointment_id`, `customer_name`, `service`,
  `appointment_datetime`, `status` (attended / no-show / cancelled /
  booked).
- Optional: `booked_datetime`, `fee`, `reminders` (how many were sent),
  `confirmed` (yes/no), `prior_no_shows`, `first_visit` (yes/no).

If the export is missing the required columns, stop and say so plainly.
Do not invent appointments or fees. See `docs/audit-guide.md` for how to
export from common booking tools.

### 2. Run the audit

```bash
python3 scripts/no_show_reducer.py bookings.csv \
  --business "Bright Smile Dental" --as-of "2026-11-12"
```

Useful flags:

- `--out plan.md` to save the plan, `--json` for machine-readable output.
- `--as-of` sets the snapshot date (default: today). Upcoming means a
  `booked` row on or after that date.

The tool runs offline and writes nothing unless `--out` is given.

### 3. Present the audit in plain English

Read the report and tell the user, in their own language:

- The verdict (HEALTHY up to 5%, NEEDS WORK 5-15%, LEAKING above 15%)
  and the no-show rate behind it.
- The money: lost revenue from no-shows, and the recoverable scenario at
  34% (Hasvold and Wootton 2011), labelled as a scenario, never a promise.
- Which segment carries the problem (service, day, lead time, reminder
  status) - the numbers, not a guess.
- Who no-showed twice or more, and what to do about them
  (confirmation-required; deposit at 3 or more).
- The upcoming bookings at risk, in risk order, and what to send each one.

### 4. Send the messages

The skill does not send anything. The user sends each draft as written,
or pastes it into their booking tool. After sending, update `reminders`
and `confirmed` in the booking CSV, so the next audit measures the effect
instead of repeating the same advice.

### 5. Repeat monthly

Re-run with the updated CSV. The weekly trend shows whether the rate is
getting worse or better. A single month's rate cannot.

## Rules

- The CSV is the only evidence. Never quote a number the audit does not
  contain.
- Cancelled appointments are not no-shows. They are reported separately
  and excluded from the rate.
- The risk score ranks upcoming bookings. It never predicts a single
  booking.
- Never promise a recovery rate. The 34% figure is a scenario input on
  the owner's own lost revenue.
- A draft never contains a placeholder the user must fill in from memory.
  Every field comes from the booking row.
