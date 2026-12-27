# Win-back guide: getting a customer list worth chasing

The plan is only as good as the customer list. This guide covers the
columns, the sources, and the habits that keep the win-back routine honest.

## Columns

| Column | Required | Meaning |
|---|---|---|
| `customer_id` | Yes | One stable id per customer. Duplicates are counted once and flagged. |
| `name` | Yes | Full name. The tool uses the first name in the draft. |
| `service` | Yes | The last service they had, in plain words ("boiler repair", not "SKU-4"). |
| `last_purchase_date` | Yes | The date of their last purchase or visit. |
| `total_spent` | No | Lifetime spend, in the business's own currency. |
| `total_orders` | No | How many times the customer bought. |
| `channel` | No | email or sms. SMS drafts are shorter. Default email. |
| `left_reason` | No | bad_experience / moved / price / drifted / unknown. Default unknown. |
| `last_contact_at` | No | Date of the last win-back message. Blank means never contacted. |
| `contacts` | No | How many win-back messages so far. Default 0. |
| `opted_out` | No | 1/0, true/false or yes/no. Opted-out customers are never contacted. |

Header names are case-insensitive. Extra columns are ignored.

## Dates

Accepted formats: `2026-08-10`, `2026/08/10`, `10/08/2026` (day-first),
`10 Aug 2026`. A row with an unparseable last purchase date is skipped and
listed, never silently dropped. A last purchase date in the future lands in
ACTIVE, so a typo does not turn into a win-back message.

## Exporting from common tools

- **Booking system:** export completed appointments with customer name,
  service and date. Most systems export visit history as CSV.
- **Spreadsheet:** keep one sheet with the columns above. After sending
  each message, fill in `last_contact_at` and `contacts` on the same row,
  so the next run follows up only the ones who did not reply.
- **CRM:** export customers with a last-purchase date, lifetime spend and
  order count. If you have no `left_reason` data, leave the column out.
  Every customer is then treated as "drifted", and the draft never guesses
  a reason.

## The weekly routine

1. Export the customers (the last 12 months is enough; older ones are let
   go anyway).
2. Run the plan with `--as-of` set to today.
3. Send the WIN BACK NOW messages in score order, then the FOLLOW UP ones.
4. Read the RECOVERY list out loud. Call or message those customers and
   fix the problem. Do not send them a win-back offer.
5. Update `last_contact_at` and `contacts` for everyone you contacted.
6. Next week, run it again with the updated CSV.

## What not to do

- Do not contact anyone who opted out or moved away. The tool never does;
  do not work around it by editing the CSV.
- Do not contact the same customer a third time. Two touches is the limit,
  and the tool enforces it.
- Do not put an offer in the first message. A discount offered to someone
  who left over a bad experience or a price problem does not bring them
  back; it trains everyone to wait for discounts.
- Do not fake urgency. No "last chance", no "expires tonight", no
  countdown that is not real.
- Do not chase a customer lapsed more than a year with the same message.
  They are let go for a reason: the memory has faded, and the message
  feels random.
- Do not read the expected-return table as income. It is a calculator for
  a bigger list. On a small list, most likely none or one person comes
  back from one round.
