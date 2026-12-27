---
name: inventory-replenishment-planning
description: Project FBA stockouts, time AWD-to-FBA transfers when auto-replenishment is late, turn missing FBA and AWD inbound units into claim next steps, and size supplier reorders to real case packs and minimums.
license: MIT
---

# Inventory Replenishment Planning

Project when FBA stock will run short, distinguish delivery-speed risk from true stockouts, reconcile AWD and FBA shipments as single physical movements, and calculate dated transfer and supplier order quantities rounded to whole cases and minimums. Leave inventory, shipments and replenishment orders unchanged.

## Set the scope

Use the [WisePPC mapping](references/wiseppc.md) for stock snapshots, inbound reconciliation and demand windows. Confirm the seller, marketplace, physical FBA pool, SKU and ASIN (resolving alias SKUs by FNSKU), snapshot date, planning timezone, transfer and supplier lead times, safety days, case packs and supplier minimums.

Because Amazon reports never include third-party warehouse stock or open factory purchase orders, **ask the seller for any off-network stock and open supplier POs** before calling a SKU out of supply or finalizing a supplier order quantity.

Post brief stage updates as you work — at **scope & aliases**, **stock & shipment reconciliation**, **demand & projection**, and **final replenishment plan** — naming exact dates, excluded or stuck shipments, in-stock demand windows and any missing commitments.

## Core decision rules

1. **Separate three cover horizons so decisions stay clear.**
   - **Sellable-only cover** (`fba_fulfillable` divided by daily in-stock demand): warns when the shopper delivery promise will slow down. As FBA cover thins (often below roughly 35 days, and acutely below 20 days sellable), slow-delivery share rises and conversion rate can drop sharply.
   - **FBA pipeline cover** (sellable plus verified inbound and FC transfers minus stuck inbound): drives AWD-to-FBA top-ups and your ads scaling gate (watch closely under 30 days of FBA cover).
   - **Total network cover** (FBA pipeline plus available AWD, AWD inbound and verified off-network supply): determines when you run out for good and when a supplier reorder is due.
2. **Never double-count in-flight transfers or trust stuck shipments.** FBA inbound totals already include units shipped from AWD (`awd_replenishment`), so never add AWD replenishment on top of FBA inbound. Exclude stuck inbound shipments (open over 45 days or flagged stuck) and unverified dates from confirmed supply so overdue shipments never hide an upcoming shortfall.
3. **Measure demand on verified in-stock days, never calendar days.** A stockout cuts calendar-day averages and understates real demand. Use gross units ordered divided by verified in-stock days (window minus zero-fulfillable days), taking the higher qualifying short-window (30-day) or long-window (90-day) rate so recovering SKUs are not under-ordered.
4. **Separate transfer gaps from supplier order sizing.** Separate shortages before supplier arrival from the largest cumulative deficit during the safety window. Size the order against that deficit. Only for a positive deficit, apply the supplier minimum, then round up to whole cases. Set the transfer lead days from the seller's own recent AWD transfers, from dispatch to sellable, counting dock transit, FBA receiving and regional distribution. Ask the seller when those times are unknown.
5. **Flag cross-variation ad draw on low-cover SKUs.** When a size or color drops below roughly 30 days of FBA cover, check whether ads on stocked sibling variations also sell units of the short SKU (via purchased-ASIN conversion reports), because sibling ads can accelerate runout even if the short SKU’s own ads are trimmed.
6. **Cover late auto-replenishment by hand, once.** WisePPC does not report whether auto-replenishment is on, so ask the seller. The setting alone is not supply. Count its stock only when an order exists with a verified sellable date.
   - **Check for an existing order first.** Read every AWD outbound order for the SKU and its aliases, including confirmed orders that have no shipment yet. Never propose units that can still arrive on an existing order. An unconfirmed draft is not supply either: suggest confirming or changing it instead of creating a second order.
   - **Then propose one manual transfer** if FBA runs short before the auto-replenished stock is sellable. Add up the feasible AWD units needed before that date. Give units, whole cases, the date they must be sellable and the last day to request them (that date minus the transfer lead days). Show the days no transfer can cover. The seller creates the request.
   - **Hold only for stock that can still arrive.** That is a pending order or a shipment, 45 days old or less, with units not yet received at FBA and no verified sellable date. Show the shortfall and the order ID, and ask the seller to confirm the date.
   - **List older ones as exceptions to check.** They are neither supply nor a reason to hold the transfer. If an old order never shipped, have the seller confirm or cancel it before creating a new one, so stock is not ordered twice.
   - **Judge AWD shipments by date and FBA receipt.** AWD can show `DELIVERED` or `RECEIVING` long after a shipment is finished, and an old `CREATED` or `IN_TRANSIT` does not show that stock is on its way. Units received at FBA are already in FBA stock, so never count them again.
