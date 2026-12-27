---
name: win-back-reactivator
description: Turn a customer list into a win-back routine for a local service business — which lapsed customers are worth chasing, in what order, what to say to each of them, and when to stop. RFM-lite scoring from the business's own numbers, one personal message per customer, two touches then sunset. Deterministic stdlib CLI, offline, free, no API key.
---

# win-back-reactivator

## When to use this skill

A small service business has customers who used to buy and stopped. Use
it to turn the customer list into a weekly win-back routine: which lapsed
customers are worth chasing, in what order, what to say to each of them,
and when to stop.

Do not use it to chase people who opted out, moved away, or left over a
bad experience that was never fixed. Those customers are never contacted,
or go to recovery first. See `docs/compliance.md`.

## The workflow

### 1. Get the customer CSV

Ask the user for a CSV of customers. The columns the tool reads:

- Required: `customer_id`, `name`, `service`, `last_purchase_date`
- Optional: `total_spent`, `total_orders`, `channel` (email or sms),
  `left_reason` (bad_experience / moved / price / drifted / unknown),
  `last_contact_at`, `contacts`, `opted_out`

`last_contact_at` and `contacts` are how the tool knows who has already
been contacted. If the business has no tracking yet, leave them blank and
the first run becomes the baseline. See `docs/winback-guide.md` for how to
export from a booking system, a spreadsheet or a CRM.

If the export is missing `customer_id`, `name`, `service` or
`last_purchase_date`, stop and say so plainly. Do not invent customers or
dates.

### 2. Run the plan

```bash
python3 scripts/win_back_reactivator.py customers.csv \
  --business "Bright Smile Dental" --as-of "2026-11-12"
```

Useful flags:

- `--offer "10% off your next visit this month"` — used ONLY on the
  follow-up touch, never on the first one. Leave it out to send no offer
  at all.
- `--cap 50` — at most this many win-back customers per run. The rest wait
  for next week, lowest score first.
- `--out plan.md` to save the plan, `--json` for machine-readable output.
- `--tracking tracking.csv` to write the contacts and drafts to a new CSV.
  The input file is never overwritten.

The tool runs offline and writes nothing unless `--out` or `--tracking` is
given.

### 3. Present the plan in plain English

Read the report and tell the user, in their own language:

- How many customers to contact this week, and in what order (score order).
- How many are in recovery, and why they get no win-back message.
- The expected-return table, labelled as scenarios, with the plain reading:
  on a list this size, most likely none or one person comes back.
- How many were let go, and why, so the dead list is never hidden.

### 4. Send the messages

The skill does not send anything. The user (or their email/SMS tool) sends
each draft as written. One message per customer, in score order, over the
week. After sending, update `last_contact_at` and `contacts` in the
customer CSV, so the next run follows up only the ones who did not reply,
and never contacts anyone a third time.

### 5. Repeat weekly

Re-run with the updated CSV. The tiers move on their own: recently lapsed
customers enter WIN BACK NOW, contacted ones move to FOLLOW UP after 10
days, then to LET GO. Newly lapsed customers keep entering at the top.

## Rules

- The CSV is the only evidence. Never quote a number the plan does not
  contain.
- Never contact anyone who opted out or moved away. Never offer an
  incentive on the first touch.
- Never promise a return rate. The expected-return table shows scenarios
  at 3%, 5% and 10% (Klaviyo benchmarks, as reported by conversion.studio),
  computed from the lapsed segment's own average order value.
- A customer lapsed more than 365 days is let go, however much they once
  spent.
- The skill is not legal advice. Email and SMS rules differ by country;
  the compliance doc lists the checks, not the law.
