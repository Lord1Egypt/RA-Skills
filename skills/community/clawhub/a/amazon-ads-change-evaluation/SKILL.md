---
name: amazon-ads-change-evaluation
description: Measure delivery and settled sales changes after an applied Amazon Sponsored Products edit using comparable days matched by weekday, price and promotion.
license: MIT
---

# Amazon Ads Change Evaluation

Measure what actually changed after an applied Sponsored Products edit by isolating the edit window, matching comparable days by weekday, price and promotion, and separating fast delivery signals from settled conversion results. Leave campaigns, targets and bids unchanged.

## Set the scope

Use the [WisePPC mapping](references/wiseppc.md) for edit timelines, daily metrics and covariate matching. Confirm the seller, Ads profile, marketplace, currency, campaign, exact applied edit timestamp, comparison limits and attribution lag.

Post brief stage updates as you work — at **edit timeline**, **day matching & covariates**, **analyzer readouts**, and **rollback & follow-up check** — naming adjacent edits, matched pair counts, excluded dates and unsettled days.

## Core decision rules

1. **Isolate the edit and match comparable days.** Never blend two edits into one window or compare deal days against regular days.
2. **Respect reaction speed and attribution maturity.** Bid cuts, pauses and large placement shifts take effect from the next full local hour (making the edit hour and day mixed), whereas restarting after a pause of seven days or longer typically takes 13 to 24 hours to ramp. Judge delivery first, then wait for settled attribution before scoring sales and ACOS: seven full local days for Sponsored Products (with +7 days provisional, +14 days the main decision read and +28 days stability confirmation), and 14 full local days for Sponsored Brands and Sponsored Display.
3. **Run the three-day post-cut placement guard.** Three full days after any bid cut, check impressions per placement rather than campaign totals alone. If a placement that was already within target lost most of its impressions, flag for immediate rollback review rather than waiting for sales attribution to mature.
4. **Filter and report real-world covariates.** Exclude short-stock days (zero FBA fulfillable units, under seven days of cover, 30% or more of the variation family out of stock, or the first seven days after a restock). Check and report delivery-speed shifts (slower shipping promises sharply reduce conversion rate), price and promotion changes (never compare deal weeks against normal weeks, and note visible competitor price or promotion moves), listing or image changes, Off Amazon setting toggles (drop Off Amazon from both windows if changed mid-period), active bid or ROAS rules, and ad-mix changes inside the ad group (split baseline by ad ID if an ad was added or paused).
5. **Stay honest on sample size and total-product context.** Below the required pair count or settled clicks, report the readout as not readable yet and give the exact next maturity date instead of claiming no change. Consider rollback only for a supported breach with verified edit history and unchanged current settings; evaluate any later edit in its own comparison. Pair campaign results with total product units and tracked organic rank where available, remembering that a stockout period is never a valid ads-off test and that a before-and-after difference alone cannot establish causation.

Stop each window at the adjacent applied edit. Drop edit days. Match the nearest eligible pre-edit day to the earliest post-edit day with the same weekday, price and promotion. Rebuild the pairs for settled conversions separately from delivery.

## Report to the seller

Prepare `input.json` matching [examples/input.json](examples/input.json) and run `python3 scripts/analyze.py input.json` read-only with Python 3.10 or later.

Show the full campaign ID and console name, exact applied edit details, matched date pairs and excluded dates with reasons, and both delivery and settled tables broken down by placement (Top of Search, Rest of Search, Product Pages and total). State guardrail breaches, whether settings still match the edit, the next maturity check date and any unresolved covariates. When your assistant supports interactive HTML artifacts, present a clean side-by-side readout view alongside your concise written findings.
