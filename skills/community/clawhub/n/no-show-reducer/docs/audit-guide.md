# Audit guide: getting a booking export worth auditing

The audit is only as good as the booking list. This guide covers the
columns, the sources, and the habits that keep the audit honest.

## Columns

| Column | Required | Meaning |
|---|---|---|
| `appointment_id` | Yes | One stable id per appointment. Duplicates are counted once and flagged. |
| `customer_name` | Yes | Full name. The tool uses the first name in the drafts. |
| `service` | Yes | The service booked, in plain words ("boiler repair", not "SKU-4"). |
| `appointment_datetime` | Yes | Date and time of the visit. |
| `status` | Yes | attended / no-show / cancelled / booked (upcoming). |
| `booked_datetime` | No | When the booking was made. Without it, lead time and part of the risk score are skipped. |
| `fee` | No | What the visit was worth. Missing fees still count in the rate, just not in the money. |
| `reminders` | No | How many reminders were sent. Default 0. |
| `confirmed` | No | Did the customer reply to confirm (yes/no). Default no. |
| `prior_no_shows` | No | How many times this customer missed before. Default 0. |
| `first_visit` | No | First time at the business (yes/no). Default no. |

Header names are case-insensitive. Extra columns are ignored.

## Dates

Accepted formats: `2026-11-12 10:00`, `2026-11-12T10:00`, `2026-11-12`,
`12/11/2026 10:00` (day-first), `12 Nov 2026 10:00`. A row with an
unparseable appointment datetime is skipped and listed, never silently
dropped. A booked datetime after the appointment datetime is a problem
row, not a negative lead time.

## Exporting from common tools

- **Booking system (Square, Calendly, Fresha, Booksy, Acuity):** export
  completed and upcoming appointments with customer name, service, date,
  time and status. Most systems export visit history as CSV. If the
  export has no reminder or confirmation columns, leave them out; the
  audit still runs, and the risk score uses what is there.
- **Spreadsheet:** keep one sheet with the columns above. After each
  visit, set the status. After sending a reminder, raise `reminders` and
  set `confirmed` when the customer replies. The next audit then measures
  the effect instead of repeating the same advice.
- **Paper diary:** enter the last 4 weeks first. Four weeks is enough for
  the weekly trend. Older data helps the segments but is not required.

## How much data is enough

- Under 10 decided appointments, the rate is a hint, not a finding. The
  report still runs, but treat it as a first look.
- A segment needs 3 decided appointments before it is shown. Smaller
  segments are folded into the total.
- The reminder comparison needs 5 decided appointments with reminders
  and 5 without before it recommends the ladder. With less data, the
  policy falls through to the next rule.

## The monthly routine

1. Export the bookings (past 4-8 weeks plus upcoming).
2. Run the audit with `--as-of` set to today.
3. Call the HIGH-risk unconfirmed bookings first, then send the confirm
   drafts.
4. Send the same-day follow-up to every recent no-show.
5. Put repeat offenders (2 or more) on confirmation-required. At 3 or
   more, add the deposit.
6. Apply the one policy the audit recommends. Do not apply all five at
   once; you would never learn which one worked.
7. Next month, run it again with the updated CSV and read the trend.

## What not to do

- Do not count a cancellation as a no-show. A cancellation that frees
  the slot in time is not a loss.
- Do not chase a no-show with a fee threat or a blame message. The
  follow-up assumes good faith and offers a new slot.
- Do not read the recoverable figure as income. It is a scenario at 34%
  of your own lost revenue. On a small list it is a small number, and
  that is the honest reading.
- Do not use the risk score to refuse a booking. It ranks who to call
  first, nothing more.
