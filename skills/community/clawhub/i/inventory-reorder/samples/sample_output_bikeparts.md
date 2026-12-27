# Reorder plan

Sales window 2026-10-27 to 2026-10-31 (5 days), 5 SKUs in stock. Service level 95%, review cycle 7 days, dead after 90 days with no sale.

## Verdict

URGENT 2, ORDER NOW 0, OK 2, DEAD 1, NEW 0, overstock 0. Order total 270.00. Cash tied up in dead stock 24.00, in overstock 0.00.

## Purchase list

| Supplier | SKU | Qty | Unit cost | Line cost | Urgency | Days of supply |
|---|---|---|---|---|---|---|
| CycleParts | Chain Lube 120ml | 30 | 5.00 | 150.00 | URGENT | 3.6 |
| CycleParts | Inner Tube 700c | 40 | 3.00 | 120.00 | URGENT | 2.4 |

## Per-SKU detail

| SKU | Class | Velocity/day | Sigma | Lead | Safety stock | Reorder point | On hand | Days of supply | Qty | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| Brake Pads Set | A | 1.20 | 0.40 | 6 | 4.80 (rough) | 12.00 | 15 | 12.5 | 0 | OK |
| Chain Lube 120ml | A | 2.80 | 0.75 | 4 | 4.80 (rough) | 16.00 | 10 | 3.6 | 30 | URGENT |
| Grip Tape | B | 0.60 | 0.80 | 5 | 7.00 (rough) | 10.00 | 20 | 33.3 | 0 | OK |
| Inner Tube 700c | A | 5.00 | 0.00 | 3 | 0.00 (rough) | 15.00 | 12 | 2.4 | 40 | URGENT |
| Vintage Bell | - | 0.00 | 0.00 | 5 | 0.00 | - | 6 | - | 0 | DEAD |

## Dead stock

| SKU | On hand | Unit cost | Cash tied up | Days since last sale | Exit |
|---|---|---|---|---|---|
| Vintage Bell | 6 | 4.00 | 24.00 | never sold | bundle with a winner, discount, donate, or return to supplier |

## Overstock

No overstock.

## New SKUs (judgment only)

No new SKUs.

## Method and limits

Reorder point = velocity x lead time + safety stock. Safety stock = Z x daily standard deviation x square root of lead time (Z 1.65 at 95% service). With under 7 days of history the safety stock is (max daily - mean daily) x lead time, labelled rough. Order quantity covers the review cycle plus lead time, minus on hand, plus safety stock, rounded up to the case pack and at least the MOQ.

Limits: velocity comes from sales alone, so a stockout inside the window makes velocity read low; the plan does not invent a correction. Lead time is one number per SKU. No seasonality model in this version. The skill prepares the plan; a human places the order.
