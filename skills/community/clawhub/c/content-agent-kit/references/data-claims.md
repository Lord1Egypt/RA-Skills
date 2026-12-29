# Data and claims

When content contains numbers, tables, charts, or research, the data must match the sentence. Readers and critics check headlines first.

## Data intake

- Prefer the original source: statistical agency, official report, API, dataset, or the author's own measurement. A news article that cites a report is a signpost, not the source.
- Save raw data or the exact table excerpt with retrieval date and URL in the workspace when possible. Do not copy numbers from a search snippet.
- Record unit, period, geography, segment, denominator, and definition. "Number of hospitals" can mean registered, operating, or reporting.
- Before calculating, check row count, missing dates, empty values, outliers, mixed units, and incomplete recent periods. Reproduce one known number from another source before trusting the dataset.
- Keep personal data out of public workspaces. Aggregate or redact before saving.

## Calculations

- Compute with a script or show the formula. Do not calculate in your head.
- Distinguish percent change from percentage points. "Rose 8.4 times" is not "became 8.4 times".
- Always give the base for a percentage when a reader might ask "of what?". "18 of 240 users (7.5%)" is stronger than "7.5%".
- Give absolute values for relative changes. "Doubled" can mean 2 to 4 or 20,000 to 40,000.
- Pair averages with sample size. Use a median when the distribution is skewed.
- Aggregate ratios are computed from total divided by total, not the average of individual ratios.
- Round at the end, to the precision the data supports. Do not turn an estimate into a precise fact.
- Estimates are ranges with assumptions. Change the most influential assumption and see whether the conclusion changes.

## Claims and causality

| The data shows | You may write | Do not write |
|---|---|---|
| Before and after, no control | "Retention rose after onboarding changed; a campaign also ran that month." | "Onboarding raised retention." |
| Correlation | "Higher X is associated with lower Y." | "X lowers Y." |
| Non-significant result | "The difference was not statistically significant." | "There was no effect." |
| Small sample | "In this sample of 42 ..." | "People generally ..." |
| Projection | "Under these assumptions, about ..." | "Will reach ..." |
| Single case | "One clinic reported ..." | "Clinics are ..." |
| Plan | "The team plans to ..." | "The team will ..." unless the commitment is documented |

State the strongest alternative explanation when one exists. Name what would change your mind. Keep limitations with the claim they qualify, not only in a final paragraph.

## Matching titles, tables, and charts

For every title, heading, slide heading, and chart title:

1. Point to the cell, row, or chart mark that supports it. If none exists, rewrite or delete the title.
2. Look for a row that contradicts it, especially for "most", "largest", "all", "always", "first", and "fastest".
3. Ask whether another conclusion fits the same data. If yes, name it or qualify the claim.
4. Keep the period and comparison inside the claim. "Sales rose 25% in March from February" is checkable; "sales are surging" is not.
5. Keep fact, calculation, assumption, and opinion visibly separate.

## Chart and dashboard text

- A chart needs a reason: it must be clearer than the sentence describing it. If not, use a sentence or table.
- Titles state the finding; subtitles give period, unit, and source. Example: "Weekly signups, January to June. Signups doubled after the May price cut, from 420 to 840 a week." Do not imply the price cut caused it without a design that supports cause.
- One value axis per chart. Bars start at zero; lines may not if the axis is clear and labelled.
- Use one accent color for the series being discussed and grey for comparisons. Label values directly where possible.
- A caption says what is plotted, the period, unit, and one takeaway. Alt text describes chart type, axes, and main pattern.
- Every number on a slide or page has a source on that page. Put source and person credits at readable size.
- Do not present a number on a slide that contradicts the attached table or chart.

## Data dictionaries and metric stories

A metric entry or data dictionary names: field or metric, plain definition, formula or source, unit, grain, allowed values, null meaning, owner, and freshness. Cut adjectives. For a dashboard summary, write what moved, over what period, against what baseline, and what the data cannot yet show.

## QA questions for numbers

- Does every number, unit, date, denominator, filter, and period match the source?
- Did the headline claim stay within what the design supports?
- Is any percentage missing its base, or any relative change missing absolute values?
- Is any correlation phrased as cause? Is any non-significant result phrased as "no effect"?
- Is precision appropriate, and are decimal and thousands marks consistent with the language?
- Are limitations, missing data, or alternative explanations visible?
- Did every chart or table title survive a falsification check?
