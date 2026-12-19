# Analysis traps

The places where analytical reports most often go wrong, with the check that catches each one.

## Classifying many items

These apply when the report sorts many pages, records or accounts into actions.

- Automate the detection and do the judgement yourself. A script finds candidates and measures them. You decide what each one is, having looked at it. A delete list built from file names in a shared drive can shrink sharply once each file is opened, with the rest needing a small targeted fix.
- Never classify an item from its label. Slugs, filenames, table names and ticket titles correlate with content but don't contain it. A slug can't tell an article that reviews a product from one that sells it.
- Validate the classifier on known cases before trusting its totals. A pattern that matches navigation or sidebar text over-fires badly. Sample each bucket and tighten until the buckets hold.
- Add a review bucket for items the rule can't decide. Honest uncertainty keeps the headline percentages credible.
- Rank the work by measured value per item (traffic, revenue, usage), not by the classifier's severity alone.
- Never recommend a destructive fix for a non-destructive problem. Deleting a substantial asset because one attribute is wrong is out of proportion.
- Expect a domain expert to spot-check the list. If they can name a counterexample in seconds, the classification was pattern-matching.

## Attribution

- Test the counterfactual. Segment the data and check whether the rest of the system behaved independently of the proposed cause.
- Correlation with a known event is not proof, and absence of correlation is not exoneration. Check whether a sibling asset shows a cleaner match, whether the shape of the effect fits the mechanism, and whether there's a documented mechanism or only timing.
- Trace load-bearing facts to their origin. Repetition across outlets isn't corroboration.
- Check that a distinguishing fact distinguishes. Look at earlier instances before building on "this one was different because...".

## Dating an event

These apply to a traffic drop, outage or regression.

- The event date is the first day the metric reaches the floor it then holds, not an earlier day that was merely low.
- Pull a baseline eight to twelve times the length of the event window. Without it you can't tell what a normal bad day looks like.
- Test any earlier dip against the system's own history. Sharp one-day falls that recover within days are often routine noise.
- If a candidate day is still many times above the eventual floor, the event hasn't happened yet at that point.
- Vendor announcement windows are imprecise. Prefer one event over two unless the data clearly shows two.

## Metric distortions

- Third-party scores and vendor grades don't correspond to the platform's own signals and can be inflated. Judge the thing on its substance.
- Don't headline a percentage the base distorts. If a metric was dominated by low-value volume, its collapse looks catastrophic and means little. Report the measure that matters commercially and explain the distortion.
- Watch the denominator. A rate that improved because the base shrank is not progress.
- Trend figures across a growing set (new sites, new products) compare like for like only, entities that had a previous period, and say so.

## Absence questions

"Do we have X yet?" looks like a yes or no lookup. A bare "no" implies a problem the evidence hasn't established. For empty search results in general, see the evidence-led-diagnosis skill (`references/absence-and-empty-results.md`).

1. Search properly before concluding absence. Vary the terms (full name, abbreviation, the counterparty's own reference format), search by sender as well as subject, and sweep everything from that counterparty since the triggering event.
2. Open the near miss. A similar document from the same counterparty will surface and look like the answer. Read it to confirm it covers the right job and period.
3. Find last cycle's precedent. When did the equivalent arrive last time, and what triggered it? "Not yet" two months out may be ahead of schedule.
4. Name what differs from last cycle (a new contact, a changed process, an outdated quote), since that's where the risk sits.
5. Close with the next move. If it involves a third party, draft the message for approval and don't send it.

## Coverage checks

- Keep the extracted source items as a list in the build script.
- After writing the artifact, read it back and assert every source item appears.
- Print full coverage or the missing items, iterate until clean, then report the counts ("32 of 32, 23 of 23") instead of a general claim of completeness.
