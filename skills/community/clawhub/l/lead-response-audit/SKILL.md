---
name: lead-response-audit
description: Audit speed-to-lead from a CRM, form or call-log CSV and get a plain-English SLA report: median and p90 first-reply time in business hours, never-answered leads, after-hours gaps, per-owner accountability, and the fixes that close each gap. Deterministic stdlib CLI, offline, free, no API key.
---

# lead-response-audit

## When to use this skill

A small business owner (or their freelancer) has a CSV of leads and wants to
know one thing: how fast do new enquiries actually get a first reply, and
where do leads go quiet. Use it for a one-off audit, a weekly check, or as
the evidence in a pitch for lead-response automation.

Do not use it to promise revenue. The audit measures reply speed from the
user's own timestamps. It never turns published research into a forecast for
this business.

## The workflow

### 1. Get the CSV

Ask the user for a CSV export of recent leads. The columns the tool reads:

- Required: `lead_id`, `created_at`
- Optional: `source`, `owner`, `first_response_at`, `won`, `touches`

`first_response_at` empty means nobody replied yet. `won` is 1/0, true/false
or yes/no. `touches` is the number of outbound attempts, including the first
reply. See `docs/audit-guide.md` for how to export from HubSpot, Google
Sheets, a form tool or a call log, and for the timestamp formats the tool
accepts.

If the export is missing `created_at` or `first_response_at`, stop and say so
plainly. Do not reconstruct reply times from memory or guess them.

### 2. Run the audit

```bash
python3 scripts/lead_response_audit.py leads.csv --as-of "2026-11-12 12:00"
```

Useful flags:

- `--open 09:00 --close 17:00 --days mon-fri` for the business week
  (defaults: 09:00-17:00, Mon-Fri).
- `--tz +06:00` when the business works in a fixed timezone.
- `--goal 5 --sla 60` to change the reply goal and hard limit.
- `--job-value 250 --close-rate 0.25` to add the illustrative leak scenario.
  Both flags are needed together. The scenario is labelled as a scenario.
- `--out report.md` to save the report, `--json` for machine-readable output.

The tool runs offline and writes nothing unless `--out` is given.

### 3. Present the findings in plain English

Read the report and tell the user, in their own language:

- The verdict (HEALTHY, NEEDS WORK, LEAKING) and the one number behind it.
- The median and slowest-10% reply time, in business hours, not clock time.
- How many leads never got a reply, and which ones (lead id, source, age).
- Where the wait comes from: in-hours routing or after-hours coverage.
- What to fix first, using `docs/fix-pack.md`. Name the specific fix for the
  specific finding. Never invent a price, a timeline or a result.

### 4. Turn findings into fixes

When the user wants the fix, not just the diagnosis, use the fix pack:

- After-hours arrivals dominate: after-hours acknowledgement plus AI
  reception, so evening and weekend leads get a reply the same day.
- Never-answered share is high: instant acknowledgement on every channel,
  one named owner per lead, automatic reassignment on timeout.
- In-hours median is slow: a live queue, oldest first, with a 15-minute
  nudge for unclaimed leads.
- One-and-done follow-up: a 3-touch sequence (day 1, day 3, day 7) that
  stops the moment a lead replies.

## Rules

- The CSV is the only evidence. Never quote a number the report does not
  contain.
- The HBR 2011 figures (7x within an hour, 23% never replied, 42-hour
  average) are context from a 2011 study of other companies. Quote them only
  with the date and the caveats in `docs/evidence.md`. Never present them as
  what this business will gain.
- The leak scenario is a scenario. Say "at stake if those leads behaved like
  your average lead", never "you are losing $X".
- Small samples are flagged in the report. Read them with care and say so.
- Speed is not quality. A fast useless reply scores well here. Say that when
  the user asks what the audit proves.
