# feedback-triage

**One loud customer, ten emails, one feature request.** Turn a CSV of
customer feedback into a ranked theme report: classify every row, group
feature requests into themes, and rank each theme by DISTINCT customers
so one loud customer cannot fake demand. No complaint replies, just the
report: what to build next, what is breaking, and what customers love.

Free, local, no API key. Python standard library only, offline, your
files never leave your machine.

## Quickstart (under 2 minutes, offline)

```bash
git clone https://github.com/3447nazmul/feedback-triage && cd feedback-triage
python3 scripts/feedback_triage.py samples/feedback.csv
python3 -m unittest tests.test_feedback_triage
```

## Input format

A CSV export of customer feedback. Required column: `text` (also
accepts `message` or `feedback`). Optional: `customer_id` (also
`customer` or `email`), `date` (also `created_at`, YYYY-MM-DD),
`source` (also `channel`), `product`. Extra columns are ignored.

## Options

| Flag | Meaning |
|---|---|
| `--themes-file config/themes.json` | Your own theme list (default: the bundled one) |
| `--out report.md` | Save the Markdown report |
| `--themes themes.csv` | Save the theme table |
| `--rows rows.csv` | Save the classified rows |
| `--json` | Machine-readable output |

## Sample output (27 rows in `samples/feedback.csv`)

```
27 rows read, 26 classified, 1 duplicate removed.
Categories: feature 19, bug 3, praise 1, question 2, complaint 1.
What to build next:
  dark mode (HIGH DEMAND): 5 distinct customers, 5 mentions, 5 recent.
  export (EMERGING): 3 distinct customers, 3 mentions, 3 recent.
  calendar sync, notifications, offline mode, pricing, sms reminders:
  2 distinct customers each.
  mobile app, reports, search: 1 distinct customer each.
What is breaking: calendar sync, 2 distinct customers.
Uncategorized feature requests: 1 ("print appointment slips").
```

See `samples/sample_output.md` for the full report, and
`samples/sample_output_trades.md` for a second sample with flexible
headers.

## How it works

- **Classification.** Ordered keyword rules, first match wins: bug,
  complaint, feature, praise, question, other. The matched keyword is
  recorded on the row, so every classification can be checked.
- **Themes.** Keyword lists from `config/themes.json`. A row matches a
  theme when a keyword appears as a case-insensitive substring. A row
  can match several themes. Unmatched feature requests are listed, so
  the owner can see what the config missed.
- **Ranking.** Distinct customers first, mentions second, name third.
  Rows with no customer id count as a single "unknown" customer per
  theme. Recent means the last 30 days from the newest date in the
  file.
- **Dedup.** Same customer plus same normalized text is counted once.
  Rows with no customer id are never deduped against each other.
- **Bands.** HIGH DEMAND (5 or more distinct customers), EMERGING
  (2-4), SINGLE VOICE (1).

## What makes this different

Feedback tools are everywhere, and almost all of them need a model, a
subscription, or both. On PyPI, ProduckAI clusters with an LLM
(about $0.20 per 100 items), getsift needs an OpenAI-compatible LLM
endpoint, obsei is a self-hosted platform that needs a model, and the
feedback-synthesis MCP is a paid 3-stage LLM pipeline. On GitHub, the
closest skills are prompt-only workflows with no code and no tests:
civitai's feedback-triage (Discord threads and DMs into private and
public files) and oh-my-hermes omh-feedback-triage (cluster signals,
rank by distinct customers, recommend the next workflow). On Agensi,
the Design Feedback Triage skill turns design-client comments into a
revision queue, and the OSS Maintainer persona triages GitHub issues.

This skill is the one for a plain CSV on a local machine:

- **Deterministic, no model.** Keyword rules and keyword themes, all
  visible in the config. The same CSV always gives the same report.
  No API key, no cost, no network.
- **Distinct customers, not mentions.** The oh-my-hermes skill states
  this rule; this skill computes it from the data.
- **A plain CSV in, a plain report out.** The input is the export the
  owner already has. The output is a Markdown report plus two CSVs
  the owner can open in a spreadsheet.
- **Feature requests first.** The headline is "what to build next",
  with evidence quotes. Bugs, praise, questions and complaints are
  reported separately, never answered.
- **Tested, stdlib only.** 32 tests with hand-computed counts.

## Honest limits

- Keyword rules are not understanding. A row worded outside the
  keyword lists lands in "other". The owner edits the config to teach
  it their customers' words.
- Themes come from the config file, not from the data. The skill cannot
  discover a theme nobody defined; unmatched feature requests are
  listed so the owner can see what the config missed.
- English keywords only in v0.1.0.
- The score is a count, not a business judgement. A theme with 5
  customers may still be the wrong thing to build; the report says so.
- The report quotes the owner's own feedback text. It is an internal
  report, not a public page.

## Tests

32 tests, all green across 4 consecutive runs (~1.3s). Every expected
value is hand-computed. See `MEASUREMENTS.md`.
