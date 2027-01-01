# Chart captions and chart text
Use when: chart captions, chart titles, dashboard tile headings, chart alt text and short metric stories around a visual.

## Specific checks
- A caption says what is plotted, the period, the unit and the one takeaway: "Weekly signups, January to June. Signups doubled after the May price cut, from 420 to 840 a week."
- Chart alt text describes the chart type, axes and main pattern, not every data point; the image-role checks in [alt-text.md](../ux/alt-text.md) apply.
- Say what the pattern is and, separately, what might explain it. "Doubled after the May price cut" is safe when the timing is in the data; "doubled because of the price cut" needs a design that supports cause.
- Keep axis labels, units, dates, period, segment names, numbers, decimals and precision exactly as the source has them. Do not add a number to the caption that is not in the data.
- Name the comparison and window, and give both relative and absolute values when a change is stated: "from 420 to 840 a week", not only "doubled".
- Give the count with a share when a percentage is quoted: "18 of 240 users (7.5%)".
- A chart title or tile heading says what the chart shows or the finding, not "Q2 performance" or "Growth". If the draft title is a vague label, replace it with what is plotted.
- Keep filter and segment names, metric IDs and source links unchanged.

## Avoid
- "This chart shows our amazing growth", "Sales over time" with no period or unit, "Chart of data".
- "Signups doubled because of the price cut" when the data only shows the two happened together.
- Captions that describe the colour or style of the chart instead of what the reader should take away.

## Example
Before: "This chart shows our amazing signup growth over time. As you can see, signups went up a lot after May."
After: "Weekly signups, January to June. Signups doubled after the May price cut, from 420 to 840 a week. The price cut date is marked on the chart; the data does not test causation."
