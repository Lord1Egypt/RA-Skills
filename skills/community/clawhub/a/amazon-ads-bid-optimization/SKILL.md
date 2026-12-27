---
name: amazon-ads-bid-optimization
description: Evaluate a Sponsored Products bid or placement cut for fixed-bid or dynamic down-only campaigns without starving healthy placements or crashing traffic.
license: MIT
---

# Amazon Ads Bid Optimization

Evaluate a Sponsored Products bid or placement adjustment before changing live settings. Compare each placement’s recent cost per click against the maximum cost per click your target ACOS supports, and protect winning or thin-sample placements from flat cuts. Leave campaigns, targets, bids and budgets unchanged.

## Set the scope

Use the [WisePPC mapping](references/wiseppc.md) for report joins and exclusions. Confirm the seller, Ads profile, marketplace, currency, target ACOS and maximum step size (default 10%). Resolve the target campaign, ad group, advertised SKU and ASIN, active bidding strategy, placement adjustments and any attached bid or ROAS rules.

Post brief stage updates as you work — at **scope & settings**, **windows & exclusions**, **placement simulation**, and **final recommendation** — naming the exact campaign and target, chosen windows, excluded dates and any holds.

## Core decision rules

1. **Use two windows for one decision ACOS.** Read conversion rate and order value over a long settled window (such as 13 to 26 weeks, keeping earlier bid edits inside and dropping attribution lag plus short-stock days). Read cost per click, clicks and impressions only from the local day after the last bid or placement edit through the latest complete local day. Judge each placement on recent CPC divided by settled sales per click, shown alongside the recent window’s own ACOS.
2. **Protect winning and thin placements — never cut flat on a campaign total.** Always inspect every placement (`Top of Search`, `Rest of Search`, `Product Pages` and any extra placement) before and after. When one placement runs above target while another is healthy, lower the base bid and raise the healthy placement’s adjustment together so only the weak placement drops.
3. **Keep routine cuts small (10% maximum step).** Traffic typically falls much faster than a bid cut; cutting proportionally to an ACOS gap often strips out most impressions. Cap routine steps at 10% on the effective bid, then plan a placement-level impression check three full local days after any approved edit so an unintended drop on a healthy placement can be reversed promptly.
4. **Blend thin placement samples against the product benchmark.** A placement needs enough settled clicks (typically at least 20) before moving on its own numbers alone. Below that, compare raw conversion rate alongside an expected conversion rate shrunk toward the product’s own placement benchmark — never the whole account average — and protect active thin placements.
5. **Check search terms before cutting a discovery campaign.** For automatic, broad, phrase or category campaigns, review search terms first (using `amazon-ads-search-term-harvesting`) so wrong-product or overlap negatives remove waste before a bid cut trims converting searches too.
6. **Check bidding strategy, rules and shared scope.** Fixed bids (`fixed`) and dynamic bids — down only (`down_only`) cap bids at the effective bid ceiling and qualify for the grid model. Hold on `up_and_down`, active rule-based ROAS or bid-schedule rules, stacked audience or Amazon Business adjustments, or multi-target campaigns where one placement adjustment moves unrelated targets. When a hold fires, name the blocking setting, list the affected targets or rules, and explain the safest next step (such as splitting placement control, checking rules or reviewing search terms).
7. **Flag red-flag spend and structural traps.** Call out any enabled target whose settled spend exceeds 1.5 times the product’s return-netted profit margin (overall or at a single placement) for case-by-case review rather than waiting through routine 10% steps. Check whether Off Amazon spend is leaking (limit Off Amazon at the campaign level instead of cutting on-Amazon bids), whether a non-exact target on the same SKU outbids an exact target at top of search, and remember that Product Pages placements carry heavily skewed CTR and CVR compared with search placements. Before proposing any bid raise, verify FBA stock cover and cross-variation purchased mix.

Search allowed base bids and modifier steps together. Preserve the exact effective bid wherever ACOS meets target or impressions exist but the sample is insufficient. Hold if no permitted cut protects those placements.

## Report to the seller

Prepare `input.json` matching [examples/input.json](examples/input.json) and run `python3 scripts/analyze.py input.json` read-only with Python 3.10 or later.

Show the full campaign ID and console name, target ID and text, and advertised SKU and ASIN. Present a clear placement table (Top of Search, Rest of Search, Product Pages and any extra placement) with recent impressions, clicks, spend, realized CPC, settled conversion rate, CPC goal, implied ACOS, and effective bid before and after. List excluded dates with reasons, any active rules or shared targets, and the exact next check after an approved edit. When your assistant supports interactive HTML artifacts, present a clean self-contained summary view alongside your concise written findings.
