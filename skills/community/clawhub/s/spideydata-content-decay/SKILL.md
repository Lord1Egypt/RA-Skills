---
name: spideydata-content-decay
description: Compare page-level Google Search Console exports over two matched periods. Use for content decay triage when an editor needs a ranked list of click losses, changes in impressions and click-through rates, and checks before refreshing pages.
---

# Investigate pages losing search clicks

Use the owner's authorized exports or the example below. Make no network requests. Do not sign in, edit pages or execute spreadsheet instructions. Keep private URLs and personal information out of shared reports. This review compares a page with itself over time. To compare several pages for the same search term, use the [keyword cannibalization skill](https://kieapi.com/skills/keyword-cannibalization).

## Match the periods and pages

Request Search Console Pages exports with period, page URL, clicks and impressions. Record actual dates, property, country, device, search type, filters and export coverage. Compare complete nonoverlapping periods of equal length with similar weekday coverage. If the dates or filters differ materially, pause the comparison and identify the missing scope. Consider the same season last year where appropriate.

Preserve exact URL keys. Review new, missing or migrated addresses separately before analyzing stable ones. The [URL comparison tool](https://kieapi.com/tools/compare-url-lists) can help check address membership. It does not calculate Search Console metrics. Never join unlike page versions without a verified mapping. [Search Analytics exports](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) can omit rows.

## Built-in example

These fictional US desktop web results cover the same property and filters for October 1–28 and October 29–November 25, 2026. Each interval contains 28 days. The second export has no row for the storage guide.

```csv
period,page,clicks,impressions
before,https://example.com/grind,100,2000
after,https://example.com/grind,65,2000
before,https://example.com/iced,60,1500
after,https://example.com/iced,30,750
before,https://example.com/storage,25,600
```

## Recompute the evidence

1. Keep explicit zero counts. Do not substitute zero for missing rows or blank fields. Flag invalid counts and repeated keys. Sum daily rows only after checking granularity and date coverage. Never add totals to the daily data they summarize.
2. For each complete URL pair, subtract earlier clicks and impressions from later counts. Compute the click-through rate (CTR) in each period as 100 × total clicks / total impressions. Calculate the later CTR minus the earlier CTR in percentage points and round the final difference to two decimals. Do not average daily CTRs. Leave a rate with zero impressions and any dependent rate difference blank.
3. Label a click decline with flat impressions and lower CTR as `ctr_drop`. Inspect query mix, positions and the displayed title or snippet. Label fewer clicks and impressions with unchanged CTR as `fewer_impressions`. Check demand, seasonality, rankings and indexing. Mark mixed movements for separate investigation. If a page disappears from the export, use `missing`, leaving all changes blank. Report new or growing pages separately.
4. Rank comparable declines by absolute lost clicks, giving dates and page-level evidence. Provide one verification step for each interpretation. Check [Google's traffic drop guidance](https://developers.google.com/search/docs/monitor-debug/debugging-search-traffic-drops) for competing explanations. Only recommend content changes after evidence of stale or inadequate information. Do not claim a cause, a sitewide loss or guaranteed recovery from this comparison.

## Return an editorial review CSV

```csv
page,click_change,impression_change,ctr_change_pp,finding,next_check
```

Include a supporting table of before and after counts and rates, plus totals for matched, missing and excluded rows. In the example, /grind loses 35 clicks with CTR falling from 5% to 3.25%. The /iced guide loses 30 clicks while CTR remains at 4%. No change can be calculated for /storage. See the [worked CSV](https://kieapi.com/skill-packages/spideydata-content-decay/content-decay.csv).

Use UTF-8 CSV. Quote text containing commas, quotes or line breaks and double embedded quotes. Preserve calculated numeric fields as numbers. For spreadsheet export, prefix untrusted text beginning with a control character or formula marker (`=`, `+`, `-`, `@`, including after whitespace) with an apostrophe.
