---
name: amazon-profit-and-loss
description: Use WisePPC MCP or matching seller reports to build a reconciled Amazon seller profit and loss statement by period and product, explain why net profit changed, separate booked fee timing from purchase-day cohort profit after expected returns, audit itemized Amazon fees and missing product costs, and connect profit to closing inventory value and payouts.
license: MIT
---

# Amazon Profit and Loss

Build a reconciled Amazon seller profit and loss (P&L) statement for one marketplace and currency, explain why profit moved between periods, separate booked fee timing from purchase-day unit economics, audit itemized Amazon fees and missing product costs, and bridge profit to closing inventory at cost and settlement payouts. Leave product costs, listings, advertising, and account settings unchanged.

## Set the scope

Use the [WisePPC mapping](references/wiseppc.md) for dataset queries, fields, and reconciliation checks. Confirm the seller, a single marketplace (never sum money across currencies), the reporting dates, the period granularity (total, daily, weekly starting Monday, or monthly), the comparison window if analyzing change, and the fee timing basis:
- **Date charged** (`charged`, default): matches Amazon fee posting dates and settlement timing.
- **Period incurred** (`incurred`): shifts eligible monthly FBA storage, AWD or STAR storage, and high return rate fees onto the month they belong to.

Check data completeness before relying on profit. Fees, ads, refunds and product costs can all rise faster than sales, so compare each one before naming a cause. Keep product rows, account-level fees and unallocated ad spend together in store totals, and leave rows without a product out of product rankings. Never treat missing product costs or pending advertising days as zero. State whether each ratio uses ordered or net sales. Fees can post after the month of the sale, so check their timing before changing prices or bids.

Post brief updates at **scope and data readiness**, **reconciled P&L and fee audit**, **profit bridge and product triage**, and **cashflow and follow-up checks**, stating dates, currency, fee basis, cost coverage, and any provisional or missing inputs.

## Gather and reconcile the numbers

1. **Check Ads readiness and trailing-day completeness.** Inspect `applied.coverage` and exclude a partially loaded current day when reporting closed periods. A pending period or row (`ADS_PENDING`) leaves ad spend, attributed and organic figures, proceeds, profit and dependent ratios unknown in every total that includes it. Withhold the profit bridge if either period has pending ads.
2. **Pull the store P&L across all three row kinds.** Keep `product`, `no_product` (subscriptions, unallocated upstream AWD charges, account-level adjustments), and `unallocated_ads` (campaign spend without a product key) in store totals, grouped by currency.
3. **Audit cost completeness and return-cost rule.** Report unit cost coverage, uncosted SKU count, and every active SKU with `NONE` or `CURRENCY_MISMATCH` cost completeness (where `total_cogs` is null and `net_profit` treats missing cost as zero, overstating profit). Distinguish `PARTIAL` cost completeness (1 or 2 of vendor, shipping, and additional cost recorded, with COGS already deducted from `net_profit`) as an informational check on whether freight or extra landed cost was intentionally zero or omitted. State the active return-cost rule (`SELLABLE_RETURNS` vs `REFUNDS`), and never subtract `returned_cogs` a second time (it is already deducted inside `total_cogs`).
4. **Reconcile Amazon fees across families and keys.** Pull all 16 scalar fee families in `economics` alongside itemized `economics_fees` at `round=4` for the exact same scope, dates, currency, and fee basis. Charges are positive and credits (`RefundedReferralFee`, `FBAInventoryReimbursement`) are negative. Never add credits back on top of `total_fees_amount` and never sum slash-delimited sub-keys with their parent key.
5. **Separate booked P&L from purchase-day cohort profit.** Compare booked `net_profit` (includes posted refunds, monthly storage, and account fees) against `orders_profit`, `expected_returns`, and `orders_profit_after_returns` (purchase-day sales and estimated order fees minus product cost, ads, and actual or projected returns). Flag provisional recent days (`is_estimated`) and open return windows under 45 days (`returns_estimated`).
6. **Pull product and parent detail, plus optional closing stock, break-even, orders, and payouts.**
   - Group product rows by SKU alongside parent ASIN and parent SKU so losing child variations stay visible inside profitable parents. Add the count and subtotal in `anonymous_products` alongside the SKU rollup when reconciling to the product total. Exclude these rows from parent totals and SKU alerts.
   - Read end-of-period stock units and cost valuation from `consolidated_inventory` (`fba_total_cogs`, `awd_available_distributable_cogs`, `awd_total_inbound_cogs`, `grand_total_cogs`, `grand_total_uncosted`). If `fba_captured` or `awd_captured` is zero on a period close, report closing inventory value as unknown rather than zero.
   - When diagnosing ad profitability, read daily unit economics and `breakeven_acos_pct` from `breakeven` and target ACOS settings from session context.
   - When explaining why bank cash differs from profit, read `transaction_ledger` lifecycle buckets (`amount_released`, `amount_deferred`, `amount_disbursed`), `payouts`, and `expected_payouts` — never add `amount_deferred_released` to `amount_released`, because released reserve money is already counted in `amount_released`.
   - When auditing individual orders, Multi-Channel Fulfillment (MCF) fees, settlement status, or refund outcomes, drill into `orders_pnl` and state how its purchase-day plus posted-charge scope differs from store `economics`.

