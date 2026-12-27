---
name: product-universe
description: Use WisePPC MCP to find and prioritize relevant search terms for an Amazon ASIN, model or product idea. For each term, identify competitors among the three most-clicked products and group their variations. On refresh, show which terms and competitors changed since the previous run.
license: MIT
---

# Product Universe

Return two linked views that serve as the foundation for listing SEO, advertising, and competitor research:
- **Term Universe** is the prioritized keyword base for **listing content & SEO** (title, bullets, description, backend terms, indexing checks, and rank tracking) and **keyword ad targeting**.
- **ASIN Universe** is the competitor map for **studying rivals** (positioning, images, A+ Content, Brand Story, Brand Store, and reviews), **monitoring** their prices, promotions, and search-term positions, and **competitor ASIN ad targeting**.

Start from any relevant search to see the products shoppers clicked, or from any competing product to see the variations and searches connecting it to the seller’s product. Leave listings, advertising, tracking and account settings unchanged.

## Set the scope

Use the [WisePPC mapping](references/wiseppc.md) for the report joins and calculations. Confirm the marketplace. For a listed product, resolve the seller’s child ASINs. Respect a request for a specific variation. Clarify ambiguous matches that would change the product. If it serves several uses, research each separately and preserve every use label after merging.

For a new product, start with the seller’s description and two differently worded searches. When SQP and ads are unavailable, run both discovery passes and the refresh using real Top Search Terms and catalog data. Rank by fit and dated Search Frequency Rank. Leave seller metrics unknown. With no seller ASIN, group potential competitors and flag ownership as unchecked.

Post brief stage updates as you work — at **scope & seeds**, **discovery & exclusions**, **shortlist cutoffs**, and **final reports** — naming your picks, consequential exclusions, alternatives, dates, thresholds and how each choice affects coverage.

## Build the universe

1. Choose relevant seeds with distinct wording from the product’s strongest Search Query Performance (SQP) queries and converting **Sponsored Products** and **Sponsored Brands** keyword search terms if advertised. Keep SQP, Sponsored Products and Sponsored Brands separate. Use whichever sources are available; if evidence is thin, use listing copy or seller wording. Preserve strong exact phrases even when a shorter seed finds more variations.
2. Search 52 complete weeks of Top Search Terms in Brand Analytics (BTS, `brand_top_search_terms`). Match stems, word order variants and relevant synonyms broadly. Keep exact phrases, dates, ranks and seed links.
3. Deduplicate clicked ASINs. Exclude poor matches and seller families. Check each sibling for the same use, especially in mixed families. Put clearly irrelevant ASINs in `omit` with a reason; set aside unresolved products and conflicting family links. Never infer from title silence that a product lacks a feature without checking photos or live listing copy.
4. Reverse the lookup over those 52 weeks for relevant competitors and verified siblings. Track seller ASINs separately. Recheck new phrases against the product’s uses, keeping valid alternate-language searches (such as Spanish on Amazon US). Merge exact terms across sources, retaining terms without BTS matches. Show which competitors led to each new phrase.
5. Prioritize by relevance, search volume or Search Frequency Rank (SFR — **lower SFR means higher demand**; never sum SFR, and do not equate SFR with exact search volume), click-through rate and conversion rate. Show sample sizes. Note that ad search-term metrics blend placements and **Product Pages placements heavily skew CTR and CVR** (high impressions, much lower CTR and distorted CVR compared with search placements): never downgrade or exclude a high-fit term on blended ad CTR or CVR alone without checking SQP and placement context. Keep both high-demand core terms and product-defining attribute or converting terms in the refresh shortlist, state the exact cutoff used, and flag adjacent intent, brand names and uncertain terms.
6. Refresh the leading exact phrases over the latest 90 available days. Remove the ASIN filter to find new competitors. Keep daily and complete weekly results separate. Repeat fit, ownership and sibling checks on the combined ASIN list.

Count a family once per search and reporting period even when two variations appear in the top three. Retain each clicked variation and rank. Distinguish siblings found only in the catalog. If a parent ASIN itself appears in top-three clicks, preserve both roles (parent and clicked ASIN), count it once and do not guess which child was clicked. Without verified ownership, report the terms and label potential competitors unverified.

## Report to the seller

Prepare the [input format](examples/input.json) with the observed data and run `python3 scripts/analyze.py input.json` from the skill folder with Python 3.10 or later. The analyzer groups the screened observations, calculates rates and compares snapshots. If Python is unavailable, apply the same checks with available tools and state the method.

Lead with findings and limits. In Term Universe and ASIN Universe, make every matching term, family and clicked variation accessible — **never silently cap or truncate linked lists** (such as top 10). Keep **SQP purchases, Sponsored Products orders and Sponsored Brands orders** separate in every headline total, summary card, table, sort control and note; keep any `(Other)` aggregate ad row in source totals without assigning it to a phrase. When your assistant supports interactive HTML artifacts, build two linked self-contained views usable at split-pane widths (~800 px); otherwise return structured tables or files.

For every ASIN, link its full identifier and thumbnail to the Amazon listing. Include brand, full title, size, color and parent or child status. Click rank alone cannot establish organic position, click volume or market share, and appearing only in daily BTS does not establish a new competitor (it may reflect a short-term spike or promotion).

Suggest follow-up work suited to the seller’s goal. Use an available skill or explain how to proceed with available tools. Check listing copy, rank and indexing separately. Missing rank cannot establish failed indexing. Shortlist keyword and competitor ASIN ad targets. Compare competitors’ images, A+ Content, Brand Story, Brand Store, reviews, dated prices and promotions for matching variations. Verify competitor creative against the live listing or Store. A change in click rank alone cannot establish the effect of a promotion or creative change.

## Refresh at least monthly

Recommend a rerun at least monthly and give a next review date. Return a private dated baseline with inputs, selection reasons and results. Save only where the seller requests. If a baseline exists, repeat both passes and preserve both versions.

Show added or missing terms, demand (`sfr`) and priority changes, performance differences over equal, complete, non-overlapping periods (keeping SQP, SP and SB separate, using percentage points for rates), rank swaps and who entered or left the top three for each affected search. Give both sets of dated ranks at the same frequency. Distinguish variation swaps and changed parent links from new competitors. Avoid forcing a one-to-one replacement when several products moved. Separate coverage gaps, partial coverage, changed seeds and untested terms from observed changes, and never claim a competitor departed on partial coverage alone. Suggest the next checks even when nothing material changed.
