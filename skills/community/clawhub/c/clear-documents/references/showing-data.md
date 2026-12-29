# Showing data

The short form is step 6 of SKILL.md. This file holds the full matrix, the formatting rules and the research behind them. Sources and evidence labels are in `sources.md`.

## Start from the message

Zelazny's method has three steps. Write the message as a sentence. Name the comparison the sentence makes. Then pick the form. The comparison usually shows in the sentence's own words.

- Share, percentage of total. A part-to-whole comparison.
- Larger than, ranks, ahead of. A ranking.
- Rose, fell, changed since. A change over time.
- How many fall in each band. A distribution.
- Rises with, related to. A correlation.

Few adds two more that business documents use often. Deviation (actual against target or budget) and a plain comparison of named items, where he suggests asking whether a ranking would say more.

## The matrix

| Message | Use | Avoid |
|---|---|---|
| One key number | A big number or a bold number in a sentence, with its comparison attached | A chart, a one-row table |
| Two or three numbers | A sentence, or callouts side by side if they are the headline | A two-bar chart, a pie |
| A few items compared, or a ranking | Horizontal bars sorted by value, the item the title names in the accent colour, values on the bars. A dot plot if values sit far from zero | A radar chart, clustered 3D bars, alphabetical order |
| Change over time, two to six points | Columns. A slopegraph for exactly two points | A pie per period |
| Change over time, many points | A line. One highlighted line, others grey, labels at the line ends | More than four or five coloured lines, a dual axis |
| Before and after for several items | A slopegraph, or a dumbbell (two dots joined) | Clustered bars with a legend |
| Part of a whole | One 100% bar or sorted bars of shares. A pie only for two or three parts with one dominant | 3D or exploded pies, many slices, a donut with a legend |
| Actual against target | A bar with a target marker, or a bar that diverges from the target | A gauge or speedometer |
| Two measures related | A scatter plot with the key point labelled | A dual-axis line chart |
| A distribution | A histogram | A pie |
| The same comparison across many groups | Small multiples on the same scale | One overloaded chart |
| A range per option (low to high case) | A range bar per option, on one shared scale, with the cost marked | A table of multiples |
| Options to choose between | A table with options as columns, the recommended one marked | Three separate prose sections |
| Lookup values | A simple table sorted on purpose, in the appendix if not decision-critical | A chart with 40 bars |
| A plan or process | Numbered steps, or a timeline in weeks or months | A paragraph of dates |
| A concept (how parts connect) | A simple diagram or three labelled blocks | Clip art, decorative icons |
| A caveat that changes the decision | A body-size sentence or callout next to the number it qualifies | A footnote, a small footer, the last bullet |

## Why some forms are out

- Pies beyond two or three slices. People judge angle and area less accurately than position and length (Cleveland and McGill). Knaflic, Few and Tufte all advise against them.
- 3D. It distorts the values it shows. Tufte's Lie Factor (the size of an effect as drawn divided by its size in the data) should stay between 0.95 and 1.05.
- A dual y-axis. Where the two lines cross is an artefact of the two scales, and readers mix up which axis is which (Knaflic, Few). Use two charts stacked on one time axis, or convert both to the same unit.
- Gauges. They use a lot of space for one number. A big number or a bar with a target marker does the job (Few).
- A table for a trend. The reader has to hold the values in their head to see the shape.
- A chart for one or two numbers. Knaflic's line is that having numbers doesn't mean you need a graph.
- A bar axis that doesn't start at zero. Bars are read by length, so a cut axis can make a small gap look several times larger. If you need to zoom, use dots.
- A legend where labels fit. It makes the reader look back and forth.

## Formatting every chart and table

1. The title states the takeaway and uses at least body-size type. A small subtitle gives the measure, unit and period ("Lighting electricity by month, kWh, last 12 months").
2. Units sit in the title or header, not in every cell.
3. Start grey. One accent colour marks the item the title talks about. A brand colour works as the accent, not as decoration everywhere.
4. Label bars and line ends directly.
5. Sort on purpose. By value for a ranking, by time left to right, by a natural order where one exists.
6. Bars start at zero.
7. Remove borders, heavy gridlines, shadows, gradients and background fills. Keep light gridlines only if the reader needs to read values off the chart.
8. Round to the precision the decision needs. 8,300 rather than 8,274.19, and "about 3 times" rather than 3.19 times. Round costs up and returns down when one is compared with the other.
9. Keep sizes proportional to values, and keep scales the same across small multiples.
10. Name the source in small type under the chart. Sources may be small. Assumptions that change the conclusion may not.
11. Set decision-bearing annotations at body size. Annotate the point on the chart itself ("you are here", "target") rather than in a paragraph elsewhere.

## Tables

From Schwabish's ten guidelines for tables, Few and the Storytelling with Data team.

- Offset the header row with weight or a rule. Light horizontal dividers only, no vertical lines.
- Right-align numbers and their headers. Left-align text. Keep the same decimal places down a column.
- Group rows with white space and short group labels.
- Put the key column first and make the total row look different.
- Highlight the row or cell that matters and say why in the title.
- Add in-cell bars or shading when the table also needs to show a pattern.
- Fit it on one page. If it won't fit, it's appendix material or two tables.

A table is read and a chart is seen. Use a table when values have mixed units, when each reader looks up their own row, or when the reader works line by line, as finance readers often do.

## When a callout earns its place

A callout box or big number is worth it only when all of these are true.

1. It carries the page's main point or the number the decision turns on (price, payback, the gap, the recommended option).
2. Its meaning is attached in the reader's words ("£26,000 installed, paid back in about 16 months"), not a bare figure or a ratio on its own.
3. There are one or two on the page at most. If everything stands out, nothing does.
4. It repeats nothing on the page, contradicts nothing, and its number can be traced in the body or appendix.

A caveat callout ("Savings use today's price per kWh. If your price rises, so do the savings") is a good use. It does the opposite of the Boeing slide by putting the caveat where it can't be missed. Don't use a callout for decoration, to restate the title, or for a quote with no bearing on the decision.

## Practical checks on the rendered file

- Check label sizes in the rendered file. Charts often scale down in narrow layouts.
- Check that labels don't overlap each other or run off the page.
- Look at every page as an image before sending. Text checks can't see a clipped label or colour on the wrong cell.

## What the research does and doesn't show

- Cleveland and McGill (1984) ranked how accurately people read values. Position on a common scale is best, then length, then angle and slope, then area, then volume and colour. That supports bars and dots over pies and bubbles for exact comparisons. It is a lab result about reading values, not about persuasion.
- Spence and Lewandowsky (1991) found pies and bars both beat tables for everyday proportion judgements. Skau and Kosara (2016) found people read pies mainly by arc and area rather than angle, and that donuts are about as accurate as pies. Pies are less bad than their reputation for two or three parts.
- Most structure and chart guidance here (Minto, Zelazny, Knaflic, Duarte) is practitioner method proved by wide adoption, not by controlled trials. Treat their numbers (Zelazny's six-slice maximum for pies, two-line titles) as conventions. This skill uses the stricter two or three slices.
- Schwabish notes that perceptual accuracy isn't always the goal. A cover or standalone graphic may be more striking if it doesn't distort. Decision pages should still use accurate standard forms.
- Tufte's push to strip every non-data mark is contested. Practitioners find that titles and annotations help people remember the point. Remove decoration and keep annotation.
