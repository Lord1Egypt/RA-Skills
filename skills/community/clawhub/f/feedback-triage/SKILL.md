---
name: feedback-triage
description: Turn a CSV of customer feedback into a ranked theme report - classify every row, group feature requests into themes, and rank each theme by distinct customers so one loud customer cannot fake demand. Deterministic stdlib CLI, offline, free, no API key.
---

# feedback-triage

## When to use this skill

A small business collects customer feedback in a spreadsheet or an
export: app reviews, support emails, survey answers, a feedback form.
Use it to find out what customers are actually asking for, in what
order, before the next thing gets built.

Do not use it to reply to complaints. Do not use it to fix bugs. Do
not use it on a folder of documents, a ticket queue, or a chat log.
The input is one CSV file of feedback rows.

## The workflow

### 1. Point it at the CSV

```bash
python3 scripts/feedback_triage.py feedback.csv
```

The CSV needs a `text` column (also accepts `message` or `feedback`).
Optional columns: `customer_id` (also `customer` or `email`), `date`
(also `created_at`, YYYY-MM-DD), `source` (also `channel`), `product`.
Extra columns are ignored. Rows with empty text are skipped and
counted.

Useful flags:

- `--themes-file config/themes.json` to use your own theme list.
- `--out report.md` to save the report, `--themes themes.csv` for the
  theme table, `--rows rows.csv` for the classified rows, `--json` for
  machine-readable output.

The default run changes nothing on disk.

### 2. Read the report

The report has five sections: what to build next (ranked feature
themes), what is breaking (ranked bug themes), what customers love,
questions to answer, and complaints. It also lists the feature
requests that matched no theme, so the owner can see what the config
missed.

### 3. Act on it, or teach it

- A theme with 5 or more distinct customers is HIGH DEMAND. A theme
  with 1 is a SINGLE VOICE. The rank is distinct customers, not
  mentions, so one customer writing ten times counts once.
- If the "uncategorized" list is long, add the missing words to
  `config/themes.json` and re-run. The same CSV always gives the same
  report.

## Rules

- The CSV is the only evidence. Never quote a count the report does
  not contain.
- Never invent a theme. Themes come from the config file only.
- Never write a reply to a customer. This skill reports; it does not
  answer.
- Never quote a customer's email or name in the report. The report
  quotes feedback text only.
- Classification is keyword rules, not understanding. A row worded
  outside the keyword lists lands in "other". Say so when it happens.
- A high score is demand, not a decision. A theme with few customers
  may still be the wrong thing to build.