7. **Report receiving gaps by state, and act on each possible loss.** A gap is not a proven loss. Give each shipment and SKU with fewer units received than expected exactly one state:
   - **In progress:** not shipped yet, or shipped and open for 45 days or less. Say which.
   - **Stuck:** shipped, and open over 45 days or flagged stuck. This is a possible loss.
   - **Closed short:** the shipment is `CLOSED` and units are still missing. This is also a possible loss. A wrong shipped count or a labeling error can leave the same gap.
   - **In a case or reimbursed:** only when the case or reimbursement is tied to this shipment. A match on product alone is a possible match, so keep the original state and note it.
   - **Unknown:** a quantity, status or age is missing, or sources disagree.

   For an AWD-to-FBA transfer, take the state from the linked FBA shipment, never from the AWD status. With no link, a `CREATED` or `IN_TRANSIT` shipment 45 days old or less is in progress. Any other is unknown, not stuck.

   **Every Stuck or Closed short gap needs a next step now, because claim windows run out.** For each one, give what to check first, the proof to gather, who to claim from, and the claim deadline or "deadline unknown":
   - **Check first:** any open case or reimbursement for the shipment, then whether it was delivered.
   - **Never delivered:** start with the carrier the seller used. Its claim window can be shorter than Amazon's. For an AWD-to-FBA transfer, ask Amazon, which moves it.
   - **Delivered but short:** claim from Amazon once it shows the shipment as eligible for investigation.
   - **Proof:** Amazon accepts one claim per shipment, so cover every short SKU and gather everything before filing: shipment ID, proof of delivery, supplier invoice or other proof of ownership, and packing list.
   - **Deadline:** use the [claim windows](references/wiseppc.md). If the delivery date is unknown, say so and do not calculate a deadline. List the nearest deadline first, then the unknown ones.

   An Unknown gap on a shipment over 45 days old, or of unknown age, also needs a check now: name the missing fact and who can give it.

   Prepare the evidence and the claim text. The seller files the claim.

   Keep FBA and AWD apart and never add the states into one "lost" total. Closed-short units are not supply. Do not predict that a claim will be accepted or paid.

Match AWD dispatch and FBA inbound as one movement. An expedited transfer can prevent a local stockout without increasing network stock.

## Report to the seller

Prepare `input.json` matching [examples/input.json](examples/input.json) and run `python3 scripts/analyze.py input.json` read-only with Python 3.10 or later.

Show the full SKU, ASIN and FNSKU, the three cover horizons, in-stock daily demand across both windows, confirmed dated receipts, excluded or stuck shipments with shipment IDs and reasons, dated AWD expedite needs (noting feasible versus unmet units), and supplier order cases and units. List receiving gaps per shipment and SKU with expected, received and missing units, state, age, case or reimbursement evidence, next step, proof to gather and claim deadline. Clearly list any unverified off-network stock, lead times or pack sizes needed before placing an order. When your assistant supports interactive HTML artifacts, present a clean timeline and summary view alongside your concise written plan.
