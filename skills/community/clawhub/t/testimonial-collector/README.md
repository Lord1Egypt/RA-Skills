# testimonial-collector

**Most happy customers never leave a review, because nobody asks.** Turn a
customer list into a weekly asking routine: who to ask now, who gets one
polite follow-up, who needs service recovery first, and who to leave alone.
One short, personal ask per customer, tracked so nobody is asked twice.

Free, local, no API key. Python standard library only, offline, your data
never leaves your machine.

## Quickstart (under 2 minutes, offline)

```bash
git clone https://github.com/3447nazmul/testimonial-collector && cd testimonial-collector
python3 scripts/testimonial_collector.py samples/clinic-customers.csv \
  --business "Bright Smile Dental" \
  --review-link "https://g.page/bright-smile/review" --as-of "2026-11-12"
python3 -m unittest tests.test_testimonial_collector
```

## Input format

`customer_id,name,service,service_date,channel,satisfaction,last_asked_at,asked_count,opted_out,review_left`

- `customer_id`, `name`, `service`, `service_date`: required.
- `channel`: email or sms (default email).
- `satisfaction`: happy / neutral / unhappy / unknown.
- `last_asked_at`, `asked_count`: how the tool knows who was already asked.
- `opted_out`, `review_left`: 1/0, true/false or yes/no.

## Options

| Flag | Meaning |
|---|---|
| `--business "Name"` | Business name, used in every draft (required) |
| `--review-link URL` | Direct review link in every ask (required) |
| `--as-of "2026-11-12"` | Snapshot date (default: today) |
| `--out plan.md` | Save the Markdown plan |
| `--tracking tracking.csv` | Save the asks and drafts to a new CSV (never the input) |
| `--json` | Machine-readable output |

## Sample output (dental clinic, 12 customers)

```
ASK NOW 4 | FOLLOW UP 1 | WAIT 2 | RECOVERY 1 | DONE 2 | TOO LATE 1 | DO NOT ASK 1
Asking 5 customers. Expected reviews: roughly 1 to 4 (survey-based estimate).
Ask first: Ayesha Rahman, scale and polish, 2 days ago, score 100.
```

See `samples/sample_output.md` for the full plan.

## The rules the plan follows

- **Prime window:** ask 2 to 7 days after service; ask until 30 days.
- **One follow-up:** 7+ days after the ask, then stop. Never more than
  two asks per customer.
- **Never after 90 days.** The memory has faded and the ask feels random.
- **Recovery first:** unhappy customers get a "let us make it right"
  message, not a review ask, and the same ask as everyone else once the
  issue is fixed.
- **No gating, ever.** Satisfaction changes when and how the ask goes out,
  never whether a customer gets asked.

## What makes this different

Testimonial tools already exist. On GitHub, `Prtyksh04/testimonials`
(5 stars) is a Next.js app for creating testimonial spaces and displaying
submissions, and `sahilkharwar/testimonial_collector` is a MERN platform
for collecting and managing testimonials. The closest skill,
`mohitagw15856/pm-claude-skills` `testimonial-request`, is a prompt-only
drafting guide: the right moment, an effortless ask, guiding questions,
written vs video, permission basics. On Agensi, the closest listings are
Case Study and Testimonial Builder ($5, turns raw wins into case study
packs after the fact), Marketplace Review Request (FREE, Amazon/Shopee/
Lazada templates only) and a testimonial capturer inside the $39 Fitness
Coach Desk persona.

None of them is a system. This skill is:

- **A weekly routine, not a template.** A customer CSV becomes tiers,
  ordered asks, drafts and a tracking file, so the next run never re-asks.
- **Compliant by design.** No gating, no incentives, no star-rating asks,
  no drafted reviews, no on-premises pressure. The compliance doc cites
  the FTC Consumer Reviews and Testimonials Rule (effective October 21,
  2024) and Google's review policy.
- **Freshness-aware.** 74% of consumers only care about reviews from the
  last 3 months, so the skill prioritises recent service and stops at 90
  days.
- **Honest about the numbers.** Expected reviews are a range (28% to 83%)
  from BrightLocal's Local Consumer Review Survey 2026, always labelled as
  a survey-based estimate, never a promise.

## The research behind the numbers

BrightLocal's Local Consumer Review Survey 2026 (1,002 US adults,
SurveyMonkey panel, published February 11, 2026): 78% of consumers were
asked to leave a review in the past 12 months, and 83% of those asked went
on to leave one. 28% say they always leave a review when asked. 74% only
care about reviews from the last 3 months. BrightLocal sells
review-management software, so this is a vendor survey and the numbers are
self-reported. See `docs/evidence.md` for every quoted number with its
source, date and caveats.

## Honest limits

- The skill picks who to ask and drafts the ask. It does not send anything.
- Satisfaction is whatever the business recorded. With no satisfaction
  data, every customer is treated as unknown, and the ask goes out the
  same way.
- The expected-reviews range is a survey-based estimate. Real
  follow-through depends on the business, the channel and the ask.
- No live CRM, email or SMS connection in v0.1.0. The user exports a CSV.
- The skill is not legal advice.

## Tests

39 tests, all green across 4 consecutive runs (~0.5s). Every expected value
is hand-computed from the sample CSVs. See `MEASUREMENTS.md`.
