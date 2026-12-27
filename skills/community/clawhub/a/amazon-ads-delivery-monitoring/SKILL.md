---
name: amazon-ads-delivery-monitoring
description: Diagnose a Sponsored Products impression drop across campaigns and product variations while separating partial reporting days, status or stock blockers, and sibling shifts.
license: MIT
---

# Amazon Ads Delivery Monitoring

Rank real Sponsored Products impression losses on a closed local day, separate incomplete reporting from confirmed zero delivery, and identify whether impressions were blocked by status, stock, budget or structural conflicts — or simply shifted to sibling variations. Leave campaigns, ads and bids unchanged.

## Set the scope

Use the [WisePPC mapping](references/wiseppc.md) for report joins and signals. Confirm the seller, Ads profile, marketplace, currency, closed monitoring date and comparable baseline window. Pull the complete ad roster for every product family in scope, including sibling variations across campaigns.

Post brief stage updates as you work — at **scope & roster**, **coverage & blockers**, **analyzer ranking**, and **root-cause summary** — naming the dates compared, campaigns set aside for partial reporting and verified blockers.

## Core decision rules

1. **Separate incomplete reporting from confirmed zero delivery.** Rank campaign losses using baseline dates complete for every ad in that campaign. Set aside campaigns with missing or partial monitoring days instead of treating missing rows as zero. Newer daily reports (typically the latest one to three days) often miss late local hours; compare daily totals against hourly stream delivery where available and mark incomplete days `partial`. Remember that zero rows in a daily performance report mean no reported activity, not confirmed zero delivery.
2. **Verify the full state chain — never trust stale delivery status fields.** Delivery status and reason labels frequently lag behind parent campaign or ad-group changes. Check campaign state, ad-group state, ad state and target state together, cross-checked against applied change history and actual impressions.
3. **Check observed blockers before testing sibling shifts.** Check status blocks, listing or stock availability and timed daily budget exhaustion before looking at sibling variations.
4. **Check common hidden causes before touching bids.**
   - **Stock and restock lag:** Zero FBA fulfillable stock with inbound units still in transit cuts impressions sharply (often by roughly two-thirds), and the first seven days after a restock commonly run near half of normal impressions.
   - **Post-pause ramp versus short pauses:** A brief daytime pause or midnight budget reset normally recovers by the next full hour, whereas restarting after a multi-day pause or launching a new ad can take 13 to 24 hours to ramp — do not mistake a first-day ramp for broken delivery.
   - **Top-of-search bid inversion:** An automatic, broad, phrase or category target on the same SKU with a higher effective top-of-search bid than an exact target can starve the exact of impressions (remembering that an automatic target with zero target bid uses its ad group’s default bid).
   - **Shared ad groups and Amazon Business twins:** Multiple ads inside one ad group let Amazon pin ads to different placements and hand most impressions to one ad. An Amazon Business-only twin bidding higher on Product Pages can displace a regular campaign’s Product Pages delivery.
   - **Daily budget exhaustion:** Verify timed mid-day cutoffs from hourly spend rather than relying on daily spend near the current budget limit alone.

For a serving, available ad with budget left, test two offsets on identical dates. Both the gain across other variations and the net gain across all other ads in the family must meet the offset threshold. A second ad for the losing variation can erase an apparent shift.

## Report to the seller

Prepare `input.json` matching [examples/input.json](examples/input.json) and run `python3 scripts/analyze.py input.json` read-only with Python 3.10 or later.

Show full campaign and ad IDs with console names, plus advertised SKUs and ASINs. Separate ranked campaign losses from coverage exceptions, show family-wide deltas alongside each losing ad, list confirmed blockers first, and name the exact next diagnostic check for every unresolved loss. When your assistant supports interactive HTML artifacts, present a clean summary table view alongside your concise written findings.
