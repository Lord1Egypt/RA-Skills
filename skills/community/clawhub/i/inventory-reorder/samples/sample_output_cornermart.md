# Reorder plan

Sales window 2026-10-19 to 2026-11-01 (14 days), 9 SKUs in stock. Service level 95%, review cycle 7 days, dead after 90 days with no sale.

## Verdict

URGENT 1, ORDER NOW 2, OK 4, DEAD 1, NEW 1, overstock 1. Order total 340.00. Cash tied up in dead stock 135.00, in overstock 300.00.

## Purchase list

| Supplier | SKU | Qty | Unit cost | Line cost | Urgency | Days of supply |
|---|---|---|---|---|---|---|
| CableCo | Extension Cord 3m | 18 | 6.00 | 108.00 | ORDER NOW | 4.5 |
| SoundWave | Bluetooth Speaker Mini | 16 | 12.00 | 192.00 | ORDER NOW | 11.2 |
| VoltSupply | LED Bulb 9W | 20 | 2.00 | 40.00 | URGENT | 2.5 |

## Per-SKU detail

| SKU | Class | Velocity/day | Sigma | Lead | Safety stock | Reorder point | On hand | Days of supply | Qty | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| AA Batteries 4-pack | A | 4.00 | 0.00 | 3 | 0.00 | 12.00 | 20 | 5.0 | 0 | OK |
| Bluetooth Speaker Mini | A | 0.71 | 2.58 | 7 | 11.24 | 16.24 | 8 | 11.2 | 16 | ORDER NOW |
| Extension Cord 3m | A | 2.21 | 1.01 | 4 | 3.34 | 12.20 | 10 | 4.5 | 18 | ORDER NOW |
| HDMI Cable 2m | A | 1.00 | 0.00 | 3 | 0.00 | 3.00 | 200 | 200.0 | 0 | OK |
| LED Bulb 9W | B | 2.00 | 0.00 | 5 | 0.00 | 10.00 | 5 | 2.5 | 20 | URGENT |
| Old Model Headphones | - | 0.00 | 0.00 | 7 | 0.00 | - | 15 | - | 0 | DEAD |
| Phone Stand | C | 1.00 | 0.00 | 3 | 0.00 | 3.00 | 150 | 150.0 | 0 | OK |
| Smart Plug Wi-Fi | B | 0.43 | 0.90 | 5 | 0.00 | - | 12 | - | 0 | NEW |
| USB-C Cable 1m | A | 6.00 | 0.00 | 2 | 0.00 | 12.00 | 100 | 16.7 | 0 | OK |

## Dead stock

| SKU | On hand | Unit cost | Cash tied up | Days since last sale | Exit |
|---|---|---|---|---|---|
| Old Model Headphones | 15 | 9.00 | 135.00 | never sold | bundle with a winner, discount, donate, or return to supplier |

## Overstock

| SKU | On hand | Days of supply | Cash tied up |
|---|---|---|---|
| Phone Stand | 150 | 150.0 | 300.00 |

## New SKUs (judgment only)

These started selling inside the last 7 days, so the numbers are too thin to compute an order. Decide by judgment; the plan orders nothing for them.

| SKU | On hand | Units sold |
|---|---|---|
| Smart Plug Wi-Fi | 12 | 6 |

## Method and limits

Reorder point = velocity x lead time + safety stock. Safety stock = Z x daily standard deviation x square root of lead time (Z 1.65 at 95% service). With under 7 days of history the safety stock is (max daily - mean daily) x lead time, labelled rough. Order quantity covers the review cycle plus lead time, minus on hand, plus safety stock, rounded up to the case pack and at least the MOQ.

Limits: velocity comes from sales alone, so a stockout inside the window makes velocity read low; the plan does not invent a correction. Lead time is one number per SKU. No seasonality model in this version. The skill prepares the plan; a human places the order.
