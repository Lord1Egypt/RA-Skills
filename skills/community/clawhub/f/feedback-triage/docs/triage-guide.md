# Triage guide: running feedback-triage on a real export

## Before the first run

1. **Export the feedback.** From the app store, the support inbox, the
   survey tool, or the feedback form. One row per message, with a text
   column. If the export has no customer column, add one (even a
   first name or an email) - without it, every row counts as the same
   "unknown" customer and the ranking loses its meaning.
2. **Check the columns.** The tool accepts `text`, `message` or
   `feedback` for the text, `customer_id`, `customer` or `email` for
   the customer, `date` or `created_at` for the date, `source` or
   `channel` for the source. Rename a header if yours is different.
3. **Run the dry run first.** No flags. Read the whole report before
   trusting it.

## Reading the report

- **What to build next** is the headline. A theme's rank is distinct
  customers, not mentions. HIGH DEMAND means 5 or more different
  customers asked for it. SINGLE VOICE means exactly one did.
- **What is breaking** is the same ranking for bug reports. A bug
  theme with 2 customers beats a feature theme with 1.
- **What customers love** is evidence for the landing page and the
  sales call, not a to-do list.
- **Questions to answer** is a support queue, not a product decision.
  Answer them in the support inbox, not in the report.
- **Complaints** is a count plus quotes. It is not a reply queue; the
  tool never writes replies.
- **Uncategorized feature requests** is the most useful section after
  the ranking. Every row there is a theme the config does not know.
  Add the missing keywords and re-run.

## Teaching the config

The config is `config/themes.json`: a list of themes, each with a name
and keywords. A row matches a theme when a keyword appears anywhere in
the text (case-insensitive substring).

- Add a theme when several uncategorized rows ask for the same thing.
- Add a keyword when a row clearly belongs to a theme but the words
  differ ("night mode" for dark mode, "spreadsheet" for export).
- Be careful with short keywords: "pay" matches "payment" but also
  "paying" and "payroll". A keyword that is too short groups unrelated
  rows. Prefer two-word phrases for theme keywords.
- Re-run after every change. The same CSV always gives the same
  report, so a change in the output is a change in the config.

## What not to do

- Do not treat the ranking as a decision. A theme with 5 customers may
  still be the wrong thing to build; a theme with 1 customer may be
  the one that saves the business.
- Do not paste the report anywhere public. It quotes the owner's own
  feedback text, and the quotes may name people or their problems.
- Do not feed it a file with only one customer's feedback and expect a
  ranking. With one customer, every theme is SINGLE VOICE.
- Do not use it on a chat log or a ticket queue. The rows need to be
  feedback about the product, one message per row.
