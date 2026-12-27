# win-back-reactivator

**Your best new customers are the ones you already had.** Turn a customer
list into a weekly win-back routine: which lapsed customers are worth
chasing, in what order, what to say to each of them, and when to stop.
One short, personal message per customer, tracked so nobody is chased
forever.

Free, local, no API key. Python standard library only, offline, your data
never leaves your machine.

## Quickstart (under 2 minutes, offline)

```bash
git clone https://github.com/3447nazmul/win-back-reactivator && cd win-back-reactivator
python3 scripts/win_back_reactivator.py samples/clinic-customers.csv \
  --business "Bright Smile Dental" --as-of "2026-11-12"
python3 -m unittest tests.test_win_back_reactivator
```

## Input format

`customer_id,name,service,last_purchase_date,total_spent,total_orders,channel,left_reason,last_contact_at,contacts,opted_out`

- `customer_id`, `name`, `service`, `last_purchase_date`: required.
- `total_spent` (lifetime spend) and `total_orders` (bought how many
  times): for the score and the expected-return table.
- `channel`: email or sms (default email).
- `left_reason`: bad_experience / moved / price / drifted / unknown.
- `last_contact_at`, `contacts`: how the tool knows who was already
  contacted.
- `opted_out`: 1/0, true/false or yes/no.

## Options

| Flag | Meaning |
|---|---|
| `--business "Name"` | Business name, used in every draft (required) |
| `--offer "text"` | Small offer, used ONLY on the follow-up touch (optional) |
| `--as-of "2026-11-12"` | Snapshot date (default: today) |
| `--cap 50` | At most this many win-back customers per run (default 50) |
| `--out plan.md` | Save the Markdown plan |
| `--tracking tracking.csv` | Save the contacts and drafts to a new CSV (never the input) |
| `--json` | Machine-readable output |

## Sample output (dental clinic, 16 customers)

```
WIN BACK NOW 6 | FOLLOW UP 2 | WAIT 1 | RECOVERY 1 | ACTIVE 3 | LET GO 2 | DO NOT CONTACT 1
Contacting 8 customers. Average order value 323, so if every one came back once: 2584.
Expected return: 3% -> 0 people, 5% -> 0 people, 10% -> 1 person, 323.
Chase first: Noah Kim, check-up, 134 days ago, score 84.
```

See `samples/sample_output.md` for the full plan.

## The rules the plan follows

- **Lapsed means 90 days with no purchase.** Less than that, the customer
  is active.
- **Two touches, then stop.** Touch 1 names the last service and date.
  Touch 2 comes 10+ days later, and only then may it carry a small offer.
- **Let go after a year.** Lapsed more than 365 days scores zero, however
  much the customer once spent.
- **Recovery first.** A customer who left over a bad experience gets a
  fix-it message, not a win-back offer.
- **Never contacted:** anyone who opted out or moved away.
- **One run, 50 customers at most.** The rest wait for next week, lowest
  score first.

## What makes this different

Win-back advice already exists. On GitHub, the closest skill is
`LeadMagic/gtm-skills` `lifecycle/re-engagement` (78 stars) — a prompt-only
SaaS/GTM skill: dormant leads and inactive customers, 3-touch sequences,
win-back offers, sunset policy, deliverability. It has references,
templates and a validator, but no customer CSV, no scoring, no value
ranking, no drafts from data, and no tracking. `komunite/kalfa` has two
email-sequence drafting skills (`sales/re-engagement-email`,
`email/re-engagement-sequence`). On Agensi, the closest listings are
Customer Retention (a free retention playbook that includes win-back
campaigns), nex retainer churn saver ($19, a 3-step sequence for retainer
clients) and a renewal nudger inside the Membership Manager Retention
persona.

None of them is a tool that works from the business's own customer data.
This skill is:

- **Built for local service businesses** (clinic, cleaning, trades), not
  SaaS. Lapsed means "has not booked in 90 days", not "cancelled a
  subscription". The drafts name the actual last service and date, and
  the reason to return is a due service, not a feature.
- **Scored with the business's own numbers.** Recency, frequency and
  value (RFM-lite) rank who is worth chasing. A customer who spent 3,000
  and visited 6 times is chased first; a one-time 200 customer from 18
  months ago is let go.
- **Drafted from data, not templates.** One message per customer with
  their name, last service, last date and the specific next step.
- **Honest about the numbers.** Expected return is a scenario table at
  3%, 5% and 10% (Klaviyo range), computed from the lapsed segment's own
  average order value, labelled as scenarios, never a promise. On a small
  list the report says plainly that most likely none or one person comes
  back.

## The research behind the numbers

Klaviyo ecommerce benchmarks, as reported by conversion.studio: win-back
flows recover 3-12% of lapsed customers, depending on offer and timing.
Eightx + Klaviyo benchmarks (compiled by farabiulder, July 2026): a healthy
program reactivates 12-20%, top quartile 20-35%. Experian research: 45% of
win-back recipients go on to read subsequent messages. These are secondary
reports, not primary reads, and the skill quotes the Klaviyo range only as
scenarios. The old Bain figures and the "5-7x cheaper to retain" line are
deliberately NOT used. See `docs/evidence.md` for every quoted number with
its source, date and caveats.

## Honest limits

- The skill picks who to chase and drafts the message. It does not send
  anything.
- `left_reason` is whatever the business recorded. With no reason data,
  every customer is treated as "drifted", and the draft never guesses a
  reason.
- The expected-return table is a scenario calculation from the business's
  own lapsed value. It is not a forecast of what this campaign will earn.
- No live CRM, email or SMS connection in v0.1.0. The user exports a CSV.
- The skill is not legal advice.

## Tests

46 tests, all green across 4 consecutive runs (~0.56s). Every expected value
is hand-computed from the sample CSVs. See `MEASUREMENTS.md`.
