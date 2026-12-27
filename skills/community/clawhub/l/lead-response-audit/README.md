# lead-response-audit

**How fast does your business actually answer new leads?** Drop in a CSV
export from any CRM, form tool or call log and get a plain-English SLA
report: median and slowest-10% first-reply time in business hours, which
leads never got answered, where the wait comes from, and what to fix first.

Free, local, no API key. Python standard library only, offline, your data
never leaves your machine.

## Quickstart (under 2 minutes, offline)

```bash
git clone https://github.com/3447nazmul/speed-to-lead-audit && cd speed-to-lead-audit
python3 scripts/lead_response_audit.py samples/clinic-leads.csv --as-of "2026-11-12 12:00"
python3 -m unittest tests.test_lead_response_audit
```

## Input format

`lead_id,source,owner,created_at,first_response_at,won,touches`

- `lead_id`, `created_at`: required.
- `first_response_at`: leave empty if nobody replied.
- `won`: 1/0, true/false or yes/no. `touches`: outbound attempts, including
  the first reply.
- Timestamps: ISO 8601 (with `T` or a space, optional `Z` or `+HH:MM`
  offset), `DD/MM/YYYY HH:MM` (day-first) or `DD Mon YYYY HH:MM`.

## Options

| Flag | Meaning |
|---|---|
| `--open 09:00 --close 17:00 --days mon-fri` | Business week (defaults) |
| `--tz +06:00` | Business timezone (default UTC) |
| `--goal 5 --sla 60` | Reply goal and hard limit, in minutes |
| `--job-value 250 --close-rate 0.25` | Adds the illustrative leak scenario |
| `--as-of "2026-11-12 12:00"` | Snapshot time (default: now) |
| `--out report.md` | Save the Markdown report |
| `--json` | Machine-readable output |

## Sample output (dental clinic, 13 leads)

```
Verdict: NEEDS WORK
Median first reply: 45 min clock, 30 min in business hours
Within 1 hour: 55% clock, 82% in business hours
Never answered: 2 of 13 (15%)
Where the wait comes from: 9 leads arrived in hours, 4 outside it.
Fixes: after-hours cover, named owners, faster in-hours handling,
follow-up sequence.
```

See `samples/sample_output.md` for the full report.

## What makes this different

The basic CSV-to-SLA report already exists. On GitHub,
`Waqas-Ai-Engineer/lead-response-sla-audit` (0 stars) does percent within
SLA, median/P90, never-answered, after-hours gaps, per-source breakdown and
an illustrative leak estimate, as a script with no SKILL.md. On Agensi there
is no SLA-audit skill; the closest listings are Voice AI Appointment
Architect ($10, a design blueprint, not an audit) and Lead Intake and
Follow-Up for Service Businesses ($24, intake drafting, not an audit).

This skill goes further, and the difference is concrete:

- **Business-hours-aware SLA.** The core split: waiting while staff were on
  (a routing problem) versus waiting because nobody was at work (a coverage
  problem). Waqas lists this as an unbuilt idea in his own README.
- **Follow-up cadence.** Leads that got one reply and then silence, and how
  many touches before giving up.
- **Owner accountability.** Per-owner median, P90 and never-answered counts,
  so one slow owner cannot hide in a team average.
- **Won rate by response-time band from your own data**, when a `won` column
  exists. Small samples are flagged, never smoothed over.
- **Messy real-world CSVs.** Multiple timestamp formats, timezone offsets,
  duplicate leads and bad rows are handled and reported, never silently
  dropped. A file mixing naive and aware timestamps is rejected with a clear
  error instead of a guess.
- **Fix pack.** Every finding maps to a specific automation fix, with an
  n8n-friendly webhook sketch. The audit ships the cure, not just the
  diagnosis.
- **Full skill format.** SKILL.md workflow, tested CLI, three sample
  datasets, docs and a plain-English report a non-technical owner can read.

## The research behind the numbers

The best public evidence is Oldroyd, McElheran and Elkington, "The Short
Life of Online Sales Leads", Harvard Business Review, March 2011: in an
audit of 2,241 US companies, 37% replied within an hour and 23% never
replied, with a 42-hour average first response. Across 1.25 million leads,
firms that tried to contact a lead within an hour were nearly 7 times more
likely to qualify it than firms that waited an hour longer, and 60 times
more likely than firms that waited 24 hours or longer.

That study is from 2011 and describes other companies. It is context, not
your forecast, and this tool never uses it in its own math. See
`docs/evidence.md` for every quoted number with its source, date and caveats.

## Honest limits

- The audit measures reply speed, not reply quality. A fast useless reply
  scores well here.
- "First response" is whatever timestamp the export records: a sent reply, a
  logged call or an auto-reply. The CSV cannot tell them apart.
- Win-by-band needs a `won` column and enough leads per band.
- Business-hours math assumes one fixed weekly schedule. Public holidays
  are not modelled in v0.1.0.
- No live CRM connection in v0.1.0. You export a CSV; a webhook or n8n
  alert on SLA breach is a documented follow-up, not a shipped feature.

## Tests

45 tests, all green across 4 consecutive runs (~0.4s). Every expected value
is hand-computed from the sample CSVs. See `MEASUREMENTS.md`.
