# Themes guide: how the ranking works

## The method in one paragraph

Every row is classified by ordered keyword rules (bug, complaint,
feature, praise, question, other). Feature and bug rows are grouped
into themes by keyword lists from the config file. A theme's rank is
the number of DISTINCT customers who mentioned it, then mentions, then
name. Recent means the last 30 days from the newest date in the file.

## Why distinct customers, not mentions

One customer writing ten times is one person's need. Ten customers
writing once is a market. Counting mentions rewards the loudest voice;
counting customers rewards the widest need. The oh-my-hermes
feedback-triage skill states the same rule: a cluster is ranked by
distinct customers reporting it, one customer counted once. This skill
computes that rule from the data instead of asking a person to count.

## The bands

| Band | Distinct customers | What it usually means |
|---|---|---|
| HIGH DEMAND | 5 or more | Several different customers asked for it. |
| EMERGING | 2-4 | A few customers asked for it. |
| SINGLE VOICE | 1 | One customer asked for it. |

The bands are counts, not verdicts. A SINGLE VOICE theme can be the
most important row in the file (a paying customer asking for the one
feature that keeps them). A HIGH DEMAND theme can be the wrong thing
to build (a feature that sounds good and costs a month).

## Why 30 days for "recent"

The newest date in the file is the reference, not today: the export
may be a month old. Thirty days is long enough to catch a trend and
short enough to mean "still happening". A theme with 5 distinct
customers and 0 recent is old demand; a theme with 2 distinct and 2
recent is growing demand.

## What the numbers cannot tell you

- **Whether the request is good.** The report counts asks; it does not
  judge them.
- **Whether the customer will pay.** A free user asking for a feature
  and a paying customer asking for one count the same. If the export
  has a plan column, filter the CSV first and run the tool on the
  paying customers alone.
- **Whether the bug is serious.** A crash and a typo count the same.
  Read the quotes in the bug section; the words tell you the severity.
- **Whether the theme is one thing.** Two different asks can share a
  keyword ("sync" matches calendar sync and file sync). If a theme's
  quotes look like two different asks, split it into two themes in
  the config.
