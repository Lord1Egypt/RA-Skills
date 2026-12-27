---
name: inventory-reorder
description: Turn sales history and current stock counts into a reorder plan - per-SKU velocity, safety stock, reorder point, order quantity, urgency, ABC class, a supplier-grouped purchase list, and a dead-stock cash report. Deterministic stdlib CLI, offline, free, no API key.
---

# Inventory Reorder

A small product business loses money two ways: the shelf empties on the
products that sell, and cash sits buried in the products that do not. Both
come from ordering by gut. This skill takes the two exports a shop already
has - sales history and current stock - and returns a reorder plan with every
number shown, so the owner can check the math before placing an order.

## When to use

- Weekly, before placing a supplier order: "What do I order this week?"
- When a best seller keeps running out: "What is about to stock out?"
- When cash feels tight: "Where is my cash buried in dead stock?"
- Before a seasonal push, with a fresh sales export in hand.

## When not to use

- For a full ERP or live stock sync. This skill reads two CSV files and
  prepares a plan; it never places an order, contacts a supplier, or
  changes a stock record.
- With under a week of sales history the safety stock is a rough estimate
  and the report says so. Under a day of history, do not use it at all.

## Inputs

`sales.csv` - one row per SKU per day: `sku, date, units`

- `date` is YYYY-MM-DD. Several rows for the same SKU and day are summed.
- Only days inside the export count. The window is the earliest to the
  latest date in the file.

`stock.csv` - one row per SKU: `sku, on_hand, unit_cost, supplier,
lead_time_days, moq, case_pack`

- `moq` and `case_pack` are optional and default to 1.
- `supplier` defaults to `Unassigned` when it is blank.
- `lead_time_days` must be at least 1. `on_hand` and `unit_cost` cannot be
  negative.

Optional config JSON (`--config`, see `config/reorder-defaults.json`):

- `service_level`: 90, 95, 98 or 99 (default 95)
- `review_cycle_days`: how often orders are placed (default 7)
- `dead_days`: days with no sale before a SKU is DEAD (default 90)
- `overstock_days`: days of supply above which a class C SKU is overstock
  (default 90)
- `new_days`: a SKU whose first sale is inside this many days is NEW
  (default 7)
- `z_table`: the Z values per service level

## How to run

```bash
python3 scripts/inventory_reorder.py --sales samples/cornermart-sales.csv \
  --stock samples/cornermart-stock.csv --out-dir /tmp/plan
```

Flags override the config: `--service 98`, `--review-cycle 14`,
`--dead-days 60`, `--overstock-days 60`.

Outputs in the output directory:

- `reorder-plan.md` - the human report
- `reorder-plan.csv` - the supplier-grouped purchase list

## How the numbers work

- Velocity = total units sold / days in the sales window.
- Safety stock = Z x daily standard deviation x square root of lead time.
  With under 7 days of history it is (max daily - mean daily) x lead time,
  labelled ROUGH.
- Reorder point = velocity x lead time + safety stock.
- Order quantity = velocity x (review cycle + lead time) - on hand +
  safety stock, rounded up to the case-pack multiple, at least the MOQ,
  never negative. Computed only for SKUs at or below their reorder point.
- URGENT when days of supply <= lead time: the order cannot arrive before
  the shelf empties. ORDER NOW when on hand <= reorder point. Otherwise OK.
- ABC by revenue (units sold x unit cost): A = top 80% cumulative,
  B = next 15%, C = the rest.
- DEAD: no sale in 90+ days with stock on hand, or never sold. Cash tied
  up = on hand x unit cost.
- OVERSTOCK: class C with over 90 days of supply.
- NEW: first sale inside the last 7 days, and only when the sales window
  is at least 7 days (a shorter window cannot tell a new SKU from an old
  one). Judgment only; the plan orders nothing for these.

## Rules

- Velocity comes from sales alone. A stockout inside the window makes
  velocity read low, and the report says so. The skill never invents a
  correction for days it cannot see.
- Every figure in the report traces to an input. No invented demand, no
  guessed lead time, no assumed supplier.
- A SKU in sales but missing from stock is reported as a warning and
  skipped, never silently planned without an on-hand count.
- The plan is a recommendation. A human places the order.

## What the sample shows

CornerMart (14 days, 9 SKUs): 1 URGENT, 2 ORDER NOW, 4 OK, 1 DEAD, 1 NEW.
Order total 340.00. Dead cash 135.00 in old headphones. Overstock cash
300.00 in phone stands with 150 days of supply. See
`samples/sample_output_cornermart.md`.

BikeParts (5 days, 5 SKUs): 2 URGENT, 2 OK, 1 DEAD, with rough safety
stocks because the history is under 7 days. Order total 270.00. See
`samples/sample_output_bikeparts.md`.

## Demand behind this skill

IHL Group's 2026 Inventory Distortion Study puts the worldwide cost of
out-of-stocks and overstocks at about $1.7 trillion a year, about 6.2% of
global retail sales, with out-of-stocks at 65.6% of that cost. Separately,
DeHoratius and Raman (Management Science, 2008) found 65% of nearly
370,000 inventory records inaccurate across 37 stores. Sources and the
full lane check are in `docs/evidence.md`.
