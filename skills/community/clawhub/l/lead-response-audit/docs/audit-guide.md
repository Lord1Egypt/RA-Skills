# Audit guide: getting a CSV worth auditing

The audit is only as good as the export. This guide covers the common
sources, the columns the tool reads, and the traps in real exports.

## Columns

| Column | Required | Meaning |
|---|---|---|
| `lead_id` | Yes | One stable id per lead. Duplicates are counted once and flagged. |
| `created_at` | Yes | When the lead arrived (form submitted, call logged, email received). |
| `first_response_at` | No | When the first reply went out. Empty means nobody replied yet. |
| `source` | No | Where the lead came from: website, Google, Facebook, portal. |
| `owner` | No | Who owned the lead. Empty groups under "unassigned". |
| `won` | No | 1/0, true/false or yes/no. Enables the won-by-band table. |
| `touches` | No | Outbound attempts, including the first reply. 0 means no attempt. |

Header names are case-insensitive. Extra columns are ignored. Order does not
matter.

## Timestamps

Accepted formats:

- ISO 8601: `2026-11-09 09:05`, `2026-11-09T09:05:00`,
  `2026-11-09T09:05:00Z`, `2026-11-09 09:05:00+06:00`
- Day-first: `09/11/2026 09:05`
- `2026/11/09 09:05`, `09 Nov 2026 09:05`

Rules that protect you:

- Naive timestamps (no timezone) are treated as already in business local
  time. Aware timestamps are converted to the business timezone (`--tz`).
- One file must not mix naive and aware timestamps. The tool rejects it with
  a clear error instead of guessing, because a mixed file would silently
  shift half the leads by hours.
- A reply dated before its lead is skipped and listed, never counted.
- A row with an unparseable timestamp is skipped and listed, never silently
  dropped. If every row fails, the tool stops with an error.

## Exporting from common tools

- **HubSpot:** Contacts, filter by create date, export with "Create date",
  "First reply date" (or "Last contacted"), "Lead source", "Contact owner",
  "Deal stage". Rename the headers to match the table above.
- **Google Sheets / Forms:** add a column for the reply time. Forms record
  the submission time automatically; the reply time must come from the inbox
  or CRM. Paste both into one sheet and export as CSV.
- **Call log:** export calls with the caller id as `lead_id`, the call time
  as `created_at`, and the first outbound call-back as `first_response_at`.
- **Inbox:** if replies live only in email, export the inbox list with
  received time and first sent reply time. A lead with no sent reply is a
  never-answered lead, so include it with an empty `first_response_at`.

## Choosing the snapshot time

`--as-of` is the moment the audit pretends is "now". Never-answered ages are
measured from it. If you run the audit on Monday about last week's leads, set
`--as-of` to the end of last week, or yesterday's leads will look
never-answered when they simply have not been answered yet.

## Choosing business hours

Defaults are 09:00-17:00, Monday to Friday. Change them to match the
business: `--open 08:00 --close 17:00 --days mon-sat` for a six-day trade
business, for example. The business-hours numbers are the ones that decide
the verdict, because clock time punishes a business for leads that arrived
at midnight.

## Reading the report

- **Median, not average.** A few very slow leads drag the average up and hide
  the typical experience. The median is the typical lead. The P90 shows the
  slowest 10%.
- **Clock vs business.** Clock time is what the lead experienced. Business
  time is what the team could have controlled. When clock is bad and business
  is good, the problem is coverage. When both are bad, the problem is routing.
- **Never answered.** The list is the action list. Sort by age, oldest
  first, and work it today or mark it lost honestly.
