# Data and analytics narratives

Dashboard summaries, chart captions, metric stories, analysis emails, slide notes, data dictionaries and report recommendations. The reader has a decision to make. Say what the data shows, over what period, and what it does not show yet.

## Read first

- **The question and the audience.** What decision does this text support? An operator needs the number and the next step; an executive needs the takeaway and the uncertainty; an analyst needs definitions, filters and caveats.
- **The metric definition.** Period, segment, denominator, sample size, comparison baseline, source table or dashboard. Numbers and definitions must match the source.
- **What kind of claim the data supports.** A count or rate is description. A before/after without a control is not proof of cause. A correlation is a link, not a cause.

## Never change

- Numbers, units, percentages, dates, time windows, segment names, sample sizes, confidence intervals, p-values, denominators and precision. Keep decimals and thousands separators exactly.
- Filter names, query names, column names, dashboard names, links, metric IDs, chart labels, source names and definitions.
- A limitation, caveat or missing-data note. Moving it below the headline is still hiding it.

## What to fix

- **Vague importance.** "Data-driven insights", "significant growth", "game-changing results" and "robust performance" without a number or comparison. Replace with the number, period and baseline: "orders rose from 1,200 to 1,540 in March, up 28% on February."
- **Cause where there is only a link.** "Onboarding increased retention" from an observational before/after becomes "retention rose after onboarding changed; a June campaign ran at the same time, so we cannot separate the two effects." Use *linked to, associated with, followed* unless the design supports cause.
- **A percentage without its base.** Say "18 of 240 users (7.5%)", not only "7.5%". Give the count with the share when the reader might ask "of what?".
- **Relative change without absolute values.** "Doubled" can mean 2 to 4 or 20,000 to 40,000. Give both or the absolute pair.
- **Cherry-picked windows and precision.** Name the period and comparison ("vs the previous 4 weeks", "year on year"). Do not round a precise result into certainty, or keep 6 decimals when the sample supports 2.
- **Empty chart captions.** A caption says what is plotted, period, unit and the one takeaway: "Weekly signups, January to June. Signups doubled after the May price cut, from 420 to 840 a week." Alt text describes the chart type, axes and main pattern.
- **Data dictionaries and metric docs.** Field or metric name, plain definition, formula or source, unit, grain, allowed values, null meaning, owner and freshness. Cut adjectives.
- **Recommendations.** State the action, the evidence, the trade-off and what would change your mind. Keep a limit or caveat with the claim it qualifies.

## Examples

**Dashboard summary, English**

> Before: Our data-driven insights reveal a significant surge in engagement, highlighting the power of our seamless onboarding experience. Daily active users grew by 42%.
>
> After: Daily active users rose from 12,000 to 17,000 between 1 and 30 June, up 42% on May. Onboarding changed on 8 June, and a campaign also ran that month, so we cannot yet credit onboarding alone.

**Ringkasan laporan, Indonesian**

> Before: Berbagai insight komprehensif menunjukkan peningkatan signifikan pada performa penjualan yang mencerminkan kualitas layanan yang semakin baik.
>
> After: Penjualan naik dari Rp120 juta menjadi Rp150 juta pada Maret, 25% lebih tinggi dari Februari. Dua toko baru dibuka bulan itu, jadi kenaikan ini belum bisa dikaitkan dengan perubahan layanan saja.

## Second pass for this medium

- Does every number, unit, date, denominator and filter match the source?
- Does the headline claim stay within what the design supports, with correlation and cause kept apart?
- Does each chart or dashboard summary name the period, the unit and one takeaway?
- Is any limitation, missing data or alternative explanation missing or buried?