## Run the offline analyzer

Prepare the [input format](examples/input.json) from the observed reports and run `python3 scripts/analyze.py input.json` from the skill folder with Python 3.10 or later. The analyzer verifies row and fee-detail reconciliation, builds the store P&L waterfall with both Ordered-Sales and Net-Sales ratio bases labeled explicitly, checks the profit bridge against the change in net profit, rolls up parents while surfacing losing child variations, and flags cost gaps, return drag, lumpy non-order fees, above-breakeven ACOS, negative organic halo readings, inventory capture gaps, and payout differences. If Python is unavailable, perform the same reconciliation checks manually and state the method.

## Report to the seller

Lead with the headline store numbers, cost coverage, and any provisional or missing-data warnings before interpreting margins.

1. **Store P&L Statement:** Present Ordered Sales, Refunded Sales, Net Sales, Amazon Fees (expanded into the 6 groups: Order fees, Refund and return fees, Inventory fees, Deals and promotional fees, Reimbursements, and Other), Advertising (SP, SB, SD, Other, plus Unallocated ads), Net Proceeds, Net COGS (Ordered COGS minus Returned COGS), Net Profit, and optional closing Inventory at cost. Show both **Share of Ordered Sales** (matching the P&L Statement) and **Net-Sales Grid KPIs** (`net_profit_margin_pct`, `net_proceeds_margin_pct`, `net_fees_rate`, `net_tacos`, `net_profit_per_unit`) with every denominator stated clearly.
2. **Why Profit Changed (Profit Bridge)**. Reconcile the change in Net Profit across sales volume, price, product mix, refunds, fees, advertising and product costs for all row kinds. Measure price changes on SKUs sold in both periods at current units. Value volume changes at the prior store average price and show the remaining sales change as mix. Report the product cost change (`product_cogs_effect`) as one number. Then name the SKUs whose unit cost changed (`unit_cost_changes`) and the SKUs that could not be compared, with the reason for each (`unit_cost_not_compared`). A SKU that could not be compared may still have a new unit cost. If the bridge is unreconciled, report the gap before interpreting the effects. Note unequal period lengths, partial months or fee timing shifts.
3. **Cohort vs. Booked Profit and Product Triage:** Highlight SKUs that look profitable on `orders_profit` before returns but turn thin or negative on `orders_profit_after_returns`, SKUs missing landed COGS, losing child variations inside profitable parents, SKUs whose ACOS exceeds break-even ACOS, and SKUs hit by one-off storage, inbound, removal, or deal charges rather than recurring fulfillment costs. Note when negative organic sales reflect ad halo attribution rather than negative organic demand.
4. **Cashflow and Scope Boundaries:** When payout data is included, show the bridge from Net Profit to Net Proceeds, held DD+7 deferred reserves, and disbursed payouts. State clearly that operational Amazon P&L excludes sales tax and VAT (collected and remitted separately) as well as indirect business overhead outside per-SKU landed COGS (such as payroll, agency fees, and software).

## Suggest next checks

Recommend targeted read-only follow-ups suited to the findings — never apply COGS, price, listing, or bid edits without explicit seller approval:
- Missing or outdated product costs: gather supplier invoice, freight, and additional landed cost components per SKU and prepare a gated COGS review (note that WisePPC COGS stay private and are never sent to Amazon).
- High return drag or rising refunds: inspect customer return reasons and dispositions in `fba_returns` and listing expectations before cutting ads.
- Compare ACOS separately with break-even ACOS and target ACOS. Review bids or search terms for above-break-even SKUs. When spend is positive and attributed sales are zero, flag the spend and leave ACOS unknown.
- Sales volume drop without fee or ad spikes: inspect sessions, Buy Box share, and unit session percentage in `sales_traffic`, or stock cover and stuck inbound shipments in inventory reports.
- Cash stuck in reserves or unpaid lines: inspect settlement release dates in `transaction_ledger` and open line status in `orders_pnl`.
