---
name: testimonial-collector
description: Turn a customer list into a review-asking system — who to ask, when, what to say, and who has already been asked. One short, personal ask per customer, tracked so nobody is asked twice, with a no-gating rule that keeps every ask inside FTC and Google review policy. Deterministic stdlib CLI, offline, free, no API key.
---

# testimonial-collector

## When to use this skill

A small business has customers but few reviews, because nobody asks. Use
it to turn a customer list into a weekly asking routine: who to ask now,
who gets one polite follow-up, who needs service recovery first, and who to
leave alone.

Do not use it to buy, fake or steer reviews. The skill asks every served
customer, never gates by happiness, never offers an incentive, never asks
for a star rating, and never drafts the review itself. See
`docs/compliance.md` before the first run.

## The workflow

### 1. Get the customer CSV

Ask the user for a CSV of recent customers. The columns the tool reads:

- Required: `customer_id`, `name`, `service`, `service_date`
- Optional: `email`, `phone`, `channel` (email or sms), `satisfaction`
  (happy / neutral / unhappy / unknown), `last_asked_at`, `asked_count`,
  `opted_out`, `review_left`

`last_asked_at` and `asked_count` are how the tool knows who has already
been asked. If the business has no tracking yet, leave them blank and the
first run becomes the baseline. See `docs/ask-guide.md` for how to export
from a booking system, a spreadsheet or a CRM.

If the export is missing `customer_id`, `name`, `service` or
`service_date`, stop and say so plainly. Do not invent customers or dates.

### 2. Run the plan

```bash
python3 scripts/testimonial_collector.py customers.csv \
  --business "Bright Smile Dental" \
  --review-link "https://g.page/bright-smile/review" \
  --as-of "2026-11-12"
```

Useful flags:

- `--out plan.md` to save the plan, `--json` for machine-readable output.
- `--tracking tracking.csv` to write the asks and drafts to a new CSV.
  The input file is never overwritten.

The tool runs offline and writes nothing unless `--out` or `--tracking` is
given.

### 3. Present the plan in plain English

Read the report and tell the user, in their own language:

- How many customers to ask this week, and in what order (score order).
- How many get one follow-up, and how many are in recovery instead.
- The expected-reviews range, labelled as a survey-based estimate.
- The recovery list by name, so it cannot be quietly skipped.

### 4. Send the asks

The skill does not send anything. The user (or their email/SMS tool) sends
each draft as written. One ask per customer, in score order, over the week.
After sending, update `last_asked_at` and `asked_count` in the customer
CSV, so the next run follows up only the ones who did not reply, and never
asks anyone a third time.

### 5. Repeat weekly

Re-run with the updated CSV. The tiers move on their own: recent service
enters ASK NOW, asked customers move to FOLLOW UP after 7 days, then to
DONE. Reviews stay fresh because the asking never stops.

## Rules

- The CSV is the only evidence. Never quote a number the plan does not
  contain.
- Never gate by happiness. Satisfaction changes when and how the ask goes
  out, never whether a customer gets asked.
- Never offer an incentive, never ask for a star rating, never draft the
  review, never pressure a customer on the premises.
- The expected-reviews range (28% to 83%) comes from BrightLocal's Local
  Consumer Review Survey 2026, a self-reported vendor survey of 1,002 US
  adults. Quote it only as an estimate, never as a promise.
- The skill is not legal advice. A business with a specific legal question
  should ask a lawyer.
