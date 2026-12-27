---
name: amazon-ads-search-term-harvesting
description: Find Sponsored Products searches worth testing as exact-match keywords, review wasted search terms by placement without cutting profitable traffic, and audit existing negatives.
license: MIT
---

# Amazon Ads Search Term Harvesting

Turn settled Sponsored Products search-term history, Search Query Performance and Brand Analytics Top Search Terms into three safe actions: exact-keyword trials for repeatable winners, placement-checked exclusions for wasted spend, and audits of old negatives blocking converting searches. Leave campaigns, targets and negatives unchanged.

## Set the scope

Use the [WisePPC mapping](references/wiseppc.md) for report joins and exclusions. Confirm the seller, Ads profile, marketplace, currency, target product or ASIN family, target ACOS, attribution lag and review windows. Keep the benchmark period earlier than and disjoint from the evaluated search-term window.

Post brief stage updates as you work — at **scope & windows**, **coverage & relevance**, **analyzer results**, and **final action plan** — naming selected sources, excluded short-stock or unsettled days, thresholds and any coverage gaps.

## Core decision rules

1. **Combine singular and plural forms before judging.** Amazon exact match serves both singular and plural searches from one keyword, while search-term and Search Query Performance reports split them into separate rows. Sum search volume, clicks and orders across singular and plural forms and check exact coverage in either form so you never create duplicate exact keywords or undercount demand.
2. **Use three read-only lenses together.** Pair Sponsored Products search terms (cost, clicks, orders and ACOS per placement — click-gated only, so search-term CTR is inflated and not comparable with campaign CTR) with Search Query Performance (search demand and your purchases per click versus the market — do not scale ads on a listing that converts below the market; fix the listing first) and Brand Analytics Top Search Terms (which products shoppers actually click, to separate same-kind relevance from wrong-product overlap).
3. **Require repeatable performance and ACOS fit for exact trials.** Single-window winners often revert in the next month. Screen candidates on an earlier settled stretch and check whether they hold in a recent settled holdout stretch, prioritizing ACOS against the product’s target over raw order count alone. Check stock cover before recommending new exacts, and note sensible starting bids (roughly 20% above realized source CPC, or target ACOS times order value times expected conversion rate when no ad clicks exist yet).
4. **Judge zero-order terms by missed orders and margin red flags.** Estimate missed orders from settled clicks and the advertised variation’s own conversion rate per placement — never the account average. A missing benchmark rate for any clicked placement leaves the gap unknown. Leave thin zero-order terms alone, review bid reductions before exclusions when missed orders are moderate, and flag any target whose settled spend exceeds 1.5 times the product’s return-netted profit margin immediately for case-by-case review.
5. **Protect healthy placements and account for Product Pages skew.** A negative blocks a search term across every placement in that ad group or campaign. Always check placement breakdown before proposing an exclusion, and remember that Product Pages placements carry sharply lower CTR and distorted CVR compared with search placements.
6. **Verify live exact delivery across the full state chain.** Confirm the campaign, ad group, ad and exact target are all enabled — an enabled exact inside a paused ad group serves zero impressions and never counts as live coverage. Never negate a single-term phrase or broad campaign on its own keyword (tune its bid per placement instead), and flag any top-of-search bid inversion where a non-exact source on the same SKU outbids the exact target.
7. **Separate wrong-product terms, root words, product targets and ad types.** Exclude verified wrong-product terms once intent is confirmed. Reserve negative phrases for clear wrong-product root words checked against converting queries first — never blindly block size or attribute words, and never copy negatives between campaigns unchecked. Place negative exacts and negative product targets at the ad-group level and negative phrases at the campaign level (noting category or theme campaigns are keyword-only and reject product negatives). Control Off Amazon spend at the campaign level rather than through search-term negatives. Evaluate ASIN search terms by full competitor variation family rather than isolated children. If also reviewing Sponsored Brands, keep it separate: Sponsored Brands has no true exact match, takes negatives at ad-group level only and rejects keyword negatives in product-targeting ad groups.
8. **Audit existing negatives on past converters.** Flag active negatives that block relevant terms with historical orders and no verified live exact — the fix is launching and verifying the exact target first rather than deleting negatives blindly.

Before excluding a relevant query, require one unblocked exact target in another ad group with verified recent clicks for that query and variation in every weak placement. If healthy placements meet the protected spend share, review placement bids first.

## Report to the seller

Prepare `input.json` matching [examples/input.json](examples/input.json) and run `python3 scripts/analyze.py input.json` read-only with Python 3.10 or later.

Show full campaign, ad-group and target IDs alongside console names, plus full ASINs and SKUs with clickable Amazon listing links. Group output into exact-keyword trials, placement reviews, safe exclusions, exact-delivery verifications, existing-negative audits, unmatched negatives and suppressed rows (separating newer unsettled clicks). When your assistant supports interactive HTML artifacts, present a filterable self-contained report alongside your concise written summary.
