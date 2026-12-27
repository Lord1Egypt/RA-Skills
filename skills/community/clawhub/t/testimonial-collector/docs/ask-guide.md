# Ask guide: getting a customer list worth asking

The plan is only as good as the customer list. This guide covers the
columns, the sources, and the habits that keep the asking routine honest.

## Columns

| Column | Required | Meaning |
|---|---|---|
| `customer_id` | Yes | One stable id per customer. Duplicates are counted once and flagged. |
| `name` | Yes | Full name. The tool uses the first name in the draft. |
| `service` | Yes | What they had done, in plain words ("scale and polish", not "SKU-4"). |
| `service_date` | Yes | The date of the service. |
| `channel` | No | email or sms. SMS drafts are shorter. Default email. |
| `satisfaction` | No | happy / neutral / unhappy / unknown. Default unknown. |
| `last_asked_at` | No | Date of the last ask. Blank means never asked. |
| `asked_count` | No | How many times asked so far. Default 0. |
| `opted_out` | No | 1/0, true/false or yes/no. Opted-out customers are never asked. |
| `review_left` | No | 1/0, true/false or yes/no. Already reviewed means done. |

Header names are case-insensitive. Extra columns are ignored.

## Dates

Accepted formats: `2026-11-09`, `2026/11/09`, `09/11/2026` (day-first),
`09 Nov 2026`. A row with an unparseable service date is skipped and
listed, never silently dropped. A service date in the future lands in
WAIT, so a typo does not turn into an ask.

## Exporting from common tools

- **Booking system:** export completed appointments with customer name,
  service and date. Most systems export visit history as CSV.
- **Spreadsheet:** keep one sheet per week or month with the columns above.
  After sending each ask, fill in `last_asked_at` and `asked_count` on the
  same row, so the next run follows up only the ones who did not reply.
- **CRM:** export contacts with a last-service date and a satisfaction
  field if you have one. If you have no satisfaction data, leave the column
  out. Every customer is then treated as unknown, and the ask goes out the
  same way.
- **Google review link:** in Google Business Profile, go to "Ask for
  reviews" and copy the short link. That is the `--review-link` value.

## The weekly routine

1. Export the recent customers (last 30 days is enough for the ask window).
2. Run the plan with `--as-of` set to today.
3. Send the ASK NOW drafts in score order, then the FOLLOW UP drafts.
4. Read the RECOVERY list out loud. Call or message those customers and
   fix the problem. Do not skip them.
5. Update `last_asked_at` and `asked_count` for everyone you asked.
6. Next week, run it again with the updated CSV.

## What not to do

- Do not ask only the customers you think are happy. That is review
  gating, and Google prohibits it. The tool asks everyone; the recovery
  track exists so unhappy customers are helped, not hidden.
- Do not ask the same customer a third time. Two asks is the limit, and
  the tool enforces it.
- Do not ask for service older than 90 days. The memory has faded and the
  ask feels random.
- Do not offer anything for a review. No discount, no voucher, no entry
  into a draw. An incentive conditioned on a review is prohibited by the
  FTC rule and by Google's policy.
- Do not ask a customer to write specific words or mention a star rating.
  Ask for an honest review and nothing else.
